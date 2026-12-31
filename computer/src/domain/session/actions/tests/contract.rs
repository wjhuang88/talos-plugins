//! Consumer-readable examples. Never infer support from the OS name or a count.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Profiles {
    version: String,
    session: Vec<String>,
    actions: Vec<String>,
    visual: Vec<String>,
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
    assert_eq!(
        p.visual,
        p.actions
            .iter()
            .cloned()
            .chain(visual::SUFFIX.map(String::from))
            .collect::<Vec<_>>()
    );
    for (text, expected) in [
        (
            include_str!("../../../../../actions/semantic.json"),
            &p.actions,
        ),
        (
            include_str!("../../../../../actions/buttons.json"),
            &p.visual,
        ),
        (
            include_str!("../../../../../actions/visual.json"),
            &p.visual,
        ),
    ] {
        let transcript: Vec<Value> = serde_json::from_str(text).unwrap();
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
fn no_partial_or_reordered_profile_matches_visual_negotiation() {
    let p = profiles();
    let mut app = Test::bind(44).unwrap();
    app.images = true;
    let (caps, image) = app
        .exchange(
            &request(json!({"capabilities":{}})),
            Instant::now() + LIFETIME,
            &AtomicBool::new(false),
            true,
        )
        .unwrap();
    let caps: Value = serde_json::from_str(&caps).unwrap();
    assert!(image.is_none());
    assert_eq!(caps, json!({"capabilities":p.visual}));
    assert_eq!(
        p.invalid_suffixes.iter().collect::<HashSet<_>>().len(),
        p.invalid_suffixes.len()
    );
    for mask in 0..15 {
        let suffix: Vec<_> = visual::SUFFIX
            .iter()
            .enumerate()
            .filter(|(i, _)| *i == 0 || mask & (1 << (i - 1)) != 0)
            .map(|(_, s)| s.to_string())
            .collect();
        assert!(p.invalid_suffixes.contains(&suffix));
    }
    for invalid in p.invalid_suffixes {
        let mut names = p.actions.clone();
        names.extend(invalid);
        assert_ne!(caps, json!({"capabilities":names}));
    }
    assert_eq!(app.inventory.bound().probes.get(), 0);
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
