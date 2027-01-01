//! Passive X11 checks. No application inventory, live bus or display connection.
#![cfg(all(target_os = "linux", feature = "linux-visual"))]

use serde_json::{Value, json};
use std::{
    io::{Read, Write},
    net::Shutdown,
    os::unix::net::UnixStream,
    process::{Child, Command, Stdio},
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};
use talos_computer_helper::x11::{ObservationRequest, with_focused_window};
use x11rb::{
    errors::ConnectError,
    protocol::xproto::{SetupAuthenticate, SetupFailed, SetupRequest},
    x11_utils::{Serialize, TryParse},
};

// Reap the local helper even if a timeout or malformed reply fails the test.
struct Probe(Child);
impl Drop for Probe {
    fn drop(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }
}

#[test]
fn original_display_signals_decide_the_passive_offer() {
    let data: Value = serde_json::from_str(include_str!("../actions/vectors/x11.json")).unwrap();
    let profiles: Value = serde_json::from_str(include_str!("../actions/profiles.json")).unwrap();
    assert_eq!(data["fixtures_only"], true);
    let rows = data["display"].as_array().unwrap();
    assert_eq!(rows.len(), 29);
    for row in rows {
        let signals = row["env"].as_object().unwrap();
        let child = Command::new(env!("CARGO_BIN_EXE_talos-computer-helper"))
            .args(["--actions", &std::process::id().to_string()])
            .env_clear()
            .envs(signals.iter().map(|(key, value)| {
                assert!(matches!(
                    key.as_str(),
                    "XDG_SESSION_TYPE"
                        | "DISPLAY"
                        | "WAYLAND_DISPLAY"
                        | "WAYLAND_SOCKET"
                        | "SWAYSOCK"
                ));
                (key, value.as_str().unwrap())
            }))
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .unwrap();
        let mut probe = Probe(child);
        let child = &mut probe.0;
        let mut input = child.stdin.take().unwrap();
        let mut output = child.stdout.take().unwrap();
        let (tx, rx) = std::sync::mpsc::channel();
        let reader = std::thread::spawn(move || {
            for _ in 0..3 {
                let mut prefix = [0; 4];
                output.read_exact(&mut prefix).unwrap();
                let size = u32::from_be_bytes(prefix) as usize;
                assert!((1..=65536).contains(&size));
                let mut bytes = vec![0; size];
                output.read_exact(&mut bytes).unwrap();
                tx.send(serde_json::from_slice::<Value>(&bytes).unwrap())
                    .unwrap();
            }
            assert_eq!(output.read(&mut [0]).unwrap(), 0);
        });
        let end = Instant::now() + Duration::from_secs(5);
        let nonce = "0123456789abcdef0123456789abcdef";
        let mut exchange = |frame: Value| {
            let bytes = frame.to_string();
            input
                .write_all(&(bytes.len() as u32).to_be_bytes())
                .unwrap();
            input.write_all(bytes.as_bytes()).unwrap();
            rx.recv_timeout(end.saturating_duration_since(Instant::now()))
                .unwrap()
        };
        let hello = json!({"type":"hello","session":nonce,"major":1,"minor":0,"capability":"computer","max_frame":65536});
        let mut ready = hello.clone();
        ready["type"] = json!("ready");
        assert_eq!(exchange(hello), ready);
        let request = json!({"version":profiles["version"],"operation":{"capabilities":{}}});
        let result = exchange(
            json!({"type":"request","id":1,"timeout_ms":3000,"session":nonce,"payload":request.to_string()}),
        );
        let profile = if row["number"].is_null() {
            "actions"
        } else {
            "visual"
        };
        let payload = json!({"capabilities":profiles[profile]}).to_string();
        assert_eq!(
            result,
            json!({"type":"result","id":1,"session":nonce,"payload":payload}),
            "{}",
            row["id"]
        );
        assert_eq!(
            exchange(json!({"type":"stop","session":nonce})),
            json!({"type":"stopped","session":nonce})
        );
        drop(input);
        while child.try_wait().unwrap().is_none() {
            assert!(Instant::now() < end, "unbounded passive shutdown");
            std::thread::sleep(Duration::from_millis(5));
        }
        assert!(child.wait().unwrap().success());
        reader.join().unwrap();
    }
}

#[test]
fn empty_setup_stops_on_denial_or_authentication_request() {
    // Exercise the shared X11 transport through its public focused-window API.
    let denied = SetupFailed {
        status: 0,
        protocol_major_version: 11,
        protocol_minor_version: 0,
        length: 1,
        reason: b"deny".to_vec(),
    };
    let more = SetupAuthenticate {
        status: 2,
        reason: b"more".to_vec(),
    };
    for reply in [denied.serialize(), more.serialize()] {
        let (client, mut peer) = UnixStream::pair().unwrap();
        peer.write_all(&reply).unwrap();
        peer.shutdown(Shutdown::Write).unwrap();
        let request = ObservationRequest {
            revoked: &AtomicBool::new(false),
            session: uuid::Uuid::from_u128(1),
            locator: 2,
            byte_budget: 4,
        };
        let error = with_focused_window(
            client,
            0,
            (vec![], vec![]),
            Instant::now() + Duration::from_secs(5),
            request,
            42,
            |_| -> std::io::Result<()> { panic!("unexpected window observation") },
        )
        .unwrap_err();
        let cause = error
            .get_ref()
            .unwrap()
            .downcast_ref::<ConnectError>()
            .unwrap();
        match cause {
            ConnectError::SetupFailed(response) => assert_eq!(reply, response.serialize()),
            ConnectError::SetupAuthenticate(response) => assert_eq!(reply, response.serialize()),
            _ => panic!("expected an explicit X11 setup refusal"),
        }
        let mut bytes = Vec::new();
        peer.read_to_end(&mut bytes).unwrap();
        assert_eq!(bytes.len(), 12);
        let (setup, tail) = SetupRequest::try_parse(&bytes).unwrap();
        assert_eq!(
            (setup.protocol_major_version, setup.protocol_minor_version),
            (11, 0)
        );
        assert!(setup.authorization_protocol_name.is_empty());
        assert!(setup.authorization_protocol_data.is_empty());
        assert!(tail.is_empty());
    }
}
