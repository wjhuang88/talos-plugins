//! Consumer-readable examples. Never infer support from the OS name or a count.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Profiles {
    version: String,
    session: Vec<String>,
    actions: Vec<String>,
    visual_suffixes: Vec<Vec<String>>,
    invalid_suffixes: Vec<Vec<String>>,
    keys: Vec<String>,
}

fn profiles() -> Profiles {
    serde_json::from_str(include_str!("../../../../../actions/profiles.json")).unwrap()
}

#[test]
fn profile_vectors_agree_with_the_existing_transcripts() {
    let p = profiles();
    assert_eq!(p.version, "talos.computer.executor/v1");
    assert_eq!(
        p.session,
        [
            "capabilities",
            "open_session",
            "list_windows",
            "observe_semantic",
            "set_value",
            "close_session"
        ]
    );
    assert_eq!(p.visual_suffixes.len(), 16);
    assert!(p.visual_suffixes.iter().collect::<HashSet<_>>().len() == 16);
    for invalid in &p.invalid_suffixes {
        assert!(!invalid.is_empty() && !p.visual_suffixes.contains(invalid));
    }
    for (text, mask) in [
        (include_str!("../../../../../actions/semantic.json"), None),
        (include_str!("../../../../../actions/buttons.json"), Some(1)),
        (include_str!("../../../../../actions/visual.json"), Some(15)),
    ] {
        let transcript: Vec<Value> = serde_json::from_str(text).unwrap();
        let mut expected = p.actions.clone();
        if let Some(mask) = mask {
            expected.extend_from_slice(&p.visual_suffixes[mask]);
        }
        assert_eq!(transcript[0]["result"], json!({"capabilities": expected}));
        for pair in transcript {
            assert_eq!(pair["request"]["version"], p.version);
            parse(&serde_json::to_vec(&pair["request"]).unwrap()).unwrap();
        }
    }
    assert_eq!(
        p.keys,
        [
            "enter",
            "escape",
            "tab",
            "backspace",
            "left",
            "right",
            "up",
            "down"
        ]
    );
    for key in p.keys {
        let parsed: Key = serde_json::from_value(json!(key)).unwrap();
        assert_eq!(serde_json::to_value(parsed).unwrap(), key);
    }
}

#[test]
fn all_visual_subsets_gate_each_gesture_before_any_provider_call() {
    let p = profiles();
    for (mask, suffix) in p.visual_suffixes.iter().enumerate() {
        let inputs = Inputs {
            click: mask & 1 != 0,
            scroll: mask & 2 != 0,
            type_text: mask & 4 != 0,
            press_key: mask & 8 != 0,
        };
        let names: Vec<_> = suffix.iter().map(String::as_str).collect();
        for op in ["click", "scroll", "type_text", "press_key"] {
            let (mut app, window) = graphical_subset(inputs, &names);
            let id = shot(&mut app, window);
            let target = json!({"pixel":{"observation":id,"x":1,"y":0}});
            let request = match op {
                "click" => json!({"click":{"target":target}}),
                "scroll" => json!({"scroll":{"target":target,"horizontal":0,"vertical":-1}}),
                "type_text" => json!({"type_text":{"observation":id,"text":"hello"}}),
                _ => json!({"press_key":{"observation":id,"key":"right"}}),
            };
            let probes = mock(&app, window).probes.get();
            let value = send(&mut app, request);
            let provider = mock(&app, window);
            if names.contains(&op) {
                assert_eq!(value, json!({"completed":{}}));
                assert_eq!(provider.inputs.borrow().len(), 1);
            } else {
                assert_eq!(value, "unsupported");
                assert_eq!(provider.probes.get(), probes);
                assert!(provider.inputs.borrow().is_empty() && app.ended);
            }
        }
    }
}

#[test]
fn visual_provider_cannot_upgrade_a_semantic_negotiation() {
    for (images, exchange) in [(false, false), (false, true), (true, false)] {
        let mut app = Test::bind(44).unwrap();
        app.images = images;
        let (caps, image) = app
            .exchange(
                &request(json!({"capabilities":{}})),
                Instant::now() + LIFETIME,
                &AtomicBool::new(false),
                exchange,
            )
            .unwrap();
        assert_eq!(
            serde_json::from_str::<Value>(&caps).unwrap(),
            json!({"capabilities": profiles().actions})
        );
        assert!(!app.images && image.is_none());
        assert_eq!(app.inventory.bound().probes.get(), 0);
        let open = send(&mut app, json!({"open_session":{}}));
        let list = send(
            &mut app,
            json!({"list_windows":{"session":open["session_opened"]}}),
        );
        let window = serde_json::from_value(list["windows"][0].clone()).unwrap();
        let (reply, attachment) = picture(&mut app, window);
        assert_eq!(reply, "unsupported");
        assert!(attachment.is_none() && app.ended);
        assert_eq!(app.inventory.bound().captures.get(), 0);
    }
}

#[test]
fn image_metadata_alone_cannot_grant_a_gesture() {
    for case in 0..3 {
        for op in ["click", "scroll", "type_text", "press_key"] {
            let (mut app, window) = graphical();
            let (receipt, mut attachment) = picture(&mut app, window);
            let id = &receipt["observed"]["observation"];
            let target = json!({"pixel":{"observation":id,"x":1,"y":0}});
            let operation = match op {
                "click" => json!({"click":{"target":target}}),
                "scroll" => json!({"scroll":{"target":target,"horizontal":1,"vertical":0}}),
                "type_text" => json!({"type_text":{"observation":id,"text":"x"}}),
                _ => json!({"press_key":{"observation":id,"key":"tab"}}),
            };
            match case {
                0 => drop(attachment.take().unwrap()),
                1 => {
                    let mut expired = attachment.take().unwrap();
                    expired.handoff = Instant::now();
                    assert!(expired.into_live_png().is_none());
                }
                _ => {} // Still held by the caller when trying the gesture.
            }
            let before = mock(&app, window).probes.get();
            assert_eq!(send(&mut app, operation), "stale_target");
            assert!(app.ended && app.visual.is_none());
            assert_eq!(mock(&app, window).probes.get(), before);
            assert!(mock(&app, window).inputs.borrow().is_empty());
            assert!(attachment.and_then(Image::into_live_png).is_none());
        }
    }
}

#[test]
fn semantic_reads_and_effects_share_the_reference_budget() {
    let (mut app, window) = listed();
    let end = Instant::now() + Duration::from_secs(55);
    let live = AtomicBool::new(false);
    let metadata = app
        .execute(&request(json!({"observe_semantic":window})), end, &live)
        .unwrap();
    let view: Value = serde_json::from_str(&metadata).unwrap();
    let limit = app.observation.as_ref().unwrap().expires;
    assert!(limit < end);
    assert_eq!(mock(&app, window).deadline.get(), Some(limit));
    let next = Instant::now() + Duration::from_secs(3);
    app.observation.as_mut().unwrap().expires = next;
    let output = app
        .execute(&request(invoke(&view["semantic_observed"])), end, &live)
        .unwrap();
    assert_eq!(output, r#"{"completed":{}}"#);
    assert_eq!(mock(&app, window).deadline.get(), Some(next));
}
