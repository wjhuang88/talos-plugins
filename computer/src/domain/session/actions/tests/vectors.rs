//! Offline consumer vectors. Use the real request parser, mask and session with a mock provider.
use super::*;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Targets {
    fixtures_only: bool,
    window: (u32, u32),
    buttons: Vec<ButtonCase>,
    observations: Vec<ObservationCase>,
    reject_operations: Vec<Value>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ButtonCase {
    id: String,
    scale: u32,
    controls: Vec<(Option<String>, Option<[u32; 4]>)>,
    pixel: [u32; 2],
    mask: bool,
    hit: Option<usize>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct ObservationCase {
    event: String,
    result: Value,
    deliveries: usize,
}

fn targets() -> Targets {
    let cases: Targets =
        serde_json::from_str(include_str!("../../../../../actions/vectors/targets.json")).unwrap();
    assert!(cases.fixtures_only);
    cases
}

#[test]
fn synthetic_attachment_matches_the_raw_bytes_for_consumers() {
    let images: Value =
        serde_json::from_str(include_str!("../../../../../actions/vectors/images.json")).unwrap();
    let hex = images["png_hex"].as_str().unwrap();
    let png = visual::example().png;
    let (pairs, remainder) = hex.as_bytes().as_chunks::<2>();
    assert!(remainder.is_empty());
    assert_eq!(pairs.len(), png.len());
    for (byte, pair) in png.iter().zip(pairs) {
        let pair = std::str::from_utf8(pair).unwrap();
        assert_eq!(u8::from_str_radix(pair, 16).unwrap(), *byte);
    }
}

#[test]
fn unix_masks_resolve_only_unique_button_interiors_in_original_pixels() {
    let cases = targets();
    let mut ids = HashSet::new();
    for case in cases.buttons {
        assert!(ids.insert(case.id.clone()));
        let controls: Vec<_> = case
            .controls
            .into_iter()
            .map(|(label, handle)| Control {
                role: label.map_or(Role::Edit, Role::Button),
                handle,
            })
            .collect();
        let mask = pixels::Mask::new(cases.window, case.scale, &controls, |bounds| *bounds);
        assert_eq!(mask.is_some(), case.mask, "{}", case.id);
        let [x, y] = case.pixel;
        assert_eq!(mask.and_then(|m| m.target(x, y)), case.hit, "{}", case.id);
    }
    assert_eq!(ids.len(), 14);
}

#[test]
fn rejects_out_of_profile_requests_before_dispatch() {
    let rejected = targets().reject_operations;
    assert_eq!(rejected.len(), 7);
    for op in rejected {
        assert!(parse(&request(op)).is_err());
    }
}

#[test]
fn every_gesture_requires_one_current_observation() {
    let frames: Vec<Value> =
        serde_json::from_str(include_str!("../../../../../actions/visual.json")).unwrap();
    let events = targets().observations;
    assert_eq!(
        events
            .iter()
            .map(|c| &c.event)
            .collect::<HashSet<_>>()
            .len(),
        15
    );
    for (index, name, path) in [
        (4, "scroll", "/target/pixel/observation"),
        (6, "click", "/target/pixel/observation"),
        (8, "press_key", "/observation"),
        (10, "type_text", "/observation"),
    ] {
        for case in &events {
            let event = case.event.as_str();
            let (mut app, window) = graphical();
            let (mut view, image) = picture(&mut app, window);
            if event != "metadata_only" {
                let (png, _) = image.unwrap().into_live_png().unwrap();
                assert_eq!(png, visual::example().png);
            }
            let mut op = frames[index]["request"]["operation"].clone();
            let id = op[name].pointer_mut(path).unwrap();
            *id = view["observed"]["observation"].take();
            match event {
                "fresh" | "metadata_only" | "cancel_before_effect" => {}
                "expired" => app.visual.as_mut().unwrap().expires = Instant::now(),
                "observe" => {
                    shot(&mut app, window);
                }
                "observe_semantic" => {
                    observe(&mut app, window);
                }
                "list_windows" => {
                    send(&mut app, json!({"list_windows":{"session":window.session}}));
                }
                "other_window" => id["window"]["window"] = json!(Uuid::from_u128(2)),
                "other_session" => id["window"]["session"] = json!(Uuid::from_u128(3)),
                "other_observation" => id["observation"] = json!(Uuid::from_u128(4)),
                "generation_changed" => mock(&app, window).generation.set(1),
                "layout_changed" => mock(&app, window).layout.set(1),
                "revoked_at_delivery" => mock(&app, window).revoke_at_call.set(true),
                "uncertain" => mock(&app, window).uncertain.set(true),
                "already_consumed" => {
                    assert_eq!(send(&mut app, op.clone()), json!({"completed":{}}));
                }
                _ => panic!("unknown event {event}"),
            }
            let cancelled = AtomicBool::new(event == "cancel_before_effect");
            let result = app
                .execute(&request(op), Instant::now() + LIFETIME, &cancelled)
                .unwrap();
            let actual: Value = serde_json::from_str(&result).unwrap();
            assert_eq!(actual, case.result, "{name} {event}");
            assert_eq!(app.ended, event != "fresh");
            let provider = app.inventory.bound();
            assert_eq!(
                provider.inputs.borrow().len(),
                case.deliveries,
                "{name} {event}"
            );
            assert!(provider.changes.borrow().is_empty());
            assert_eq!(
                provider.captures.get(),
                if event == "observe" { 2 } else { 1 }
            );
        }
    }
}
