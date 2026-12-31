//! Protocol 1.0 on dedicated pipes. Only the host may select the application.
use serde::Deserialize;
use serde_json::json;
use std::{
    io::{Read, Write},
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    time::{Duration, Instant},
};
use talos_computer_helper::ComputerSession;

type Result<T> = std::result::Result<T, &'static str>;
const INVALID: &str = "invalid Computer exchange";

#[derive(Deserialize)]
#[serde(tag = "type", rename_all = "lowercase", deny_unknown_fields)]
enum Frame {
    Hello {
        session: String,
        major: u32,
        minor: u32,
        capability: String,
        max_frame: usize,
    },
    Request {
        session: String,
        id: u32,
        timeout_ms: u32,
        payload: String,
    },
    Stop {
        session: String,
    },
    // Any cancellation (including malformed or unrelated messages) ends
    // the stream. No later reply can clear uncertainty for the host.
}

fn read(input: &mut impl Read, limit: usize) -> Result<Frame> {
    let mut prefix = [0; 4];
    input.read_exact(&mut prefix).map_err(|_| INVALID)?;
    let len = u32::from_be_bytes(prefix) as usize;
    if !(1..=limit).contains(&len) {
        return Err(INVALID);
    }
    let mut bytes = vec![0; len];
    input.read_exact(&mut bytes).map_err(|_| INVALID)?;
    if bytes.iter().find(|b| !b.is_ascii_whitespace()) != Some(&b'{') {
        return Err(INVALID);
    }
    serde_json::from_slice(&bytes).map_err(|_| INVALID)
}

fn send(output: &mut impl Write, body: serde_json::Value, limit: usize) -> Result<()> {
    let bytes = serde_json::to_vec(&body).map_err(|_| INVALID)?;
    if bytes.len() > limit {
        return Err(INVALID);
    }
    output
        .write_all(&(bytes.len() as u32).to_be_bytes())
        .and_then(|()| output.write_all(&bytes))
        .and_then(|()| output.flush())
        .map_err(|_| INVALID)
}

fn monitor(
    mut input: impl Read,
    max_frame: usize,
    tx: mpsc::SyncSender<(Frame, Instant)>,
    pending: &Mutex<bool>,
    cancelled: &AtomicBool,
) {
    while let Ok(frame) = read(&mut input, max_frame) {
        // Only the final write that releases the peer holds this lock. A
        // second request during native execution or an attachment ends the
        // session instead of queuing a write behind an unread image.
        {
            let Ok(mut busy) = pending.lock() else {
                break;
            };
            if *busy {
                break;
            }
            *busy = true;
        }
        let stop = matches!(frame, Frame::Stop { .. });
        if tx.send((frame, Instant::now())).is_err() || stop {
            return;
        }
    }
    cancelled.store(true, Ordering::Release);
}

pub(super) fn selected() -> bool {
    match std::env::args_os()
        .nth(1)
        .as_deref()
        .and_then(|s| s.to_str())
    {
        Some("--session") => true,
        #[cfg(any(
            all(target_os = "macos", feature = "macos-actions"),
            all(target_os = "windows", feature = "windows-actions"),
            all(target_os = "linux", feature = "linux-actions")
        ))]
        Some("--actions") => {
            // Build profile label for the packager, never a source or trust check.
            #[cfg(target_os = "windows")]
            std::hint::black_box(b"talos-computer/windows-actions/0.2.0");
            #[cfg(all(target_os = "macos", not(feature = "macos-visual")))]
            std::hint::black_box(b"talos-computer/macos-actions/0.2.0");
            #[cfg(all(target_os = "macos", feature = "macos-visual"))]
            std::hint::black_box(b"talos-computer/macos-actions-visual/0.2.0");
            #[cfg(all(target_os = "linux", not(feature = "linux-visual")))]
            std::hint::black_box(b"talos-computer/linux-actions/0.2.0");
            #[cfg(all(target_os = "linux", feature = "linux-visual"))]
            std::hint::black_box(b"talos-computer/linux-visual/0.2.0");
            true
        }
        _ => false,
    }
}

pub(super) fn run() -> Result<()> {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next().ok_or(INVALID)?;
    let raw_pid = args.next().ok_or(INVALID)?;
    let pid = raw_pid
        .to_str()
        .and_then(|s| s.parse::<u32>().ok())
        .ok_or(INVALID)?;
    if args.next().is_some() {
        return Err(INVALID);
    }
    #[cfg(any(
        all(target_os = "macos", feature = "macos-actions"),
        all(target_os = "windows", feature = "windows-actions"),
        all(target_os = "linux", feature = "linux-actions")
    ))]
    if mode == "--actions" && raw_pid.to_str() == Some(pid.to_string().as_str()) {
        #[cfg(target_os = "macos")]
        let mut backend =
            talos_computer_helper::ActionSession::supervised(pid, || std::process::exit(1))?;
        #[cfg(not(target_os = "macos"))]
        let mut backend = talos_computer_helper::ActionSession::with_images(pid)?;
        return serve(|bytes, deadline, flag| {
            let (metadata, attachment) = backend.exchange(bytes, deadline, flag)?;
            let image = match attachment {
                Some(image) => Some(image.into_live_png().ok_or(INVALID)?),
                None => None,
            };
            Ok((metadata, image))
        });
    }
    if mode != "--session" {
        return Err(INVALID);
    }
    #[cfg(target_os = "macos")]
    let mut backend = ComputerSession::supervised(pid, || std::process::exit(1))?;
    #[cfg(not(target_os = "macos"))]
    let mut backend = ComputerSession::new(pid)?;
    serve(|bytes, deadline, flag| Ok((backend.execute(bytes, deadline, flag)?, None)))
}

type Response = (String, Option<(Vec<u8>, Instant)>);

fn write_attachment(
    output: &mut impl Write,
    bytes: &[u8],
    deadline: Instant,
    flag: &AtomicBool,
    pending: &Mutex<bool>,
) -> Result<()> {
    let live = || !flag.load(Ordering::Acquire) && Instant::now() < deadline;
    if !(1..=2 * 1024 * 1024).contains(&bytes.len()) || !live() {
        return Err(INVALID);
    }
    // write_all can issue more system calls after a partial write. Check
    // revocation on every iteration, including interruptions and flushes.
    let mut send_bytes = |mut chunk: &[u8]| -> Result<()> {
        while !chunk.is_empty() {
            if !live() {
                return Err(INVALID);
            }
            match output.write(chunk) {
                Ok(0) => return Err(INVALID),
                Ok(n) => chunk = chunk.get(n..).ok_or(INVALID)?,
                Err(e) if e.kind() == std::io::ErrorKind::Interrupted => continue,
                Err(_) => return Err(INVALID),
            }
        }
        if !live() {
            return Err(INVALID);
        }
        output.flush().map_err(|_| INVALID)
    };
    let (last, prefix) = bytes.split_last().ok_or(INVALID)?;
    for chunk in prefix.chunks(8192) {
        send_bytes(chunk)?;
    }
    let mut busy = pending.lock().map_err(|_| INVALID)?;
    if !*busy || !live() {
        return Err(INVALID);
    }
    send_bytes(&[*last])?;
    if !live() {
        return Err(INVALID);
    }
    *busy = false;
    Ok(())
}

fn serve(mut execute: impl FnMut(&[u8], Instant, &AtomicBool) -> Result<Response>) -> Result<()> {
    let mut input = std::io::stdin();
    let mut output = std::io::stdout().lock();
    let Frame::Hello {
        session,
        major: 1,
        minor: 0,
        capability,
        max_frame,
    } = read(&mut input, 1024)?
    else {
        return Err(INVALID);
    };
    if capability != "computer"
        || !(1024..=65536).contains(&max_frame)
        || session.len() != 32
        || session == "0".repeat(32)
        || !session.bytes().all(|b| matches!(b,b'0'..=b'9'|b'a'..=b'f'))
    {
        return Err(INVALID);
    }
    send(
        &mut output,
        json!({"type":"ready","session":session,"major":1,"minor":0,"capability":capability,"max_frame":max_frame}),
        1024,
    )?;

    // Monitor EOF and cancellation while a synchronous native operation is
    // pending. A zero-capacity channel cannot queue a batch of future writes.
    let (tx, rx) = mpsc::sync_channel(0);
    let cancelled = Arc::new(AtomicBool::new(false));
    let flag = cancelled.clone();
    let pending = Arc::new(Mutex::new(false));
    let reader = pending.clone();
    std::thread::Builder::new()
        .name("computer-input".into())
        .spawn(move || monitor(input, max_frame, tx, &reader, &flag))
        .map_err(|_| INVALID)?;

    for next in 1..=33 {
        let (frame, arrival) = rx
            .recv_timeout(Duration::from_secs(180))
            .map_err(|_| INVALID)?;
        match frame {
            Frame::Stop { session: nonce } if nonce == session && next > 1 => {
                return send(
                    &mut output,
                    json!({"type":"stopped","session":session}),
                    max_frame,
                );
            }
            Frame::Request {
                session: nonce,
                id,
                timeout_ms,
                payload,
            } if nonce == session
                && id == next
                && id <= 32
                && (1..=60000).contains(&timeout_ms)
                && (1..=16384).contains(&payload.len()) =>
            {
                let deadline = arrival + Duration::from_millis(timeout_ms.into());
                let (reply, image) = execute(payload.as_bytes(), deadline, &cancelled)?;
                let mut busy = if image.is_none() {
                    Some(pending.lock().map_err(|_| INVALID)?)
                } else {
                    None
                };
                if cancelled.load(Ordering::Acquire)
                    || Instant::now() >= deadline
                    || reply.len() > 16384
                    || image.as_ref().is_some_and(|(_, until)| {
                        Instant::now() >= *until || reply.starts_with('"')
                    })
                {
                    return Err(INVALID);
                }
                let kind = if reply.starts_with('"') {
                    "error"
                } else {
                    "result"
                };
                send(
                    &mut output,
                    json!({"type":kind,"session":session,"id":id,"payload":reply}),
                    max_frame,
                )?;
                if let Some((bytes, expires)) = image {
                    write_attachment(
                        &mut output,
                        &bytes,
                        deadline.min(expires),
                        &cancelled,
                        &pending,
                    )?;
                } else if let Some(ref mut flag) = busy {
                    **flag = false;
                }
                if matches!(reply.as_str(), r#""indeterminate""# | r#""partial_effect""#) {
                    return Err(INVALID);
                }
            }
            _ => return Err(INVALID),
        }
    }
    Err(INVALID)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn attachment_has_no_extra_framing_and_respects_cancellation() {
        let future = Instant::now() + Duration::from_secs(5);
        let flag = AtomicBool::new(false);
        let pending = Mutex::new(true);
        let mut bytes = Vec::new();
        assert!(write_attachment(&mut bytes, &[], future, &flag, &pending).is_err());
        assert!(
            write_attachment(
                &mut bytes,
                &vec![0; 2 * 1024 * 1024 + 1],
                future,
                &flag,
                &pending
            )
            .is_err()
        );
        assert!(write_attachment(&mut bytes, b"expired", Instant::now(), &flag, &pending).is_err());
        assert!(bytes.is_empty());
        let expected = vec![128; 16385];
        write_attachment(&mut bytes, &expected, future, &flag, &pending).unwrap();
        assert!(!*pending.lock().unwrap());
        flag.store(true, Ordering::Release);
        assert!(write_attachment(&mut bytes, b"revoked", future, &flag, &pending).is_err());
        assert_eq!(bytes, expected);
    }
    #[test]
    fn cancellation_after_a_partial_write_or_interrupt_stops_immediately() {
        struct Reader<'a>(&'a Mutex<bool>, &'a AtomicBool, usize, bool);
        impl Write for Reader<'_> {
            fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
                assert!(*self.0.try_lock().expect("monitor must be able to cancel"));
                self.1.store(true, Ordering::Release);
                assert!(!bytes.is_empty());
                self.2 += 1;
                if self.3 {
                    Err(std::io::ErrorKind::Interrupted.into())
                } else {
                    Ok(1)
                }
            }
            fn flush(&mut self) -> std::io::Result<()> {
                panic!("flush after cancellation")
            }
        }
        let pending = Mutex::new(true);
        let flag = AtomicBool::new(false);
        for interrupt in [true, false] {
            flag.store(false, Ordering::Release);
            let mut reader = Reader(&pending, &flag, 0, interrupt);
            assert!(
                write_attachment(
                    &mut reader,
                    &[7; 8193],
                    Instant::now() + Duration::from_secs(1),
                    &flag,
                    &pending
                )
                .is_err()
            );
            assert_eq!(reader.2, 1);
            assert!(*pending.lock().unwrap());
        }
    }
    #[test]
    fn unsolicited_second_frame_cancels_instead_of_queuing() {
        let (tx, rx) = mpsc::sync_channel(1);
        let busy = Mutex::new(true);
        let cancelled = AtomicBool::new(false);
        let mut input = Vec::new();
        send(&mut input,json!({"type":"request","session":"abc","id":2,"timeout_ms":40,"payload":"do not dispatch"}),1024).expect("frame");
        monitor(input.as_slice(), 1024, tx, &busy, &cancelled);
        assert!(cancelled.load(Ordering::Acquire));
        assert!(rx.try_recv().is_err());
    }
}
