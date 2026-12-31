use super::*;
use std::cell::{Cell, RefCell};

#[derive(Default)]
struct Mock {
    probes: Cell<usize>,
    generation: Cell<u32>,
    changes: RefCell<Vec<(u32, String)>>,
    renamed: RefCell<Option<String>>,
    child: Cell<u32>,
    uncertain: Cell<bool>,
    revoked: Cell<bool>,
    revoke_at_call: Cell<bool>,
    captures: Cell<u32>,
    frame: Cell<Option<fn() -> Capture>>,
    deadline: Cell<Option<Instant>>,
    at_capture: Cell<Option<Instant>>,
    withdraw_before_handoff: Cell<bool>,
    capture_change: Cell<bool>,
    no_images: Cell<bool>,
    subset: Cell<Option<Inputs>>,
    layout: Cell<u32>,
    layout_change: Cell<bool>,
    inputs: RefCell<Vec<String>>,
}

impl Desktop for Mock {
    type Handle = u32;
    fn bind(_: u32) -> Option<Self> {
        Some(Self::default())
    }
    fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<u32>> {
        self.probes.set(self.probes.get() + 1);
        allowed().then_some(vec![5, 7])
    }
}

impl Provider for Mock {
    type State = u32;
    type Child = u32;
    type Layout = u32;
    fn begin(&self, end: Instant) {
        self.deadline.set(Some(end));
    }
    fn visual_inputs(&self) -> Option<Inputs> {
        (!self.no_images.get()).then(|| self.subset.get().unwrap_or(Inputs::ALL))
    }
    fn layout(&self, _: &u32, live: impl Fn() -> bool) -> Option<u32> {
        live().then(|| self.layout.get())
    }
    fn current_layout(&self, _: &u32, saved: &u32, live: impl Fn() -> bool) -> bool {
        live() && self.layout.get() == *saved
    }
    fn deliver(
        &self,
        state: &u32,
        saved: &u32,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        if self.revoke_at_call.get() {
            self.revoked.set(true);
        }
        if !self.current_layout(state, saved, current) || !live() {
            return WriteOutcome::Refused;
        }
        self.inputs.borrow_mut().push(match gesture {
            Gesture::Click(x, y) => format!("click {x} {y}"),
            Gesture::Scroll(x, y, h, v) => format!("scroll {x} {y} {h} {v}"),
            Gesture::Insert(s) => format!("insert {s}"),
            Gesture::Press(key) => serde_json::to_string(&key).unwrap(),
        });
        if self.uncertain.get() {
            WriteOutcome::Indeterminate
        } else {
            WriteOutcome::Completed
        }
    }
    fn capture(
        &self,
        _: &u32,
        _: &u32,
        current: impl Fn() -> bool,
        _: &AtomicBool,
    ) -> Option<Capture> {
        assert!(current());
        self.at_capture.set(self.deadline.get());
        self.captures.set(self.captures.get() + 1);
        if self.capture_change.get() {
            self.generation.set(8);
        }
        if self.layout_change.get() {
            self.layout.set(3);
        }
        Some(self.frame.get().unwrap_or(visual::example)())
    }
    fn disclose(&self, _: &u32) -> bool {
        !self.withdraw_before_handoff.get()
    }

    fn state(&self, parent: &u32) -> Option<u32> {
        self.probes.set(self.probes.get() + 1);
        (*parent == 7 && !self.revoked.get()).then(|| self.generation.get())
    }
    fn controls(&self, parent: &u32, live: impl Fn() -> bool) -> Option<Vec<Control<u32>>> {
        assert_eq!(*parent, 7);
        let name = self
            .renamed
            .borrow()
            .clone()
            .unwrap_or_else(|| "待办".into());
        live().then_some(vec![
            Control {
                role: Role::Button("Other".into()),
                handle: 4,
            },
            Control {
                role: Role::Button(name),
                handle: self.child.get(),
            },
            Control {
                role: Role::Edit,
                handle: 9,
            },
        ])
    }
    fn same(&self, left: &u32, right: &u32) -> bool {
        left == right
    }
    fn perform(
        &self,
        parent: &u32,
        control: &Control<u32>,
        intent: Intent<'_>,
        live: impl Fn() -> bool,
        _permitted: impl Fn() -> bool,
        _checked: &[Control<Self::Child>],
    ) -> WriteOutcome {
        assert_eq!(*parent, 7);
        if self.revoke_at_call.get() {
            self.revoked.set(true);
        }
        if !live() {
            return WriteOutcome::Refused;
        }
        let text = match intent {
            Intent::Invoke => {
                self.renamed.replace(Some("已选择".into()));
                String::new()
            }
            Intent::Replace(value) => value.to_owned(),
        };
        self.changes.borrow_mut().push((control.handle, text));
        if self.uncertain.get() {
            WriteOutcome::Indeterminate
        } else {
            WriteOutcome::Completed
        }
    }
}

type Test = Session<Mock>;

#[test]
fn published_samples_match_the_profile_without_exposing_native_handles() {
    let app = replay(include_str!("../../../../actions/semantic.json"), None);
    assert_eq!(app.inventory.bound().captures.get(), 0);
    assert_eq!(
        *app.inventory.bound().changes.borrow(),
        [(0, "".into()), (9, "目标✓".into())]
    );
    let app = replay(
        include_str!("../../../../actions/visual.json"),
        Some((Inputs::ALL, visual::example)),
    );
    assert_eq!(app.inventory.bound().captures.get(), 4);
    assert_eq!(
        *app.inventory.bound().inputs.borrow(),
        ["scroll 1 0 0 -1", "click 1 0", "\"right\"", "insert 中文✓"]
    );
}

#[test]
fn unix_button_sample_uses_one_masked_frame_and_one_target() {
    // Synthetic GTK fixture geometry. No native process, desktop or file.
    fn frame() -> Capture {
        let controls = [
            Control {
                role: Role::Button("Open".into()),
                handle: [0, 0, 400, 112],
            },
            Control {
                role: Role::Button("Other".into()),
                handle: [0, 112, 400, 112],
            },
        ];
        let buttons = pixels::Buttons::new((400, 224), 1, &controls, |b| Some(*b)).unwrap();
        assert_eq!(buttons.target(200, 56), Some(0));
        let mut rgba = vec![255; 400 * 224 * 4];
        for (y, marker) in [(56, [0, 0, 255]), (168, [0, 255, 0])] {
            let offset = (y * 400 + 102) * 4;
            rgba[offset..offset + 3].copy_from_slice(&marker);
        }
        buttons.capture(&rgba).unwrap()
    }
    let inputs = Inputs {
        click: true,
        ..Inputs::default()
    };
    let app = replay(
        include_str!("../../../../actions/buttons.json"),
        Some((inputs, frame)),
    );
    let provider = app.inventory.bound();
    assert_eq!(provider.captures.get(), 1);
    assert_eq!(*provider.inputs.borrow(), ["click 200 56"]);
    assert!(provider.changes.borrow().is_empty());
}

type SampleImages = (Inputs, fn() -> Capture);

fn replay(sample: &str, images: Option<SampleImages>) -> Test {
    let cases: Vec<Value> = serde_json::from_str(sample).unwrap();
    let mut app = Test::bind(10).unwrap();
    let visual = images.is_some();
    app.images = visual;
    if let Some((inputs, frame)) = images {
        app.inventory.bound().subset.set(Some(inputs));
        app.inventory.bound().frame.set(Some(frame));
    }
    let mut ids = std::collections::HashMap::<String, String>::new();
    fn translate(value: &mut Value, ids: &std::collections::HashMap<String, String>) {
        match value {
            Value::String(s) if ids.contains_key(s) => *s = ids[s].clone(),
            Value::Object(fields) => fields.values_mut().for_each(|v| translate(v, ids)),
            Value::Array(elements) => elements.iter_mut().for_each(|v| translate(v, ids)),
            _ => {}
        }
    }
    for mut case in cases {
        let mut request = case["request"].take();
        translate(&mut request, &ids);
        let bytes = serde_json::to_vec(&request).unwrap();
        let (metadata, image) = app
            .exchange(
                &bytes,
                Instant::now() + LIFETIME,
                &AtomicBool::new(false),
                visual,
            )
            .unwrap();
        let actual: Value = serde_json::from_str(&metadata).unwrap();
        if actual.get("observed").is_some() {
            let (_, expected_frame) = images.unwrap();
            assert!(image.unwrap().into_live_png().unwrap().0 == expected_frame().png);
        } else {
            assert!(image.is_none());
        }
        let mut expected = case["result"].take();
        // Only a declared result can introduce a new ID. Observation
        // counts and the position of close_session vary across profiles.
        let fields = expected.as_object().unwrap();
        assert_eq!(fields.len(), 1);
        let paths: &[&str] = match fields.keys().next().unwrap().as_str() {
            "session_opened" => &["/session_opened"],
            "windows" => &["/windows/0/window"],
            "observed" => &["/observed/observation/observation"],
            "semantic_observed" => &[
                "/semantic_observed/observation/observation",
                "/semantic_observed/elements/0/element",
                "/semantic_observed/elements/1/element",
                "/semantic_observed/elements/2/element",
            ],
            "completed" | "capabilities" => &[],
            _ => panic!("unexpected sample result"),
        };
        for path in paths {
            let original = expected.pointer(path).unwrap().as_str().unwrap();
            let live = actual.pointer(path).unwrap().as_str().unwrap();
            assert!(!ids.values().any(|id| id == live));
            assert!(ids.insert(original.to_owned(), live.to_owned()).is_none());
        }
        translate(&mut expected, &ids);
        assert_eq!(actual, expected);
    }
    assert!(app.ended);
    app
}

fn request(operation: Value) -> Vec<u8> {
    serde_json::to_vec(&json!({"version":"talos.computer.executor/v1", "operation": operation}))
        .unwrap()
}

fn send(app: &mut Test, op: Value) -> Value {
    let result = app
        .execute(
            &request(op),
            Instant::now() + LIFETIME,
            &AtomicBool::new(false),
        )
        .unwrap();
    serde_json::from_str(&result).unwrap()
}

fn listed() -> (Test, Window) {
    let mut app = Test::bind(77).unwrap();
    send(&mut app, json!({"capabilities":{}}));
    let id = send(&mut app, json!({"open_session":{}}));
    let windows = send(
        &mut app,
        json!({"list_windows":{"session":id["session_opened"]}}),
    );
    assert_eq!(windows["windows"].as_array().unwrap().len(), 1);
    let window = serde_json::from_value(windows["windows"][0].clone()).unwrap();
    (app, window)
}

fn mock(app: &Test, window: Window) -> &Mock {
    app.inventory.resolve(window).unwrap().0
}

fn observe(app: &mut Test, window: Window) -> Value {
    send(app, json!({"observe_semantic":window}))["semantic_observed"].take()
}

fn element(view: &Value, i: usize) -> Value {
    json!({"observation":view["observation"],"element":view["elements"][i]["element"]})
}

fn invoke(view: &Value) -> Value {
    json!({"invoke_element":element(view,1)})
}

#[test]
fn passive_open_close_and_unknown_profile_do_not_probe() {
    assert!(Test::bind(0).is_err());
    assert!(Test::bind(u32::MAX).is_err());
    let mut early = Test::bind(10).unwrap();
    assert_eq!(send(&mut early, json!({"open_session":{}})), "stale_target");
    assert!(early.ended);
    let mut repeated = Test::bind(10).unwrap();
    send(&mut repeated, json!({"capabilities":{}}));
    assert_eq!(
        send(&mut repeated, json!({"capabilities":{}})),
        "stale_target"
    );
    assert!(repeated.ended);
    let mut app = Test::bind(10).unwrap();
    assert_eq!(
        send(&mut app, json!({"capabilities":{}})),
        json!({"capabilities":[
        "capabilities","open_session","list_windows","observe_semantic","invoke_element",
        "set_value","close_session"]})
    );
    let open = send(&mut app, json!({"open_session":{}}));
    assert_eq!(
        send(
            &mut app,
            json!({"close_session":{"session":open["session_opened"]}})
        ),
        json!({"completed":{}})
    );
    assert!(app.ended);
    assert_eq!(app.inventory.bound().probes.get(), 0);
}

#[test]
fn selection_is_named_one_shot_and_never_reads_edits() {
    let (mut app, window) = listed();
    let view = observe(&mut app, window);
    let buttons = &view["elements"];
    assert_eq!(buttons.as_array().unwrap().len(), 3);
    assert_eq!(
        buttons[1],
        json!({"element":buttons[1]["element"], "role":"button",
                                  "name":"待办","state":"enabled","actions":["invoke_element"]})
    );
    assert_eq!(
        buttons[2],
        json!({"element":buttons[2]["element"],"role":"edit","name":"","state":"enabled","actions":["set_value"]})
    );
    assert_eq!(send(&mut app, invoke(&view)), json!({"completed":{}}));
    let next = observe(&mut app, window);
    assert_eq!(next["elements"][1]["name"], "已选择");
    assert_ne!(next["observation"], view["observation"]);
    assert_eq!(
        send(
            &mut app,
            json!({"set_value":{"target":element(&next,2),"value":"中文"}})
        ),
        json!({"completed":{}})
    );
    assert_eq!(send(&mut app, invoke(&next)), "stale_target");
    assert_eq!(
        *mock(&app, window).changes.borrow(),
        [(0, "".into()), (9, "中文".into())]
    );
    assert!(app.ended);
}

#[test]
fn empty_or_nul_replacements_are_never_dispatched() {
    for value in ["", "\0", "ab\0cd"] {
        let (mut app, window) = listed();
        let view = observe(&mut app, window);
        let command = json!({"set_value":{"target":element(&view,2),"value":value}});
        assert_eq!(send(&mut app, command), "stale_target");
        assert!(app.ended && app.observation.is_none());
        assert!(mock(&app, window).changes.borrow().is_empty());
    }
}

#[test]
fn labels_are_bounded_unambiguous_and_untrusted() {
    for name in [
        "Other",
        "other",
        "\u{115f}",
        "\u{1160}",
        "\u{3164}",
        "\u{ffa0}",
        "\u{345}",
        "Other\u{115f}",
        "Other\u{1160}",
        "Other\u{3164}",
        "Other\u{ffa0}",
        "待\u{345}办",
        "待办\u{3164}",
        "...",
        " \t",
        "a\nb",
        "a\u{202e}b",
        "no ",
        "",
        "<script>",
        &"x".repeat(129),
    ] {
        let (mut app, window) = listed();
        mock(&app, window).renamed.replace(Some(name.into()));
        assert_eq!(
            send(&mut app, json!({"observe_semantic":window})),
            "stale_target"
        );
        assert!(app.ended && app.observation.is_none());
        assert!(app.inventory.bound().changes.borrow().is_empty());
    }
}

#[test]
fn stale_wrong_authority_role_and_changed_controls_do_not_dispatch() {
    for case in 0..13 {
        let (mut app, window) = listed();
        let view = observe(&mut app, window);
        let mut command = invoke(&view);
        let fake = mock(&app, window);
        let wrong = json!(Uuid::from_u128(1));
        match case {
            0 => fake.generation.set(2),
            1 => fake.revoked.set(true),
            2 => fake.child.set(99),
            3 => fake.revoke_at_call.set(true),
            4 => {
                fake.renamed.replace(Some("Another".into()));
            }
            5 => command = json!({"invoke_element":element(&view,2)}),
            6 => command = json!({"set_value":{"target":element(&view,1),"value":"bad"}}),
            7 => command["invoke_element"]["observation"]["window"]["session"] = wrong,
            8 => command["invoke_element"]["observation"]["window"]["window"] = wrong,
            9 => command["invoke_element"]["observation"]["observation"] = wrong,
            10 => command["invoke_element"]["element"] = wrong,
            11 => app.observation.as_mut().unwrap().expires = Instant::now(),
            12 => {
                observe(&mut app, window);
            }
            _ => unreachable!(),
        }
        assert_eq!(send(&mut app, command), "stale_target", "case {case}");
        assert!(mock(&app, window).changes.borrow().is_empty());
        assert!(app.ended && app.observation.is_none());
    }
}

#[test]
fn new_inventory_revokes_observations_and_windows() {
    let (mut app, window) = listed();
    let view = observe(&mut app, window);
    let after = send(&mut app, json!({"list_windows":{"session":window.session}}));
    assert_ne!(after["windows"][0], json!(window));
    assert!(app.inventory.resolve(window).is_none());
    assert_eq!(send(&mut app, invoke(&view)), "stale_target");
}

#[test]
fn late_or_missing_receipts_are_terminal() {
    for case in 0..3 {
        let (mut app, window) = listed();
        let view = observe(&mut app, window);
        mock(&app, window).uncertain.set(true);
        let bytes = request(invoke(&view));
        let deadline = Instant::now() + if case == 0 { Duration::ZERO } else { LIFETIME };
        let reply = app
            .execute(&bytes, deadline, &AtomicBool::new(case == 1))
            .unwrap();
        assert_eq!(
            reply,
            if case == 2 {
                r#""indeterminate""#
            } else {
                r#""cancelled_before_effect""#
            }
        );
        assert!(
            app.execute(&bytes, Instant::now() + LIFETIME, &AtomicBool::new(false))
                .is_err()
        );
        assert_eq!(
            mock(&app, window).changes.borrow().len(),
            usize::from(case == 2)
        );
    }
}

#[test]
fn strict_original_bytes_and_legacy_separation() {
    let (mut app, window) = listed();
    let view = observe(&mut app, window);
    let bytes = request(invoke(&view));
    assert!(super::super::super::run(&bytes, &mut super::super::super::FixtureDesktop).is_err());
    let valid = String::from_utf8(bytes).unwrap();
    for invalid in [
        valid.replace(
            "\"element\":",
            r#""\u0065lement":"00000000-0000-0000-0000-000000000001","element":"#,
        ),
        valid.replace("\"element\":", r#""extra":false,"element":"#),
        valid.replace("executor/v1", "executor/v2"),
        valid.replace("\"session\":", "\"bad\":"),
        valid.replace(
            &window.window.to_string(),
            &window.window.simple().to_string(),
        ),
        String::from_utf8(request(json!({"open_session":[]}))).unwrap(),
        String::from_utf8(request(
            json!({"observe_semantic":[window.session,window.window]}),
        ))
        .unwrap(),
        String::from_utf8(request(json!({"observe":[window.session,window.window]}))).unwrap(),
        String::from_utf8(request(
            json!({"type_text":{"observation":view["observation"],"text":"hi","extra":0}}),
        ))
        .unwrap(),
        format!("{}{}", valid, " ".repeat(16384)),
    ] {
        assert!(parse(invalid.as_bytes()).is_err());
    }
}

fn graphical() -> (Test, Window) {
    graphical_subset(
        Inputs::ALL,
        &["observe", "click", "scroll", "type_text", "press_key"],
    )
}

fn graphical_subset(inputs: Inputs, suffix: &[&str]) -> (Test, Window) {
    let mut app = Test::bind(44).unwrap();
    app.images = true;
    app.inventory.bound().subset.set(Some(inputs));
    let caps = app
        .exchange(
            &request(json!({"capabilities":{}})),
            Instant::now() + LIFETIME,
            &AtomicBool::new(false),
            true,
        )
        .unwrap();
    let response: Value = serde_json::from_str(&caps.0).unwrap();
    assert_eq!(&response["capabilities"].as_array().unwrap()[7..], suffix);
    assert!(caps.1.is_none());
    // A provider change cannot widen the negotiated set.
    app.inventory.bound().subset.set(None);
    let open = send(&mut app, json!({"open_session":{}}));
    let list = send(
        &mut app,
        json!({"list_windows":{"session":open["session_opened"]}}),
    );
    (
        app,
        serde_json::from_value(list["windows"][0].clone()).unwrap(),
    )
}

fn picture(app: &mut Test, window: Window) -> (Value, Option<Image>) {
    let (result, png) = app
        .exchange(
            &request(json!({"observe":window})),
            Instant::now() + LIFETIME,
            &AtomicBool::new(false),
            true,
        )
        .unwrap();
    (serde_json::from_str(&result).unwrap(), png)
}

#[test]
fn last_handoff_check_can_withhold_an_already_captured_image() {
    let (mut app, window) = graphical();
    mock(&app, window).withdraw_before_handoff.set(true);
    let (result, image) = picture(&mut app, window);
    assert_eq!(result, "stale_target");
    assert!(image.is_none() && app.visual.is_none());
    assert_eq!(mock(&app, window).captures.get(), 1);
}

#[test]
fn native_capture_deadline_cannot_outlive_the_point_or_the_request() {
    for seconds in [3, 55] {
        let (mut app, window) = graphical();
        let end = Instant::now() + Duration::from_secs(seconds);
        let (_, image) = app
            .exchange(
                &request(json!({"observe":window})),
                end,
                &AtomicBool::new(false),
                true,
            )
            .unwrap();
        let (_, expires) = image.unwrap().into_live_png().unwrap();
        assert_eq!(mock(&app, window).at_capture.get(), Some(end.min(expires)));
        assert_eq!(expires < end, seconds == 55);
    }
}

#[test]
fn image_transfer_requires_the_approved_channel_and_a_current_window() {
    let (mut app, window) = listed();
    assert_eq!(picture(&mut app, window).0, "unsupported");
    assert_eq!(mock(&app, window).captures.get(), 0);
    let (mut app, window) = graphical();
    let semantic = observe(&mut app, window);
    assert_eq!(mock(&app, window).captures.get(), 0);
    let (receipt, image) = picture(&mut app, window);
    let (png, expiry) = image.unwrap().into_live_png().unwrap();
    assert!(Instant::now() < expiry);
    assert_eq!(png, visual::example().png);
    let binding = app.visual.as_ref().unwrap();
    assert_eq!(
        receipt,
        json!({"observed":{"observation":binding.reference,"width":2,"height":1,
        "scale_milli":1500,"elements":[],"png_bytes":png.len()}})
    );
    assert_eq!(binding.extent.scale_milli, 1500);
    assert_eq!(binding.expires, expiry);
    assert_eq!(binding.state, 0);
    assert_eq!(send(&mut app, invoke(&semantic)), "stale_target");
    assert!(mock(&app, window).changes.borrow().is_empty());
    let (mut app, window) = graphical();
    mock(&app, window).capture_change.set(true);
    let (result, image) = picture(&mut app, window);
    assert_eq!(result, "stale_target");
    assert!(image.is_none() && app.visual.is_none());
    let (mut app, window) = graphical();
    mock(&app, window).layout_change.set(true);
    let (result, image) = picture(&mut app, window);
    assert_eq!(result, "stale_target");
    assert!(image.is_none() && app.visual.is_none());
}

fn shot(app: &mut Test, window: Window) -> Value {
    let (mut metadata, picture) = picture(app, window);
    assert!(picture.unwrap().into_live_png().is_some());
    metadata["observed"]["observation"].take()
}

#[test]
fn image_cannot_outlive_owner_or_its_own_exchange() {
    for case in 0..9 {
        let (mut app, w) = graphical();
        let (view, image) = picture(&mut app, w);
        let mut image = image.unwrap();
        let id = &view["observed"]["observation"];
        match case {
            0 => {
                observe(&mut app, w);
            }
            1 => {
                shot(&mut app, w);
            }
            2 => {
                send(
                    &mut app,
                    json!({"press_key":{"observation":id,"key":"enter"}}),
                );
            }
            3 => {
                send(&mut app, json!({"close_session":{"session":w.session}}));
            }
            4 => {
                assert!(
                    app.execute(b"?", Instant::now() + LIFETIME, &AtomicBool::new(false))
                        .is_err()
                );
            }
            5 => {
                app.execute(
                    &request(json!({"observe":w})),
                    Instant::now() + LIFETIME,
                    &AtomicBool::new(true),
                )
                .unwrap();
            }
            6 => {
                send(&mut app, json!({"list_windows":{"session":w.session}}));
            }
            7 => {
                image.handoff = Instant::now();
            }
            _ => drop(app),
        }
        assert!(image.into_live_png().is_none(), "case {case}");
    }
}

#[test]
fn missing_visual_support_preserves_semantics() {
    let mut app = Test::bind(77).unwrap();
    app.images = true;
    app.inventory.bound().no_images.set(true);
    let result = app
        .exchange(
            &request(json!({"capabilities":{}})),
            Instant::now() + LIFETIME,
            &AtomicBool::new(false),
            true,
        )
        .unwrap();
    assert!(
        !app.images && !result.0.contains("\"observe\"") && result.0.contains("\"invoke_element\"")
    );
    assert_eq!(app.inventory.bound().probes.get(), 0);
    assert_eq!(app.inventory.bound().captures.get(), 0);
}

#[test]
fn negotiated_subset_gates_each_gesture_before_any_provider_call() {
    for (inputs, suffix) in [
        (Inputs::default(), &["observe"][..]),
        (
            Inputs {
                click: true,
                ..Inputs::default()
            },
            &["observe", "click"],
        ),
        (
            Inputs {
                scroll: true,
                press_key: true,
                ..Inputs::default()
            },
            &["observe", "scroll", "press_key"],
        ),
    ] {
        for op in ["click", "scroll", "type_text", "press_key"] {
            let (mut app, window) = graphical_subset(inputs, suffix);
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
            if suffix.contains(&op) {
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
fn visual_input_consumes_fresh_pixels_and_cannot_replay() {
    let (mut app, window) = graphical();
    let mut ids = HashSet::new();
    for n in 0..5 {
        let id = shot(&mut app, window);
        assert!(ids.insert(id["observation"].as_str().unwrap().to_owned()));
        let target = json!({"pixel":{"observation":id,"x":1,"y":0}});
        let op = match n {
            0 => json!({"scroll":{"target":target,"horizontal":0,"vertical":-1}}),
            1 => json!({"scroll":{"target":target,"horizontal":3,"vertical":0}}),
            2 => json!({"click":{"target":target}}),
            3 => json!({"type_text":{"observation":id,"text":"待办 ✓"}}),
            _ => json!({"press_key":{"observation":id,"key":"right"}}),
        };
        assert_eq!(send(&mut app, op.clone()), json!({"completed":{}}));
        assert!(app.visual.is_none());
        if n == 4 {
            assert_eq!(send(&mut app, op), "stale_target");
        }
    }
    assert_eq!(
        *mock(&app, window).inputs.borrow(),
        [
            "scroll 1 0 0 -1",
            "scroll 1 0 3 0",
            "click 1 0",
            "insert 待办 ✓",
            "\"right\""
        ]
    );
    assert!(mock(&app, window).changes.borrow().is_empty());
}

#[test]
fn visual_input_refuses_invalid_or_lost_binding_before_any_effect() {
    for n in 0..18 {
        let (mut app, w) = graphical();
        let mut id = shot(&mut app, w);
        let fake = mock(&app, w);
        match n {
            0 => fake.generation.set(1),
            1 => fake.layout.set(2),
            2 => fake.revoked.set(true),
            3 => fake.revoke_at_call.set(true),
            4 => app.visual.as_mut().unwrap().expires = Instant::now(),
            5 => {
                shot(&mut app, w);
            }
            6 => {
                observe(&mut app, w);
            }
            7 => id["window"]["window"] = json!(Uuid::from_u128(2)),
            8 => id["window"]["session"] = json!(Uuid::from_u128(3)),
            9 => id["observation"] = json!(Uuid::from_u128(4)),
            10 => {
                send(&mut app, json!({"list_windows":{"session":w.session}}));
            }
            _ => {}
        }
        let target = json!({"pixel":{"observation":id,"x":0,"y":0}});
        let op = match n {
            11 => json!({"click":{"target":{"pixel":{"observation":id,"x":2,"y":0}}}}),
            12 => {
                json!({"scroll":{"target":{"pixel":{"observation":id,"x":0,"y":1}},"horizontal":0,"vertical":1}})
            }
            13 => json!({"scroll":{"target":target,"horizontal":1,"vertical":1}}),
            14 => json!({"scroll":{"target":target,"horizontal":0,"vertical":0}}),
            15 => json!({"scroll":{"target":target,"horizontal":i16::MIN,"vertical":0}}),
            16 => json!({"scroll":{"target":target,"horizontal":0,"vertical":4}}),
            17 => json!({"type_text":{"observation":id,"text":"\u{0}"}}),
            _ => json!({"click":{"target":target}}),
        };
        assert_eq!(send(&mut app, op), "stale_target", "case {n}");
        assert!(app.ended && app.inventory.bound().inputs.borrow().is_empty());
    }
}

#[test]
fn gesture_shape_rejects_chords_and_ambiguous_targets() {
    let (mut app, w) = graphical();
    let id = shot(&mut app, w);
    for key in [
        "enter",
        "escape",
        "tab",
        "backspace",
        "up",
        "down",
        "left",
        "right",
    ] {
        assert!(parse(&request(json!({"press_key":{"observation":id,"key":key}}))).is_ok());
    }
    for invalid in [
        json!({"press_key":{"observation":id,"key":"ctrl+c"}}),
        json!({"press_key":{"observation":id,"key":{"tab":null}}}),
        json!({"click":{"target":{"element":{"observation":id,"element":w.window}}}}),
        json!({"click":{"target":{"pixel":{"observation":id,"x":-1,"y":0}}}}),
        json!({"click":{"target":{"pixel":{"observation":id,"x":1.0,"y":0}}}}),
        json!({"click":{"target":{"pixel":{"observation":id,"x":1,"y":0,"pid":9}}}}),
        json!({"type_text":{"observation":id,"text":["x"]}}),
        json!({"drag":{"observation":id}}),
        json!({"focus_window":w}),
    ] {
        assert!(parse(&request(invalid)).is_err());
    }
    let target = json!({"pixel":{"observation":id,"x":0,"y":0}});
    let raw = String::from_utf8(request(json!({"click":{"target":target}}))).unwrap();
    assert!(parse(raw.replace("\"x\":", "\"x\":1,\"x\":").as_bytes()).is_err());
    for s in ["", "\u{0}", "\t", "\n", "hi\u{202e}", &"x".repeat(4097)] {
        assert!(!Gesture::Insert(s).valid(visual::example().extent));
    }
    assert!(Gesture::Insert(&"x".repeat(4096)).valid(visual::example().extent));
}

#[test]
fn visual_uncertainty_and_cancellation_are_terminal() {
    for cancel in [false, true] {
        let (mut app, w) = graphical();
        let id = shot(&mut app, w);
        mock(&app, w).uncertain.set(true);
        let op = request(json!({"type_text":{"observation":id,"text":"中文"}}));
        let result = app
            .execute(&op, Instant::now() + LIFETIME, &AtomicBool::new(cancel))
            .unwrap();
        assert_eq!(
            result,
            if cancel {
                r#""cancelled_before_effect""#
            } else {
                r#""indeterminate""#
            }
        );
        assert!(
            app.execute(&op, Instant::now() + LIFETIME, &AtomicBool::new(false))
                .is_err()
        );
        assert_eq!(mock(&app, w).inputs.borrow().len(), usize::from(!cancel));
    }
}
