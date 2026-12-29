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
        // The output side holds this lock through the complete reply. A
        // second request during native execution ends the session instead
        // of blocking the EOF/cancellation reader behind a queued write.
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
        #[cfg(all(target_os = "windows", feature = "windows-actions"))]
        Some("--actions") => {
            // Build profile label for the packager, never a source or trust check.
            std::hint::black_box(b"talos-computer/windows-actions/0.2.0");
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
    #[cfg(all(target_os = "windows", feature = "windows-actions"))]
    if mode == "--actions" && raw_pid.to_str() == Some(pid.to_string().as_str()) {
        let mut backend = talos_computer_helper::ActionSession::new(pid)?;
        return serve(|bytes, deadline, flag| backend.execute(bytes, deadline, flag));
    }
    if mode != "--session" {
        return Err(INVALID);
    }
    #[cfg(target_os = "macos")]
    let mut backend = ComputerSession::supervised(pid, || std::process::exit(1))?;
    #[cfg(not(target_os = "macos"))]
    let mut backend = ComputerSession::new(pid)?;
    serve(|bytes, deadline, flag| backend.execute(bytes, deadline, flag))
}

fn serve(mut execute: impl FnMut(&[u8], Instant, &AtomicBool) -> Result<String>) -> Result<()> {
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
                let reply = execute(payload.as_bytes(), deadline, &cancelled)?;
                let mut busy = pending.lock().map_err(|_| INVALID)?;
                if cancelled.load(Ordering::Acquire)
                    || Instant::now() >= deadline
                    || reply.len() > 16384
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
                *busy = false;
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
