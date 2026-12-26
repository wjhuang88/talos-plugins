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
        "const old=document.getElementById('increment');old.remove();document.body.prepend(old)",
        "const old=document.getElementById('increment');old.replaceWith(old.cloneNode(true))",
        "document.getElementById('increment').disabled=true",
        "const t=document.getElementById('increment').firstChild;t.data='Other';t.data='Increment'",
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

fn as_cmd(command: &Value) -> Command {
    Command::parse(
        json!({"domain":DOMAIN,"command":command})
            .to_string()
            .as_bytes(),
    )
    .ok()
    .unwrap()
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn sibling_isolation_and_frame_discovery() {
    let mut d = driver();
    let first = select(&mut d, 1);
    let second = select(&mut d, 2);
    let b = d.browser.as_mut().unwrap();
    assert_eq!(b.documents.len(), 3);
    let order = b.call("Page.getFrameTree", json!({})).unwrap();
    for child in order["frameTree"]["childFrames"].as_array().unwrap() {
        assert_eq!(child["frame"]["name"], "panel");
    }
    let mut allowed: Vec<_> = b
        .pipe
        .traffic
        .iter()
        .filter(|(m, _)| *m == "Fetch.fulfillRequest")
        .map(|(_, s)| s.as_str())
        .collect();
    allowed.sort_unstable();
    assert_eq!(allowed, [fixture::ROOT, fixture::SAME, fixture::CROSS]);
    let mut mixed = first.clone();
    mixed["frameRef"] = second["frameRef"].clone();
    assert_eq!(send(&mut d, &mixed)["outcome"], "notExecuted");
    assert_eq!(send(&mut d, &second)["kind"], "Ack");
    let b = d.browser.as_mut().unwrap();
    assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
    assert_eq!(counts(b, 1), json!(["Counter: 0", "0"]));
    assert_eq!(counts(b, 2), json!(["Counter: 1", "0"]));
    assert_eq!(send(&mut d, &first)["kind"], "Ack");
    let b = d.browser.as_mut().unwrap();
    assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
    assert_eq!(counts(b, 1), json!(["Counter: 1", "0"]));
    assert_eq!(counts(b, 2), json!(["Counter: 1", "0"]));
    d.close().unwrap();
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn replace_or_change_child_origin() {
    for new_origin in [false, true] {
        let mut d = driver();
        let click = select(&mut d, 2);
        let b = d.browser.as_mut().unwrap();
        let original = b.documents[2].id.clone();
        let js = if new_origin {
            "const f=document.querySelectorAll('iframe')[1]; f.src='/same'"
        } else {
            "const f=document.querySelectorAll('iframe')[1]; f.replaceWith(f.cloneNode(true))"
        };
        b.evaluate(0, js, true).unwrap();
        // Use the actual load of the replacement document as a barrier.
        let expected = if new_origin {
            fixture::SAME
        } else {
            fixture::CROSS
        };
        let id = loop {
            let tree = b.call("Page.getFrameTree", json!({})).unwrap();
            let children = &tree["frameTree"]["childFrames"];
            let Some(child) = children.as_array().and_then(|list| {
                list.iter().find(|entry| {
                    let f = &entry["frame"];
                    f["url"] == expected
                        && f["id"] != b.documents[1].id
                        && (new_origin || f["id"] != original)
                })
            }) else {
                continue;
            };
            let frame = &child["frame"];
            let id = frame["id"].as_str().unwrap();
            assert_eq!(
                frame["securityOrigin"],
                if new_origin {
                    fixture::ORIGIN
                } else {
                    fixture::CROSS_ORIGIN
                }
            );
            b.pipe
                .wait_for_load(&b.session, id, frame["loaderId"].as_str().unwrap())
                .unwrap();
            break id.to_owned();
        };
        assert_eq!(b.execute(as_cmd(&click)), Err(Error::Context));
        let world = b
            .call(
                "Page.createIsolatedWorld",
                json!({"frameId":id,"worldName":"observer"}),
            )
            .unwrap();
        let witness=b.call("Runtime.evaluate",json!({
            "contextId":world["executionContextId"],
            "expression":"[document.getElementById('count').textContent,document.getElementById('misses').textContent]",
            "returnByValue":true
        })).unwrap();
        assert_eq!(witness["result"]["value"], json!(["Counter: 0", "0"]));
        assert_eq!(counts(b, 0), json!(["Counter: 0", "0"]));
        assert_eq!(counts(b, 1), json!(["Counter: 0", "0"]));
        assert_eq!(send(&mut d, &click)["outcome"], "notExecuted");
        assert!(d.ended);
    }
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn switch_away_and_back() {
    let mut d = driver();
    let click = select(&mut d, 1);
    let b = d.browser.as_mut().unwrap();
    let page = b
        .pipe
        .call(None, "Target.createTarget", json!({"url":"about:blank"}))
        .unwrap();
    b.pipe
        .call(
            None,
            "Target.activateTarget",
            json!({"targetId":page["targetId"]}),
        )
        .unwrap();
    assert_eq!(
        b.evaluate(0, "document.visibilityState", true).unwrap()["value"],
        "hidden"
    );
    b.pipe
        .call(None, "Target.activateTarget", json!({"targetId":b.page}))
        .unwrap();
    b.pipe
        .call(
            None,
            "Target.closeTarget",
            json!({"targetId":page["targetId"]}),
        )
        .unwrap();
    assert_eq!(
        b.evaluate(0, "document.visibilityState", true).unwrap()["value"],
        "visible"
    );
    assert_eq!(b.execute(as_cmd(&click)), Err(Error::Context));
    assert_eq!(counts(b, 1), json!(["Counter: 0", "0"]));
    assert_eq!(send(&mut d, &click)["outcome"], "notExecuted");
    assert!(d.ended);
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn disconnect_ends_all_references() {
    let mut d = driver();
    let click = select(&mut d, 2);
    crate::teardown::disconnect(&mut d.browser.as_mut().unwrap().process);
    assert_eq!(
        send(&mut d, &click),
        json!({"kind":"Failure","operation":"click","code":"ContextUnavailable","outcome":"notExecuted"})
    );
    assert!(d.ended && d.browser.is_none());
    assert_eq!(
        send(&mut d, &json!({"operation":"tab-list"}))["code"],
        "ContextUnavailable"
    );
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn cancelled_before_dispatch() {
    let mut d = driver();
    let click = select(&mut d, 2);
    let b = d.browser.as_mut().unwrap();
    let before = b.pipe.sent();
    b.pipe.control.cancelled = || true;
    assert_eq!(b.execute(as_cmd(&click)), Err(Error::Cancelled));
    // The transport increments its sequence before it checks the write
    // budget, but no command bytes can be dispatched on a cancelled call.
    assert_eq!(b.pipe.last_send(), before);
    let raw = json!({"domain":DOMAIN,"command":click}).to_string();
    let answer = d.request_until(
        raw.as_bytes(),
        Instant::now() + Duration::from_secs(5),
        || true,
    );
    assert_eq!(answer["outcome"], "notExecuted");
    assert!(d.ended && d.browser.is_none());
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn redirect_never_reaches_loopback() {
    if std::env::current_exe().unwrap() == Path::new("/witness") {
        crate::probe::inside();
        return;
    }
    crate::probe::ENABLED.set(true);
    let mut d = driver();
    let _ = select(&mut d, 0);
    let b = d.browser.as_mut().unwrap();
    crate::probe::ENABLED.set(false);
    b.pipe.redirect = true;
    b.pipe.traffic.clear();
    let result = b
        .call("Page.navigate", json!({"url":fixture::ROOT}))
        .unwrap();
    assert_eq!(result["errorText"], "net::ERR_BLOCKED_BY_CLIENT");
    assert_eq!(
        b.pipe
            .traffic
            .iter()
            .filter(|(_, url)| url == "http://127.0.0.1:18082/blocked")
            .map(|(m, _)| *m)
            .collect::<Vec<_>>(),
        ["Fetch.failRequest"]
    );
    assert!(b.pipe.changed);
    d.close().unwrap();
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn cancellation_after_a_possible_effect_ends_the_session() {
    let mut d = driver();
    let click = select(&mut d, 0);
    d.browser.as_mut().unwrap().cancel_after_effect = true;
    let reply = send(&mut d, &click);
    assert_eq!(reply["outcome"], "unknown");
    assert_eq!(reply["code"], "IndeterminateExecution");
    assert_eq!(d.witness, Some(json!(["Counter: 1", "0"])));
    assert!(d.ended && d.browser.is_none());
    assert_eq!(send(&mut d, &click)["code"], "ContextUnavailable");
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn read_never_echoes_substituted_page_data() {
    let mut d = driver();
    let click = select(&mut d, 2);
    d.browser
        .as_mut()
        .unwrap()
        .evaluate(
            2,
            "document.getElementById('count').textContent=document.querySelector('input').value",
            true,
        )
        .unwrap();
    let read = json!({"operation":"read","tabRef":click["tabRef"],"frameRef":click["frameRef"]});
    assert_eq!(
        send(&mut d, &read),
        json!({"kind":"Failure","code":"ContextUnavailable","operation":"read","outcome":"notExecuted"})
    );
    assert!(d.ended);
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn no_late_read_after_observation_cutoff() {
    let mut d = driver();
    let click = select(&mut d, 1);
    let read = json!({"operation":"read","tabRef":click["tabRef"],"frameRef":click["frameRef"]});
    d.browser.as_mut().unwrap().expire_observation = true;
    assert_eq!(
        send(&mut d, &read),
        json!({"kind":"Failure","code":"ContextUnavailable","operation":"read","outcome":"notExecuted"})
    );
    assert!(d.ended && d.browser.is_none());
}

#[test]
fn an_expired_operation_never_launches() {
    let mut d = Driver::new(Path::new("/absent"));
    let request = json!({"domain":DOMAIN,"command":{"operation":"tab-list"}});
    let reply = d.request_until(request.to_string().as_bytes(), Instant::now(), || false);
    assert_eq!(reply["outcome"], "notExecuted");
    assert!(d.browser.is_none() && d.ended);
}

#[test]
#[ignore = "requires a disposable Chromium"]
fn hidden_or_obscured_frame_is_not_an_interactive_target() {
    for change in [
        "document.querySelectorAll('iframe')[1].style.opacity='0'",
        "const f=document.querySelectorAll('iframe')[1]; const r=f.getBoundingClientRect(); const cover=document.createElement('div');cover.style.cssText='position:fixed;inset:0;z-index:1';document.body.appendChild(cover)",
    ] {
        let mut d = driver();
        let click = select(&mut d, 2);
        let b = d.browser.as_mut().unwrap();
        b.evaluate(0, change, true).unwrap();
        assert_eq!(b.execute(as_cmd(&click)), Err(Error::Context));
        assert_eq!(counts(b, 2), json!(["Counter: 0", "0"]));
        let snap =
            json!({"operation":"snapshot","tabRef":click["tabRef"],"frameRef":click["frameRef"]});
        assert_eq!(send(&mut d, &snap)["code"], "ContextUnavailable");
        assert!(d.ended && d.browser.is_none());
    }
}
