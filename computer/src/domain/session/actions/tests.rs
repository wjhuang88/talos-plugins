use super::*;
use crate::semantic_binding::SemanticBinding;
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
    fn observe(
        &self,
        _: &u32,
        _: Window,
        _: Instant,
        _: impl Fn() -> bool,
    ) -> Option<SemanticBinding<(u32, u32)>> {
        unreachable!()
    }
    fn replace(
        &self,
        _: &mut SemanticBinding<(u32, u32)>,
        _: ElementRef,
        _: &str,
        _: impl Fn() -> bool,
    ) -> WriteOutcome {
        unreachable!()
    }
}

impl Provider for Mock {
    type State = u32;
    type Child = u32;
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
    let cases: Vec<Value> =
        serde_json::from_str(include_str!("../../../../actions/semantic.json")).unwrap();
    let mut app = Test::bind(10).unwrap();
    let mut ids = std::collections::HashMap::<String, String>::new();
    fn translate(value: &mut Value, ids: &std::collections::HashMap<String, String>) {
        match value {
            Value::String(s) if ids.contains_key(s) => *s = ids[s].clone(),
            Value::Object(fields) => fields.values_mut().for_each(|v| translate(v, ids)),
            Value::Array(elements) => elements.iter_mut().for_each(|v| translate(v, ids)),
            _ => {}
        }
    }
    for (index, mut case) in cases.into_iter().enumerate() {
        let mut request = case["request"].take();
        translate(&mut request, &ids);
        let bytes = serde_json::to_vec(&request).unwrap();
        let actual: Value = serde_json::from_str(
            &app.execute(&bytes, Instant::now() + LIFETIME, &AtomicBool::new(false))
                .unwrap(),
        )
        .unwrap();
        let mut expected = case["result"].take();
        let paths: &[&str] = match index {
            1 => &["/session_opened"],
            2 => &["/windows/0/window"],
            3 | 5 => &[
                "/semantic_observed/observation/observation",
                "/semantic_observed/elements/0/element",
                "/semantic_observed/elements/1/element",
                "/semantic_observed/elements/2/element",
            ],
            _ => &[],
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
    assert_eq!(
        *app.inventory.bound().changes.borrow(),
        [(0, "".into()), (9, "目标✓".into())]
    );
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
        String::from_utf8(request(json!({"observe":window}))).unwrap(),
        String::from_utf8(request(
            json!({"type_text":{"observation":view["observation"],"text":"hi"}}),
        ))
        .unwrap(),
        format!("{}{}", valid, " ".repeat(16384)),
    ] {
        assert!(parse(invalid.as_bytes()).is_err());
    }
}
