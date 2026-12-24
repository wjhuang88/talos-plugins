//! The live path must never silently select the fixture or touch the desktop on setup.
#![cfg(any(
    all(target_os = "linux", feature = "atspi"),
    all(target_os = "macos", feature = "macos-ax"),
    all(target_os = "windows", feature = "windows-uia")
))]
use serde_json::{Value, json};
use std::io::{Read, Write};
use std::process::{Command, Stdio};
use std::sync::atomic::AtomicBool;
use std::time::{Duration, Instant};
use talos_computer_helper::ComputerSession;

fn domain(op: Value) -> String {
    json!({"version":"talos.computer.executor/v1","operation":op}).to_string()
}

#[test]
fn embed_without_spawning_and_refuse_out_of_order_or_cancelled_work() {
    let deadline = Instant::now() + Duration::from_secs(10);
    let live = AtomicBool::new(false);
    let mut backend = ComputerSession::new(std::process::id()).expect("app");
    let caps = domain(json!({"capabilities":{}}));
    let open = domain(json!({"open_session":{}}));
    let out = backend
        .execute(caps.as_bytes(), deadline, &live)
        .expect("capabilities");
    assert_eq!(
        serde_json::from_str::<Value>(&out).unwrap(),
        json!({"capabilities":["capabilities","open_session","list_windows","observe_semantic","set_value","close_session"]})
    );
    let out = backend.execute(open.as_bytes(), deadline, &live).unwrap();
    let first = serde_json::from_str::<Value>(&out).unwrap()["session_opened"].clone();
    assert!(
        !uuid::Uuid::parse_str(first.as_str().unwrap())
            .unwrap()
            .is_nil()
    );
    let second = ComputerSession::new(std::process::id())
        .unwrap()
        .execute(open.as_bytes(), deadline, &live)
        .unwrap();
    assert_ne!(out, second);
    let close = domain(json!({"close_session":{"session":first}}));
    assert_eq!(
        backend.execute(close.as_bytes(), deadline, &live).unwrap(),
        r#"{"completed":{}}"#
    );
    assert!(backend.execute(open.as_bytes(), deadline, &live).is_err());
    let mut rejected = ComputerSession::new(std::process::id()).unwrap();
    assert_eq!(
        rejected
            .execute(open.as_bytes(), deadline, &AtomicBool::new(true))
            .unwrap(),
        r#""cancelled_before_effect""#
    );
    assert!(rejected.execute(open.as_bytes(), deadline, &live).is_err());
    assert!(ComputerSession::new(0).is_err());
}

fn encode(input: &mut Vec<u8>, frame: Value) {
    let bytes = serde_json::to_vec(&frame).unwrap();
    input.extend((bytes.len() as u32).to_be_bytes());
    input.extend(bytes);
}
fn launch(input: &[u8]) -> (bool, Vec<Value>) {
    let mut child = Command::new(env!("CARGO_BIN_EXE_talos-computer-helper"))
        .args(["--session", &std::process::id().to_string()])
        .env_remove("DBUS_SESSION_BUS_ADDRESS")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(input).unwrap();
    let deadline = Instant::now() + Duration::from_secs(5);
    while child.try_wait().unwrap().is_none() {
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            panic!("unbounded shutdown");
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    let out = child.wait_with_output().unwrap();
    assert!(!String::from_utf8_lossy(&out.stderr).contains("private"));
    let mut bytes = &out.stdout[..];
    let mut replies = vec![];
    while !bytes.is_empty() {
        let mut prefix = [0; 4];
        bytes.read_exact(&mut prefix).unwrap();
        let body = bytes
            .split_off(..u32::from_be_bytes(prefix) as usize)
            .unwrap();
        replies.push(serde_json::from_slice(body).unwrap());
    }
    (out.status.success(), replies)
}

const NONCE: &str = "0123456789abcdef0123456789abcdef";
fn hello() -> Value {
    json!({"type":"hello","session":NONCE,"major":1,"minor":0,"capability":"computer","max_frame":65536})
}
#[test]
fn live_frames_are_distinct_from_the_fixture_and_reject_unbound_input() {
    let mut request = json!({"type":"request","id":1,"timeout_ms":1000,"session":NONCE,"payload":domain(json!({"capabilities":{}}))});
    let mut ready = hello();
    ready["type"] = json!("ready");
    let mut child = Command::new(env!("CARGO_BIN_EXE_talos-computer-helper"))
        .args(["--session", &std::process::id().to_string()])
        .env_remove("DBUS_SESSION_BUS_ADDRESS")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut input = child.stdin.take().unwrap();
    let mut output = child.stdout.take().unwrap();
    let (tx, rx) = std::sync::mpsc::channel();
    std::thread::spawn(move || {
        for _ in 0..3 {
            let mut prefix = [0; 4];
            output.read_exact(&mut prefix).unwrap();
            let size = u32::from_be_bytes(prefix) as usize;
            assert!(size <= 65536);
            let mut body = vec![0; size];
            output.read_exact(&mut body).unwrap();
            tx.send(serde_json::from_slice::<Value>(&body).unwrap())
                .unwrap();
        }
    });
    let mut exchange = |frame| {
        let mut input_bytes = vec![];
        encode(&mut input_bytes, frame);
        input.write_all(&input_bytes).unwrap();
        rx.recv_timeout(Duration::from_secs(5)).unwrap()
    };
    assert_eq!(exchange(hello()), ready);
    let result = exchange(request.clone());
    assert_eq!(result["id"], 1);
    assert_eq!(result["type"], "result");
    assert_eq!(
        exchange(json!({"type":"stop","session":NONCE})),
        json!({"type":"stopped","session":NONCE})
    );
    drop(input);
    assert!(child.wait().unwrap().success());
    for (key, v) in [
        ("capability", json!("test.computer")),
        ("minor", json!(1)),
        ("max_frame", json!(1023)),
        ("session", json!("00000000000000000000000000000000")),
        ("private", json!({})),
    ] {
        let mut message = hello();
        message[key] = v;
        let mut input = vec![];
        encode(&mut input, message);
        assert_eq!(launch(&input), (false, vec![]));
    }
    for (key, v) in [
        ("id", json!(2)),
        ("timeout_ms", json!(0)),
        ("session", json!("private")),
        (
            "payload",
            json!(r#"{"version":"talos.computer.executor/v1","operation":{"open_session":[]}}"#),
        ),
        (
            "payload",
            json!(
                r#"{"version":"talos.computer.executor/v1","operation":{"open_session":{},"open_session":{}}}"#
            ),
        ),
    ] {
        let mut input = vec![];
        encode(&mut input, hello());
        let prior = request[key].clone();
        request[key] = v;
        encode(&mut input, request.clone());
        request[key] = prior;
        assert_eq!(launch(&input), (false, vec![ready.clone()]));
    }
    assert_eq!(launch(&[0xff; 4]), (false, vec![]));
    let mut positional = vec![];
    encode(
        &mut positional,
        json!(["hello", NONCE, 1, 0, "computer", 65536]),
    );
    assert_eq!(launch(&positional), (false, vec![]));
    for frame in [
        json!([
            "request",
            NONCE,
            1,
            2000,
            domain(json!({"open_session":{}}))
        ]),
        json!(["stop", NONCE]),
    ] {
        let mut input = vec![];
        encode(&mut input, hello());
        encode(&mut input, frame);
        assert_eq!(launch(&input), (false, vec![ready.clone()]));
    }
}

#[test]
fn duplicate_handshake_keys_and_cancel_without_a_receipt_end_the_channel() {
    let mut bytes = vec![];
    let raw = hello().to_string().replacen('{', r#"{"\u006dajor":1,"#, 1);
    bytes.extend((raw.len() as u32).to_be_bytes());
    bytes.extend(raw.as_bytes());
    assert_eq!(launch(&bytes), (false, vec![]));
    for frame in [
        json!({"type":"cancel","session":NONCE,"id":1,"reason":"cancelled"}),
        json!({"type":"stop","session":NONCE}),
        json!({"type":"request","session":NONCE,"id":1,"timeout_ms":1,"payload":"x".repeat(16385)}),
    ] {
        let mut input = vec![];
        encode(&mut input, hello());
        encode(&mut input, frame);
        let (ok, replies) = launch(&input);
        assert!(!ok);
        assert_eq!(replies.len(), 1);
        assert_eq!(replies[0]["type"], "ready");
    }
}

#[cfg(target_os = "linux")]
#[test]
fn embedding_inside_a_tokio_task_is_rejected_without_nesting_runtimes() {
    let mut backend = ComputerSession::new(std::process::id()).unwrap();
    let runtime = tokio::runtime::Builder::new_current_thread()
        .build()
        .unwrap();
    runtime.block_on(async {
        let request = domain(json!({"open_session":{}}));
        assert!(
            backend
                .execute(
                    request.as_bytes(),
                    Instant::now() + Duration::from_secs(1),
                    &AtomicBool::new(false)
                )
                .is_err()
        );
    });
}
