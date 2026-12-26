//! ADR 026. One outstanding request, one absolute deadline, no read-ahead.
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    fs, io,
    os::{fd::AsFd, unix::fs::FileTypeExt},
    path::Path,
    time::{Duration, Instant},
};
use talos_browser::{DOMAIN, Driver};

const MAX_FRAME: usize = 16_384;
const INITIAL: usize = 1024;
const MAX_REQUESTS: u64 = 32;
const MAX_MS: u64 = 30_000;
const PHASE: Duration = Duration::from_secs(3);

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "lowercase", deny_unknown_fields)]
enum Incoming {
    Hello {
        session: String,
        major: u64,
        minor: u64,
        capability: String,
        max_frame: usize,
    },
    Request {
        session: String,
        id: u64,
        timeout_ms: u64,
        payload: String,
    },
    Stop {
        session: String,
    },
}

fn parse(body: &[u8]) -> Result<Incoming, ()> {
    if !body.trim_ascii_start().starts_with(b"{") {
        return Err(());
    }
    serde_json::from_slice(body).map_err(|_| ())
}

fn session_id(hello: Incoming) -> Result<String, ()> {
    match hello {
        Incoming::Hello {
            session,
            major: 1,
            minor: 0,
            capability,
            max_frame: MAX_FRAME,
        } if capability == "browser"
            && session.len() == 32
            && session
                .bytes()
                .all(|b| b.is_ascii_hexdigit() && !b.is_ascii_uppercase())
            && session.bytes().any(|b| b != b'0') =>
        {
            Ok(session)
        }
        _ => Err(()),
    }
}

fn encode(message: Value, maximum: usize) -> Result<Vec<u8>, ()> {
    let mut buf = vec![0; 4];
    serde_json::to_writer(&mut buf, &message).map_err(|_| ())?;
    let length = buf.len() - 4;
    if length > maximum {
        return Err(());
    }
    buf[..4].copy_from_slice(&(length as u32).to_be_bytes());
    Ok(buf)
}

fn reply(session: &str, id: u64, output: Value) -> Result<Vec<u8>, ()> {
    let kind = if output["kind"] == "Failure" {
        "error"
    } else {
        "result"
    };
    let payload = json!({"domain":DOMAIN,"output":output}).to_string();
    if payload.len() > MAX_FRAME {
        return Err(());
    }
    encode(
        json!({"type":kind, "session":session, "id":id, "payload":payload}),
        MAX_FRAME,
    )
}

fn configure(fd: i32) -> Result<(), ()> {
    if !fs::metadata(format!("/proc/self/fd/{fd}"))
        .map_err(|_| ())?
        .file_type()
        .is_fifo()
        || !fs::read_link(format!("/proc/self/fd/{fd}"))
            .map_err(|_| ())?
            .as_os_str()
            .as_encoded_bytes()
            .starts_with(b"pipe:[")
    {
        return Err(());
    }
    // SAFETY: F_GETFL and F_SETFL take only integer arguments. This helper
    // owns these pipe ends and has no other stdin or stdout reader/writer.
    unsafe {
        let flags = libc::fcntl(fd, libc::F_GETFL);
        if flags < 0 || libc::fcntl(fd, libc::F_SETFL, flags | libc::O_NONBLOCK) < 0 {
            return Err(());
        }
    }
    Ok(())
}

fn poll(output: i16, milliseconds: i32) -> Result<(i16, i16), ()> {
    let mut fds = [
        libc::pollfd {
            fd: 0,
            events: libc::POLLIN,
            revents: 0,
        },
        libc::pollfd {
            fd: 1,
            events: output,
            revents: 0,
        },
    ];
    // SAFETY: both descriptors live in the fixed array for the entire call.
    let n = unsafe { libc::poll(fds.as_mut_ptr(), 2, milliseconds) };
    if n < 0 || fds[1].revents & !libc::POLLOUT != 0 {
        return Err(());
    }
    Ok((fds[0].revents, fds[1].revents))
}

// Any new bytes before the response, including cancel, are terminal.
// POLLHUP or a lost output reader are equally final.
fn interrupted() -> bool {
    !matches!(poll(0, 0), Ok((0, _)))
}

fn remaining(until: Instant) -> Result<i32, ()> {
    let rest = until.checked_duration_since(Instant::now()).ok_or(())?;
    if rest.is_zero() {
        return Err(());
    }
    Ok(rest.as_nanos().div_ceil(1_000_000) as i32)
}

fn read_exact(input: &mut fs::File, mut dst: &mut [u8], until: Instant) -> Result<(), ()> {
    use io::Read;
    while !dst.is_empty() {
        let (events, _) = poll(0, remaining(until)?)?;
        if events & libc::POLLIN == 0 {
            return Err(());
        }
        remaining(until)?;
        match input.read(dst) {
            Ok(0) => return Err(()),
            Ok(n) => dst = &mut dst[n..],
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => (),
            Err(_) => return Err(()),
        }
    }
    Ok(())
}

fn receive(input: &mut fs::File, until: Instant, maximum: usize) -> Result<Incoming, ()> {
    let mut length = [0; 4];
    read_exact(input, &mut length, until)?;
    let length = u32::from_be_bytes(length) as usize;
    if !(1..=maximum).contains(&length) {
        return Err(());
    }
    let mut body = vec![0; length];
    read_exact(input, &mut body, until)?;
    parse(&body)
}

fn send(out: &mut fs::File, mut bytes: &[u8], until: Instant, closing: bool) -> Result<(), ()> {
    use io::Write;
    while !bytes.is_empty() {
        let (input, output) = poll(libc::POLLOUT, remaining(until)?)?;
        // The host may already have closed its writer after stop.
        if (input != 0 && !(closing && input == libc::POLLHUP)) || output != libc::POLLOUT {
            return Err(());
        }
        remaining(until)?;
        match out.write(bytes) {
            Ok(0) => return Err(()),
            Ok(n) => bytes = &bytes[n..],
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => (),
            Err(_) => return Err(()),
        }
    }
    Ok(())
}

pub(super) fn serve(binary: &Path) -> Result<(), ()> {
    let initial = Instant::now() + PHASE;
    configure(0)?;
    configure(1)?;
    // Use unbuffered handles so a cancellation never waits in a stdin buffer.
    let mut input = fs::File::from(io::stdin().as_fd().try_clone_to_owned().map_err(|_| ())?);
    let mut output = fs::File::from(io::stdout().as_fd().try_clone_to_owned().map_err(|_| ())?);
    let session = session_id(receive(&mut input, initial, INITIAL)?)?;
    let ready = encode(
        json!({"type":"ready","session":session,"major":1,"minor":0,
        "capability":"browser","max_frame":MAX_FRAME}),
        INITIAL,
    )?;
    send(&mut output, &ready, initial, false)?;
    let mut driver = Driver::new(binary);
    let mut next = 1;
    loop {
        // Waiting for a new, separately approved request is outside the
        // action budget. Bound frame assembly from the first readable byte.
        if poll(0, -1)?.0 & libc::POLLIN == 0 {
            return Err(());
        }
        let start = Instant::now();
        let message = receive(&mut input, start + Duration::from_millis(MAX_MS), MAX_FRAME)?;
        match message {
            Incoming::Stop { session: ref value } if value == &session => {
                let until = start + PHASE;
                driver.close_until(until).map_err(|_| ())?;
                let stopped = encode(json!({"type":"stopped","session":session}), MAX_FRAME)?;
                return send(&mut output, &stopped, until, true);
            }
            Incoming::Request {
                session: ref value,
                id,
                timeout_ms,
                payload,
            } if value == &session
                && id == next
                && next <= MAX_REQUESTS
                && (1..=MAX_MS).contains(&timeout_ms)
                && (1..=MAX_FRAME).contains(&payload.len()) =>
            {
                let until = start + Duration::from_millis(timeout_ms);
                let result = driver.request_until(payload.as_bytes(), until, interrupted);
                let bytes = reply(&session, id, result)?;
                send(&mut output, &bytes, until, false)?;
                if driver.ended() {
                    return Err(());
                }
                next += 1;
            }
            _ => return Err(()),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn duplicate_and_positional_fields_are_never_merged() {
        for body in [
            r#"{"type":"stop","type":"stop","session":"x"}"#,
            r#"{"type":"stop","session":"x","s\u0065ssion":"x"}"#,
            r#"{"type":"request","id":1,"i\u0064":2,"session":"x","payload":"{}","timeout_ms":1}"#,
            r#"{"type":"request","id":1,"session":"x","payload":"{}","timeout_ms":1.0}"#,
            r#"{"type":"stop","session":"x","reason":null}"#,
            r#"{"type":"stop","session":"x"}{}"#,
            r#"["stop","x"]"#,
            r#"{"type":"request","id":1,"session":"x","timeout_ms":1,"payload":{}}"#,
        ] {
            assert!(parse(body.as_bytes()).is_err());
        }
    }

    #[test]
    fn bound_the_encoded_response_including_payload_escaping() {
        let session = "f".repeat(32);
        let output = |n| json!({"kind":"Read","text":"x".repeat(n),"truncated":false});
        let overhead = reply(&session, 1, output(0)).unwrap().len() - 4;
        let bytes = reply(&session, 1, output(MAX_FRAME - overhead)).unwrap();
        assert_eq!(bytes.len(), MAX_FRAME + 4);
        assert_eq!(bytes[..4], (MAX_FRAME as u32).to_be_bytes());
        assert!(reply(&session, 1, output(MAX_FRAME - overhead + 1)).is_err());
        let escaped = json!({"kind":"Read","text":"\"".repeat(5000),"truncated":false});
        assert!(escaped.to_string().len() < MAX_FRAME);
        assert!(reply(&session, 1, escaped).is_err());
        assert!(reply(&session, 1, output(MAX_FRAME)).is_err());
    }
}
