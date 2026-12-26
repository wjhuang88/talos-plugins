//! Faults and measurement exist only in this unit-test binary.
use super::*;
use crate::domain::DOMAIN;

pub(super) fn counts(b: &mut Browser, index: usize) -> Value {
    b.evaluate(index,"[document.getElementById('count').textContent, document.getElementById('misses').textContent]",true)
        .unwrap()["value"].clone()
}

fn driver() -> Driver {
    Driver::new(Path::new(&std::env::var_os("TALOS_TEST_CHROMIUM").unwrap()))
}

fn send(d: &mut Driver, command: &Value) -> Value {
    let raw = serde_json::to_vec(&json!({"domain":DOMAIN,"command":command})).unwrap();
    d.request(&raw)
}

fn select(d: &mut Driver, index: usize) -> Value {
    let tabs = send(d, &json!({"operation":"tab-list"}));
    let tab = &tabs["entries"][0]["tabRef"];
    let frames = send(d, &json!({"operation":"frame-tree","tabRef":tab}));
    let frame = &frames["entries"][index]["frameRef"];
    let snap = send(
        d,
        &json!({"operation":"snapshot","tabRef":tab,"frameRef":frame}),
    );
    assert_eq!(snap["kind"], "Snapshot");
    json!({"operation":"click","tabRef":tab,"frameRef":frame,"snapshotRef":snap["snapshotRef"],"elementRef":snap["nodes"][0]["elementRef"]})
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn actual_click_and_replay() {
    let mut d = driver();
    let old = select(&mut d, 0);
    let click = select(&mut d, 0);
    let b = d.browser.as_mut().unwrap();
    assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
    let before = b.pipe.sent();
    for op in crate::domain::DISABLED {
        let output = send(&mut d, &json!({"operation":op}));
        assert_eq!(output["code"], "UnsupportedOperation");
    }
    assert_eq!(d.browser.as_ref().unwrap().pipe.sent(), before);
    for key in ["tabRef", "frameRef", "snapshotRef", "elementRef"] {
        let mut bad = click.clone();
        bad[key] = json!("invalid");
        assert_eq!(send(&mut d, &bad)["outcome"], "notExecuted");
    }
    assert_eq!(send(&mut d, &old)["code"], "StaleElementReference");
    assert_eq!(
        counts(d.browser.as_mut().unwrap(), 0),
        json!(["Counter: 0", "0"])
    );
    assert_eq!(
        send(&mut d, &click),
        json!({"kind":"Ack","operation":"click","status":"ok"})
    );
    assert_eq!(send(&mut d, &click)["outcome"], "notExecuted");
    let b = d.browser.as_mut().unwrap();
    assert_eq!(counts(b, 0), json!(["Counter: 1", "0"]));
    assert_eq!(counts(b, 1), json!(["Counter: 0", "0"]));
    d.close().unwrap();
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn detached_or_replaced_object_gets_no_effect() {
    for js in [
        "document.getElementById('increment').remove()",
        "const old=document.getElementById('increment');old.replaceWith(old.cloneNode(true))",
        "document.getElementById('increment').disabled=true",
        "document.body.insertAdjacentHTML('afterbegin', '<label for=increment>Other</label>')",
    ] {
        let mut d = driver();
        let click = select(&mut d, 0);
        let b = d.browser.as_mut().unwrap();
        // Independent document capture detects a click even on a cloned node
        // whose own event listener was not copied.
        b.evaluate(
            0,
            "globalThis.events=0; document.addEventListener('click',()=>events++,true)",
            true,
        )
        .unwrap();
        b.evaluate(0, js, true).unwrap();
        assert_eq!(send(&mut d, &click)["code"], "StaleElementReference");
        let b = d.browser.as_mut().unwrap();
        assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
        assert_eq!(b.evaluate(0, "events", true).unwrap()["value"], 0);
        d.close().unwrap();
    }
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn replaced_document_with_same_url() {
    let mut d = driver();
    let click = select(&mut d, 0);
    let b = d.browser.as_mut().unwrap();
    let result = b
        .call("Page.navigate", json!({"url":fixture::ROOT}))
        .unwrap();
    let loader = result["loaderId"].as_str().unwrap();
    assert_ne!(loader, b.document);
    b.pipe.wait_for_load(&b.session, &b.page, loader).unwrap();
    let cmd = Command::parse(
        json!({"domain":DOMAIN,"command":click})
            .to_string()
            .as_bytes(),
    )
    .ok()
    .unwrap();
    assert_eq!(b.execute(cmd), Err(Error::Context));
    let witness=b.call("Runtime.evaluate",json!({
        "expression":"[document.getElementById('count').textContent,document.getElementById('misses').textContent]",
        "returnByValue":true
    })).unwrap();
    assert_eq!(witness["result"]["value"], json!(["Counter: 0", "0"]));
    assert_eq!(send(&mut d, &click)["outcome"], "notExecuted");
    assert!(d.ended && d.browser.is_none());
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn suppress_a_completed_dispatch_reply() {
    let mut d = driver();
    let click = select(&mut d, 0);
    d.browser.as_mut().unwrap().drop_mutation_reply = true;
    let lost = send(&mut d, &click);
    assert_eq!(
        lost,
        json!({"kind":"Failure","operation":"click","code":"IndeterminateExecution","outcome":"unknown"})
    );
    assert_eq!(d.witness, Some(json!(["Counter: 1", "0"])));
    assert!(d.ended && d.browser.is_none());
    assert_eq!(send(&mut d, &click)["code"], "ContextUnavailable");
    assert_eq!(
        send(&mut d, &json!({"operation":"tab-list"}))["code"],
        "ContextUnavailable"
    );
    assert!(d.browser.is_none());
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn navigation_during_click_invalidates_ack() {
    let mut d = driver();
    let click = select(&mut d, 0);
    let b = d.browser.as_mut().unwrap();
    b.evaluate(0, "document.getElementById('increment').addEventListener('click',()=>location.hash='changed')",true).unwrap();
    let response = send(&mut d, &click);
    assert_eq!(response["code"], "IndeterminateExecution");
    assert_eq!(response["outcome"], "unknown");
    assert!(d.ended && d.browser.is_none());
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn reject_foreign_references() {
    let mut previous = driver();
    let foreign = select(&mut previous, 0);
    previous.close().unwrap();
    let mut d = driver();
    let click = select(&mut d, 0);
    for field in ["tabRef", "frameRef", "snapshotRef", "elementRef"] {
        let mut mixed = click.clone();
        mixed[field] = foreign[field].clone();
        assert_eq!(send(&mut d, &mixed)["outcome"], "notExecuted");
    }
    let b = d.browser.as_mut().unwrap();
    assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
    assert_eq!(counts(b, 1), json!(["Counter: 0", "0"]));
    d.close().unwrap();
}
