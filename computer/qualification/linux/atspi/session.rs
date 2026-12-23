//! Trusted, fixed-input acceptance caller for verify-session.py's disposable
//! GTK window only. No dynamic loading, child helper or interpreter calls.
use serde_json::{Value, json};
use std::{
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};
use talos_computer_helper::ComputerSession;

fn main() -> Result<(), &'static str> {
    if std::env::var("TALOS_DISPOSABLE_GTK").as_deref() != Ok("embedded-session") {
        return Err("use the isolated Computer qualification runner");
    }
    let mut args = std::env::args().skip(1);
    let pid = args
        .next()
        .and_then(|s| s.parse().ok())
        .ok_or("expected fixture PID")?;
    let index: usize = args
        .next()
        .and_then(|s| s.parse().ok())
        .ok_or("expected fixture window")?;
    let mut backend = ComputerSession::new(pid)?;
    let cancel = AtomicBool::new(false);
    let mut call = |operation: Value| -> Result<Value, &'static str> {
        let payload = json!({"version":"talos.computer.executor/v1","operation":operation});
        let reply = backend.execute(
            payload.to_string().as_bytes(),
            Instant::now() + Duration::from_secs(5),
            &cancel,
        )?;
        serde_json::from_str(&reply).map_err(|_| "bad session reply")
    };
    let session = call(json!({"open_session":{}}))?["session_opened"].clone();
    let windows = call(json!({"list_windows":{"session":session}}))?;
    let window = &windows["windows"][index];
    let snapshot = call(json!({"observe_semantic":window}))?;
    let snapshot = &snapshot["semantic_observed"];
    let elements = snapshot["elements"].as_array().ok_or("missing controls")?;
    if elements.len() != 1 {
        return Err("expected one control");
    }
    let target = json!({"observation":snapshot["observation"],"element":elements[0]});
    if call(json!({"set_value":{"target":target,"value":"Rust ✓"}}))? != json!({"completed":{}})
        || call(json!({"close_session":{"session":session}}))? != json!({"completed":{}})
    {
        return Err("missing completion");
    }
    Ok(())
}
