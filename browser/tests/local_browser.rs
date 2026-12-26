use serde_json::{Value, json};
use std::path::Path;
use talos_browser::Driver;

fn send(d: &mut Driver, command: Value) -> Value {
    let raw = serde_json::to_vec(&json!({"domain":"talos.browser.executor/v2","command":command}))
        .unwrap();
    d.request(&raw)
}

#[test]
fn require_one_object_before_launch() {
    let mut d = Driver::new(Path::new("/absent"));
    for prefix in ["", " \n\t\r "] {
        let sequence =
            format!(r#"{prefix}["talos.browser.executor/v2",{{"operation":"tab-list"}}]"#);
        assert_eq!(d.request(sequence.as_bytes())["code"], "InvalidRequest");
        let nested =
            format!(r#"{prefix}{{"domain":"talos.browser.executor/v2","command":["tab-list"]}}"#);
        assert_eq!(d.request(nested.as_bytes())["code"], "InvalidRequest");
        let object = format!(
            r#"{prefix}{{"domain":"talos.browser.executor/v2","command":{{"operation":"tab-new"}}}}"#
        );
        assert_eq!(d.request(object.as_bytes())["code"], "UnsupportedOperation");
    }
    assert_eq!(
        send(&mut d, json!({"operation":"frame-tree","tabRef":"x"}))["code"],
        "InvalidReference"
    );
    d.close().unwrap();
}

#[test]
fn no_launch_on_invalid_input_or_an_unsupported_command() {
    let mut d = Driver::new(Path::new("/absent"));
    for bytes in [b"{}".as_slice(), b"\xff", b"null"] {
        assert_eq!(d.request(bytes)["code"], "InvalidRequest");
    }
    assert_eq!(
        send(&mut d, json!({"operation":"tab-new"}))["code"],
        "UnsupportedOperation"
    );
    assert_eq!(
        send(&mut d, json!({"operation":"frame-tree","tabRef":"wrong"}))["code"],
        "InvalidReference"
    );
    d.close().unwrap();
}

#[test]
#[ignore = "requires an explicit system Chromium and sandbox"]
fn one_button() {
    let path = std::env::var_os("TALOS_TEST_CHROMIUM").unwrap();
    let mut d = Driver::new(Path::new(&path));
    let tabs = send(&mut d, json!({"operation":"tab-list"}));
    assert_eq!(tabs["kind"], "Tabs", "{tabs}");
    let tab = &tabs["entries"][0]["tabRef"];
    let frames = send(&mut d, json!({"operation":"frame-tree","tabRef":tab}));
    assert_eq!(frames["kind"], "Frames", "{frames}");
    let root = &frames["entries"][0]["frameRef"];
    let request = json!({"operation":"snapshot","tabRef":tab,"frameRef":root});
    let snap = send(&mut d, request.clone());
    assert_eq!(snap["kind"], "Snapshot", "{snap}");
    let next = send(&mut d, request);
    assert_ne!(next["snapshotRef"], snap["snapshotRef"]);
    assert_ne!(
        next["nodes"][0]["elementRef"],
        snap["nodes"][0]["elementRef"]
    );
    let mut refs = std::collections::HashSet::new();
    for token in [
        tab,
        root,
        &snap["snapshotRef"],
        &snap["nodes"][0]["elementRef"],
        &next["snapshotRef"],
        &next["nodes"][0]["elementRef"],
    ] {
        let value = token.as_str().unwrap();
        assert_eq!(value.len(), 32);
        assert_ne!(value, "0".repeat(32));
        assert!(
            value
                .bytes()
                .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
        );
        assert!(refs.insert(value));
    }
    assert_eq!(
        snap,
        json!({"kind":"Snapshot","snapshotRef":snap["snapshotRef"],"nodes":[
        {"elementRef":snap["nodes"][0]["elementRef"],"role":"button","name":"Increment","states":[],"parentElementRef":null}],"truncated":false})
    );
    d.close().unwrap();
}

#[test]
#[ignore = "requires an explicit system Chromium and sandbox"]
fn consume_fresh_snapshot_once() {
    let path = std::env::var_os("TALOS_TEST_CHROMIUM").unwrap();
    let mut d = Driver::new(Path::new(&path));
    let tabs = send(&mut d, json!({"operation":"tab-list"}));
    let tab = &tabs["entries"][0]["tabRef"];
    let frames = send(&mut d, json!({"operation":"frame-tree","tabRef":tab}));
    let frame = &frames["entries"][0]["frameRef"];
    let command = json!({"operation":"snapshot","tabRef":tab,"frameRef":frame});
    let click = |snapshot: Value| json!({"operation":"click","tabRef":tab,"frameRef":frame,"snapshotRef":snapshot["snapshotRef"],"elementRef":snapshot["nodes"][0]["elementRef"]});
    let old = click(send(&mut d, command.clone()));
    let fresh = click(send(&mut d, command));
    assert_eq!(send(&mut d, old)["code"], "StaleElementReference");
    assert_eq!(
        send(&mut d, fresh.clone()),
        json!({"kind":"Ack","operation":"click","status":"ok"})
    );
    assert_eq!(send(&mut d, fresh)["outcome"], "notExecuted");
    d.close().unwrap();
}

#[test]
#[ignore = "requires an explicit system Chromium and sandbox"]
fn frame_local_counter() {
    let path = std::env::var_os("TALOS_TEST_CHROMIUM").unwrap();
    let mut d = Driver::new(Path::new(&path));
    let list = json!({"operation":"tab-list"});
    let tabs = send(&mut d, list.clone());
    assert_eq!(tabs["kind"], "Tabs", "{tabs}");
    let tab = &tabs["entries"][0]["tabRef"];
    let tree = json!({"operation":"frame-tree","tabRef":tab});
    let frames = send(&mut d, tree.clone());
    let entries = frames["entries"].as_array().unwrap();
    assert_eq!(entries.len(), 3);
    let root = &entries[0]["frameRef"];
    let mut clicks = Vec::new();
    let mut reads = Vec::new();
    for (i, e) in entries.iter().enumerate() {
        let frame = &e["frameRef"];
        let origin = if i == 2 {
            "http://127.0.0.1:18081"
        } else {
            "http://127.0.0.1:18080"
        };
        assert_eq!(
            *e,
            json!({"origin":origin,"readiness":"Ready","frameRef":frame,"parentFrameRef":(i>0).then_some(root)})
        );
        let read = json!({"operation":"read","tabRef":tab,"frameRef":frame});
        assert_eq!(
            send(&mut d, read.clone()),
            json!({"kind":"Read","text":"Counter: 0","truncated":false})
        );
        reads.push(read);
        let snap = send(
            &mut d,
            json!({"operation":"snapshot","tabRef":tab,"frameRef":frame}),
        );
        assert_eq!(snap["kind"], "Snapshot", "{snap}");
        clicks.push(json!({"operation":"click","tabRef":tab,"frameRef":frame,"snapshotRef":snap["snapshotRef"],"elementRef":snap["nodes"][0]["elementRef"]}));
    }
    let mut counters = [0; 3];
    for i in [2, 1, 0] {
        let mut wrong = clicks[i].clone();
        wrong["frameRef"] = entries[(i + 1) % 3]["frameRef"].clone();
        assert_eq!(send(&mut d, wrong)["outcome"], "notExecuted");
        assert_eq!(send(&mut d, clicks[i].clone())["kind"], "Ack");
        counters[i] += 1;
        for (j, read) in reads.iter().enumerate() {
            assert_eq!(
                send(&mut d, read.clone())["text"],
                format!("Counter: {}", counters[j])
            );
        }
    }
    assert_eq!(tabs, send(&mut d, list));
    assert_eq!(frames, send(&mut d, tree));
    d.close().unwrap();
}

#[test]
fn cancellation_and_expiry_also_retire_rejected_calls() {
    use std::time::{Duration, Instant};
    for cancelled in [false, true] {
        for command in [
            json!({"operation":"tab-close","tabRef":"t"}),
            json!({"operation":"bogus"}),
        ] {
            let mut d = Driver::new(Path::new("/absent"));
            let rejected = json!({"domain":"talos.browser.executor/v2","command":command});
            let now = Instant::now();
            let (deadline, check): (Instant, fn() -> bool) = if cancelled {
                (now + Duration::from_secs(5), || true)
            } else {
                (now, || false)
            };
            let failure = d.request_until(rejected.to_string().as_bytes(), deadline, check);
            assert_eq!(failure["outcome"], "notExecuted");
            assert_eq!(
                send(&mut d, json!({"operation":"frame-tree","tabRef":"t"}))["code"],
                "ContextUnavailable"
            );
        }
    }
}
