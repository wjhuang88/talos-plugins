//! Session state shared by the authorized native helper entry points.
use super::{Backend, ExecutionControl, Failure, Window};
use crate::{ElementRef, ObservationRef, WriteOutcome, semantic_binding::SemanticBinding};
use uuid::Uuid;

#[cfg(target_os = "macos")]
type Handle = crate::macos::Element;
#[cfg(target_os = "windows")]
type Handle = uiautomation::UIElement;

pub(super) struct NativeSession {
    pub(super) window: Window,
    pub(super) handle: Handle,
    #[cfg(target_os = "macos")]
    pub(super) application: Handle,
    #[cfg(target_os = "windows")]
    pub(super) api: uiautomation::UIAutomation,
    #[cfg(target_os = "windows")]
    pub(super) pid: u32,
    #[cfg(target_os = "windows")]
    process: crate::windows::Process,
    pub(super) snapshot: Option<SemanticBinding<(Handle, Handle)>>,
    #[cfg(target_os = "windows")]
    _apartment: crate::windows::Apartment,
}

#[cfg(target_os = "macos")]
use crate::macos::console_session_live;

fn session_live(control: &ExecutionControl<'_>) -> bool {
    #[cfg(target_os = "macos")]
    if !console_session_live() {
        return false;
    }
    !control.stopped()
}

impl Backend for NativeSession {
    fn windows(
        &mut self,
        session: Uuid,
        control: &ExecutionControl<'_>,
    ) -> Result<Vec<Window>, Failure> {
        if !session_live(control) || session != self.window.session {
            return Err(Failure::StaleTarget);
        }
        #[cfg(target_os = "windows")]
        if !self.process.authorized() || !session_live(control) {
            return Err(Failure::StaleTarget);
        }
        Ok(vec![self.window])
    }

    fn observe_semantic(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<(ObservationRef, Vec<Uuid>), Failure> {
        self.snapshot = None;
        if window != self.window || !session_live(control) {
            return Err(Failure::StaleTarget);
        }
        #[cfg(target_os = "windows")]
        let live = || session_live(control) && self.process.authorized() && session_live(control);
        #[cfg(target_os = "macos")]
        let live = || session_live(control);
        #[cfg(target_os = "macos")]
        let snapshot = crate::macos::observe(
            &self.application,
            &self.handle,
            window,
            control.deadline,
            live,
        );
        #[cfg(target_os = "windows")]
        let snapshot = crate::windows::observe(
            &self.api,
            self.pid,
            &self.handle,
            window,
            control.deadline,
            live,
        );
        let snapshot = snapshot.ok_or(Failure::StaleTarget)?;
        let receipt = snapshot.receipt();
        self.snapshot = Some(snapshot);
        Ok(receipt)
    }

    fn set_value(
        &mut self,
        target: ElementRef,
        text: &str,
        control: &ExecutionControl<'_>,
    ) -> Result<(), Failure> {
        let snapshot = self.snapshot.as_mut().ok_or(Failure::StaleTarget)?;
        #[cfg(target_os = "windows")]
        let live = || session_live(control) && self.process.authorized() && session_live(control);
        #[cfg(target_os = "macos")]
        let live = || session_live(control);
        #[cfg(target_os = "macos")]
        let outcome = crate::macos::replace_value(&self.application, snapshot, target, text, live);
        #[cfg(target_os = "windows")]
        let outcome =
            crate::windows::replace_value(&self.api, self.pid, snapshot, target, text, live);
        match outcome {
            WriteOutcome::Completed => Ok(()),
            WriteOutcome::Refused => Err(Failure::StaleTarget),
            WriteOutcome::Indeterminate => {
                self.snapshot = None;
                Err(Failure::Indeterminate)
            }
        }
    }

    fn focus(&mut self, _: Window, _: &ExecutionControl<'_>) -> Result<(), Failure> {
        Err(Failure::Unsupported)
    }
}

/// Private two-window qualification entry. The launcher owns the target application.
pub(super) fn replay(args: &[String], _on_logout: fn() -> !) -> Result<(), &'static str> {
    let [pid, nonce, session, rest @ ..] = args else {
        return Err("expected fixture identity");
    };
    let pid: u32 = pid.parse().map_err(|_| "invalid fixture PID")?;
    if pid == 0 || pid > i32::MAX as u32 {
        return Err("invalid fixture PID");
    }
    Uuid::parse_str(nonce).map_err(|_| "invalid fixture nonce")?;
    let title = format!("Talos-I360-{nonce}-target");
    let session = Uuid::parse_str(session).map_err(|_| "invalid session")?;
    let mut bytes = [0; 16];
    getrandom::fill(&mut bytes).map_err(|_| "randomness unavailable")?;
    let window = Window {
        session,
        window: uuid::Builder::from_random_bytes(bytes).into_uuid(),
    };
    #[cfg(target_os = "macos")]
    let mut backend = {
        if !rest.is_empty() {
            return Err("unexpected fixture arguments");
        }
        if !crate::macos::trusted() {
            return Err("Accessibility permission denied");
        }
        if !console_session_live() {
            return Err("fixture console session unavailable");
        }
        crate::macos::monitor_logout(_on_logout)?;
        let application = Handle::application(pid as i32).ok_or("fixture application missing")?;
        let mut matches = crate::macos::windows(&application, console_session_live)
            .ok_or("fixture inventory unavailable")?
            .into_iter()
            .filter(|w| w.fixture_title(&title));
        let handle = matches.next().ok_or("fixture window missing")?;
        if matches.next().is_some() {
            return Err("ambiguous fixture");
        }
        NativeSession {
            window,
            handle,
            application,
            snapshot: None,
        }
    };
    #[cfg(target_os = "windows")]
    let mut backend = {
        let [hwnd] = rest else {
            return Err("expected fixture HWND");
        };
        let hwnd: isize = hwnd.parse().map_err(|_| "invalid HWND")?;
        let process = crate::windows::Process::bind(pid)
            .filter(crate::windows::Process::authorized)
            .ok_or("fixture application unavailable")?;
        let apartment = crate::windows::Apartment::enter().ok_or("COM unavailable")?;
        let api = uiautomation::UIAutomation::new_direct().map_err(|_| "UIA unavailable")?;
        let handle = api
            .element_from_handle(hwnd.into())
            .map_err(|_| "fixture window missing")?;
        if handle.get_native_window_handle().map(isize::from).ok() != Some(hwnd)
            || !crate::windows::top_level(&api, pid, &handle).unwrap_or(false)
            || handle.get_name().ok().as_ref() != Some(&title)
            || !process.authorized()
        {
            return Err("wrong fixture window");
        }
        NativeSession {
            window,
            handle,
            api,
            pid,
            process,
            _apartment: apartment,
            snapshot: None,
        }
    };
    super::serve_session(
        std::io::stdin().lock(),
        std::io::stdout().lock(),
        &mut backend,
    )
}
