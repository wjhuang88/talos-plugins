//! The explicit action profile shares the inventory and envelope with ComputerSession.
//! Its success vocabulary is private to this profile. No legacy observation has a label.
use super::{
    ElementRef, ExecutionControl, Failure, ObservationRef, Window, fresh,
    native::{Desktop, Inventory},
};
use crate::WriteOutcome;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::HashSet,
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};
use uuid::Uuid;

pub(crate) mod input;
#[cfg(any(
    test,
    all(target_os = "macos", feature = "macos-visual"),
    all(target_os = "linux", feature = "linux-visual")
))]
pub(crate) mod pixels;
pub(crate) mod visual;
use input::{Gesture, Key, Target};
use visual::{Capture, Image, Inputs};

const LIFETIME: Duration = Duration::from_secs(30);
pub(crate) const MAX_CONTROLS: usize = 32;
pub(crate) const MAX_LABEL: usize = 128;
const INVALID: &str = "invalid action request";
const STALE: Failure = Failure::StaleTarget;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Request {
    version: String,
    operation: Operation,
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
enum Operation {
    Capabilities {},
    OpenSession {},
    CloseSession {
        session: Uuid,
    },
    ListWindows {
        session: Uuid,
    },
    ObserveSemantic(Window),
    Observe(Window),
    Click {
        target: Target,
    },
    Scroll {
        target: Target,
        horizontal: i16,
        vertical: i16,
    },
    TypeText {
        observation: ObservationRef,
        text: String,
    },
    PressKey {
        observation: ObservationRef,
        key: Key,
    },
    InvokeElement(ElementRef),
    SetValue {
        target: ElementRef,
        value: String,
    },
}

fn parse(bytes: &[u8]) -> Result<Operation, &'static str> {
    if bytes.len() > super::super::LIMIT {
        return Err(INVALID);
    }
    // Decode from original bytes first for duplicate fields. Compare the typed shape
    // afterwards to reject positional structs, object-shaped keys and UUID aliases.
    let request: Request = serde_json::from_slice(bytes).map_err(|_| INVALID)?;
    if request.version != "talos.computer.executor/v1"
        || serde_json::to_value(&request).map_err(|_| INVALID)?
            != serde_json::from_slice::<Value>(bytes).map_err(|_| INVALID)?
    {
        return Err(INVALID);
    }
    Ok(request.operation)
}

#[derive(PartialEq, Eq)]
pub(crate) enum Role {
    Button(String),
    // Never query Name or Value on an edit control.
    Edit,
}

impl Role {
    fn label(&self) -> Option<&str> {
        match self {
            Self::Button(name) => Some(name),
            Self::Edit => None,
        }
    }

    fn unique_label(&self, labels: &mut HashSet<String>) -> bool {
        let name = self.label().unwrap_or_default();
        (matches!(self, Self::Edit)
            || (!name.is_empty()
                && name.len() <= MAX_LABEL
                && name.trim() == name
                && name.chars().any(label_character)
                && name
                    .chars()
                    .all(|c| label_character(c) || " ._-+()".contains(c))))
            && labels.insert(name.to_ascii_lowercase())
    }

    fn describe(&self, element: Uuid) -> Value {
        match self {
            Self::Button(name) => json!({"element":element,"role":"button","name":name,
                                         "state":"enabled","actions":["invoke_element"]}),
            Self::Edit => {
                json!({"element":element,"role":"edit","name":"","state":"enabled","actions":["set_value"]})
            }
        }
    }
}

#[derive(PartialEq, Eq)]
pub(crate) struct Control<H> {
    pub(crate) role: Role,
    pub(crate) handle: H,
}

pub(crate) enum Intent<'a> {
    Invoke,
    Replace(&'a str),
}

/// Retain native identities. A second enumeration must resolve the same controls in
/// order, including the label and the action for the selected child.
pub(crate) trait Provider: Desktop {
    type State: Eq;
    type Child;
    type Layout;

    fn state(&self, parent: &Self::Handle) -> Option<Self::State>;
    // Async adapters bound each exchange, including the last native dispatch.
    fn begin(&self, _deadline: Instant) {}
    // Passive negotiation. Some means the attachment path supports observe.
    // Gestures must be selected individually, even on image-capable systems.
    fn visual_inputs(&self) -> Option<Inputs> {
        None
    }
    fn layout(&self, _: &Self::State, _: impl Fn() -> bool) -> Option<Self::Layout> {
        None
    }
    fn current_layout(&self, _: &Self::State, _: &Self::Layout, _: impl Fn() -> bool) -> bool {
        false
    }
    fn capture(
        &self,
        _: &Self::State,
        _: &Self::Layout,
        _: impl Fn() -> bool,
        _: &AtomicBool,
    ) -> Option<Capture> {
        None
    }
    // After all blocking post-capture queries, before releasing the buffer.
    fn disclose(&self, _layout: &Self::Layout) -> bool {
        true
    }
    fn deliver(
        &self,
        _: &Self::State,
        _: &Self::Layout,
        _: Gesture<'_>,
        _: impl Fn() -> bool,
        _: impl Fn() -> bool,
    ) -> WriteOutcome {
        WriteOutcome::Refused
    }
    fn controls(
        &self,
        parent: &Self::Handle,
        live: impl Fn() -> bool,
    ) -> Option<Vec<Control<Self::Child>>>;
    fn same(&self, left: &Self::Child, right: &Self::Child) -> bool;
    fn perform(
        &self,
        parent: &Self::Handle,
        child: &Control<Self::Child>,
        intent: Intent<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
        checked: &[Control<Self::Child>],
    ) -> WriteOutcome;
}

struct Snapshot<D: Provider> {
    reference: ObservationRef,
    expires: Instant,
    state: D::State,
    controls: Vec<(Uuid, Control<D::Child>)>,
}

struct Session<D: Provider> {
    // Drop controls before the inventory releases COM.
    observation: Option<Snapshot<D>>,
    visual: Option<visual::Binding<D>>,
    images: bool,
    inputs: Inputs,
    inventory: Inventory<D>,
    #[cfg(target_os = "macos")]
    on_logout: Option<fn() -> !>,
    listed: Option<Window>,
    negotiated: bool,
    id: Option<Uuid>,
    ended: bool,
}

fn check(condition: bool) -> Result<(), Failure> {
    condition.then_some(()).ok_or(STALE)
}

impl<D: Provider> Session<D> {
    fn bind(pid: u32) -> Result<Self, &'static str> {
        if !(1..=i32::MAX as u32).contains(&pid) {
            return Err("invalid application");
        }
        Ok(Self {
            observation: None,
            visual: None,
            images: false,
            inputs: Inputs::default(),
            inventory: Inventory::new(pid).ok_or("application unavailable")?,
            #[cfg(target_os = "macos")]
            on_logout: None,
            listed: None,
            negotiated: false,
            id: None,
            ended: false,
        })
    }

    fn execute(
        &mut self,
        request: &[u8],
        deadline: Instant,
        cancelled: &AtomicBool,
    ) -> Result<String, &'static str> {
        self.exchange(request, deadline, cancelled, false)
            .map(|(metadata, _)| metadata)
    }

    fn exchange(
        &mut self,
        request: &[u8],
        deadline: Instant,
        cancelled: &AtomicBool,
        receive_images: bool,
    ) -> Result<(String, Option<Image>), &'static str> {
        // A caller that kept only the metadata cannot act on unseen pixels.
        // Release both the unclaimed attachment and its authority even if this
        // request is invalid or cancelled before dispatch.
        self.visual.take_if(|view| !view.received());
        if self.ended {
            return Err("session ended");
        }
        // Only a complete, timely success can reopen the gate.
        self.ended = true;
        let operation = parse(request)?;
        let closing = matches!(operation, Operation::CloseSession { .. });
        let control = ExecutionControl {
            cancelled,
            deadline: deadline.min(Instant::now() + Duration::from_secs(60)),
        };
        if control.stopped() {
            return Ok((r#""cancelled_before_effect""#.into(), None));
        }
        let mut image = None;
        let value = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            self.dispatch(operation, &control, receive_images, &mut image)
        }))
        .unwrap_or(Err(Failure::Indeterminate));
        match value {
            Ok(receipt) => {
                let result = receipt.to_string();
                if result.len() > super::super::LIMIT || control.stopped() {
                    return Ok((r#""indeterminate""#.into(), None));
                }
                self.ended = closing;
                Ok((result, image))
            }
            Err(error) => Ok((serde_json::to_string(&error).map_err(|_| INVALID)?, None)),
        }
    }

    fn dispatch(
        &mut self,
        operation: Operation,
        control: &ExecutionControl<'_>,
        receive_images: bool,
        image: &mut Option<Image>,
    ) -> Result<Value, Failure> {
        self.inventory.bound().begin(control.deadline);
        if !self.negotiated {
            check(matches!(operation, Operation::Capabilities {}))?;
            self.negotiated = true;
        } else if self.id.is_none() {
            check(matches!(operation, Operation::OpenSession {}))?;
        } else {
            check(!matches!(operation, Operation::Capabilities {}))?;
        }
        match operation {
            Operation::Capabilities {} => {
                let mut caps = vec![
                    "capabilities",
                    "open_session",
                    "list_windows",
                    "observe_semantic",
                    "invoke_element",
                    "set_value",
                    "close_session",
                ];
                if self.images
                    && receive_images
                    && let Some(inputs) = self.inventory.bound().visual_inputs()
                {
                    self.inputs = inputs;
                    inputs.advertise(&mut caps);
                } else {
                    self.images = false;
                }
                Ok(json!({"capabilities":caps}))
            }
            Operation::OpenSession {} => {
                check(self.id.is_none())?;
                let id = fresh()?;
                self.id = Some(id);
                Ok(json!({"session_opened":id}))
            }
            Operation::CloseSession { session } => {
                check(self.id.take() == Some(session))?;
                self.observation = None;
                self.visual = None;
                Ok(json!({"completed":{}}))
            }
            Operation::ListWindows { session } => {
                self.observation = None;
                self.visual = None;
                check(self.id == Some(session))?;
                #[cfg(target_os = "macos")]
                if let Some(on_logout) = self.on_logout.take() {
                    check(!control.stopped() && crate::macos::console_session_live())?;
                    crate::macos::monitor_logout(on_logout).map_err(|_| STALE)?;
                }
                let windows = self.inventory.windows(session, control)?;
                // A host must not guess which of several unlabeled windows to select.
                // Only expose the one currently eligible foreground window.
                let mut active = Vec::new();
                for window in windows {
                    check(!control.stopped())?;
                    let (app, handle, _) = self.inventory.resolve(window).ok_or(STALE)?;
                    if app.state(handle).is_some() {
                        active.push(window);
                    }
                }
                check(active.len() <= 1)?;
                self.listed = active.first().copied();
                Ok(json!({"windows":active}))
            }
            Operation::ObserveSemantic(window) => {
                self.visual = None;
                self.observe(window, control)
            }
            Operation::Observe(window) if self.images && receive_images => {
                let (metadata, attachment) = self.capture(window, control)?;
                *image = Some(attachment);
                Ok(metadata)
            }
            Operation::Observe(_) => Err(Failure::Unsupported),
            Operation::Click { target } => {
                let Target::Pixel { observation, x, y } = target;
                self.input(observation, Gesture::Click(x, y), control)
            }
            Operation::Scroll {
                target,
                horizontal,
                vertical,
            } => {
                let Target::Pixel { observation, x, y } = target;
                self.input(
                    observation,
                    Gesture::Scroll(x, y, horizontal, vertical),
                    control,
                )
            }
            Operation::TypeText { observation, text } => {
                self.input(observation, Gesture::Insert(&text), control)
            }
            Operation::PressKey { observation, key } => {
                self.input(observation, Gesture::Press(key), control)
            }
            Operation::InvokeElement(target) => self.act(target, Intent::Invoke, control),
            Operation::SetValue { target, value } => {
                self.act(target, Intent::Replace(&value), control)
            }
        }
    }

    fn observe(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<Value, Failure> {
        self.observation = None;
        check(self.id == Some(window.session) && self.listed == Some(window))?;
        let (app, parent, end) = self.inventory.resolve(window).ok_or(STALE)?;
        let expires = end.min(Instant::now() + LIFETIME);
        app.begin(control.deadline.min(expires));
        let state = app.state(parent).ok_or(STALE)?;
        let live = || !control.stopped() && Instant::now() < expires;
        let eligible = app.controls(parent, live).ok_or(STALE)?;
        check(eligible.len() <= MAX_CONTROLS)?;
        let reference = ObservationRef {
            window,
            observation: fresh()?,
        };
        let mut labels = HashSet::new();
        let mut controls = Vec::new();
        let mut descriptions = Vec::new();
        for child in eligible {
            check(child.role.unique_label(&mut labels))?;
            let token = fresh()?;
            check(controls.iter().all(|(id, _)| *id != token))?;
            descriptions.push(child.role.describe(token));
            controls.push((token, child));
        }
        check(live() && app.state(parent).as_ref() == Some(&state) && live())?;
        self.observation = Some(Snapshot {
            reference,
            expires,
            state,
            controls,
        });
        Ok(json!({"semantic_observed":{"observation":reference,"elements":descriptions}}))
    }

    fn act(
        &mut self,
        target: ElementRef,
        intent: Intent<'_>,
        control: &ExecutionControl<'_>,
    ) -> Result<Value, Failure> {
        let snapshot = self.observation.take().ok_or(STALE)?;
        if let Intent::Replace(value) = &intent {
            check(!value.is_empty() && !value.contains('\0'))?;
        }
        check(target.observation == snapshot.reference)?;
        let window = snapshot.reference.window;
        let (_, selected) = snapshot
            .controls
            .iter()
            .find(|(id, _)| *id == target.element)
            .ok_or(STALE)?;
        check(matches!(
            (&selected.role, &intent),
            (Role::Button(_), Intent::Invoke) | (Role::Edit, Intent::Replace(_))
        ))?;
        let (app, parent, _) = self.inventory.resolve(window).ok_or(STALE)?;
        app.begin(control.deadline.min(snapshot.expires));
        let live = || !control.stopped() && Instant::now() < snapshot.expires;
        let current = || live() && app.state(parent).as_ref() == Some(&snapshot.state) && live();
        check(current())?;
        let controls = app.controls(parent, live).ok_or(STALE)?;
        check(controls.len() == snapshot.controls.len())?;
        for (now, (_, old)) in controls.iter().zip(&snapshot.controls) {
            check(live() && now.role == old.role && app.same(&now.handle, &old.handle))?;
        }
        check(current())?;
        match app.perform(parent, selected, intent, current, live, &controls) {
            WriteOutcome::Completed if live() => Ok(json!({"completed":{}})),
            WriteOutcome::Refused => Err(STALE),
            _ => Err(Failure::Indeterminate),
        }
    }
}

// Reject combining marks and default-ignorable characters, including alphabetic
// Hangul fillers. This initial profile deliberately covers a small repertoire.
fn label_character(c: char) -> bool {
    c.is_ascii_alphanumeric() || matches!(c, '\u{3400}'..='\u{4dbf}' | '\u{4e00}'..='\u{9fff}')
}

#[cfg(all(target_os = "linux", feature = "linux-actions"))]
use super::linux::actions::Application;
#[cfg(all(target_os = "macos", feature = "macos-actions"))]
use crate::macos::Application;
#[cfg(all(target_os = "windows", feature = "windows-actions"))]
use crate::windows::Application;

/// Explicit action profile for a trusted, single-threaded embedding host.
/// The caller owns PID selection, grants, cancellation and effect recovery.
/// Use the executable on private pipes when termination must be enforceable.
#[cfg(any(
    all(target_os = "macos", feature = "macos-actions"),
    all(target_os = "windows", feature = "windows-actions"),
    all(target_os = "linux", feature = "linux-actions")
))]
pub struct ActionSession(Session<Application>);

#[cfg(any(
    all(target_os = "macos", feature = "macos-actions"),
    all(target_os = "windows", feature = "windows-actions"),
    all(target_os = "linux", feature = "linux-actions")
))]
impl ActionSession {
    /// Bind a live operator-selected PID without accessing the desktop.
    pub fn new(pid: u32) -> Result<Self, &'static str> {
        Session::bind(pid).map(Self)
    }

    /// Standalone helper only. Begin console monitoring at first authorized inventory.
    #[cfg(target_os = "macos")]
    #[doc(hidden)]
    pub fn supervised(pid: u32, on_logout: fn() -> !) -> Result<Self, &'static str> {
        let mut session = Self::new(pid)?;
        session.0.on_logout = Some(on_logout);
        session.0.images = cfg!(feature = "macos-visual");
        Ok(session)
    }

    /// Execute one original request. End on any failure. Never retry an action.
    pub fn execute(
        &mut self,
        request: &[u8],
        deadline: Instant,
        cancelled: &AtomicBool,
    ) -> Result<String, &'static str> {
        self.0.execute(request, deadline, cancelled)
    }

    /// Opt into the attachment-aware interface. This never grants capture.
    /// Admit each observe request only after explicit local capture approval.
    pub fn with_images(pid: u32) -> Result<Self, &'static str> {
        let mut session = Self::new(pid)?;
        session.0.images = true;
        Ok(session)
    }

    /// Execute an approved request. Validate the result and consume any PNG
    /// before its deadline. Public disclosure requires separate approval.
    pub fn exchange(
        &mut self,
        request: &[u8],
        deadline: Instant,
        cancelled: &AtomicBool,
    ) -> Result<(String, Option<Image>), &'static str> {
        self.0.exchange(request, deadline, cancelled, true)
    }
}

#[cfg(test)]
mod tests;
