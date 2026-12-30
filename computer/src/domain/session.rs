//! One operator-selected application. The host must admit each request separately.
use super::{Backend, ExecutionControl, Failure, Window};
use crate::{ElementRef, ObservationRef};
use std::{
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};
use uuid::Uuid;

#[cfg(target_os = "linux")]
mod linux;
#[cfg(target_os = "linux")]
use linux::Platform;
#[cfg(any(
    test,
    all(target_os = "macos", feature = "macos-actions"),
    all(target_os = "windows", feature = "windows-actions"),
    all(target_os = "linux", feature = "linux-actions")
))]
pub(crate) mod actions;
#[cfg(any(
    test,
    target_os = "windows",
    target_os = "macos",
    all(target_os = "linux", feature = "linux-actions")
))]
pub(crate) mod native;
#[cfg(target_os = "windows")]
type Platform = native::Inventory<crate::windows::Application>;
#[cfg(target_os = "macos")]
type Platform = native::Inventory<crate::macos::Application>;
const REFERENCE_LIFETIME: Duration = Duration::from_secs(180);

fn fresh() -> Result<Uuid, Failure> {
    let mut bytes = [0; 16];
    getrandom::fill(&mut bytes).map_err(|_| Failure::Unsupported)?;
    Ok(uuid::Builder::from_random_bytes(bytes).into_uuid())
}

/// One reusable, synchronous v1 backend for a trusted embedding host.
///
/// Construct and call it on a dedicated worker thread, outside an async runtime.
/// The caller owns operator selection of a stable, qualified application, exact
/// per-operation grants, cancellation, supervision and uncertain-write recovery.
/// This API makes no subprocess, keyboard, screenshot or clipboard requests.
/// Use the separately supervised executable for enforceable termination.
pub struct ComputerSession {
    platform: Platform,
    session: Option<Uuid>,
    ended: bool,
    #[cfg(target_os = "macos")]
    on_logout: Option<fn() -> !>,
    // Native handles and their runtime belong to this worker.
    _thread: std::marker::PhantomData<std::rc::Rc<()>>,
}

impl ComputerSession {
    /// Select a live application PID without contacting the accessibility service.
    /// Never pass a PID supplied by a model or by a workspace.
    pub fn new(pid: u32) -> Result<Self, &'static str> {
        if pid == 0 || pid > i32::MAX as u32 {
            return Err("invalid application");
        }
        Ok(Self {
            platform: Platform::new(pid).ok_or("application unavailable")?,
            session: None,
            ended: false,
            #[cfg(target_os = "macos")]
            on_logout: None,
            _thread: std::marker::PhantomData,
        })
    }

    /// Standalone process only. Begin console monitoring on the first granted inventory.
    #[cfg(target_os = "macos")]
    #[doc(hidden)]
    pub fn supervised(pid: u32, on_logout: fn() -> !) -> Result<Self, &'static str> {
        let mut session = Self::new(pid)?;
        session.on_logout = Some(on_logout);
        Ok(session)
    }

    /// Execute one host-approved v1 request from original bytes, returning a
    /// success object or a typed failure string encoded as JSON. An error after
    /// possible dispatch is indeterminate. Never retry or reuse a terminal session.
    pub fn execute(
        &mut self,
        request: &[u8],
        deadline: Instant,
        cancelled: &AtomicBool,
    ) -> Result<String, &'static str> {
        if self.ended {
            return Err("session ended");
        }
        #[cfg(target_os = "linux")]
        if tokio::runtime::Handle::try_current().is_ok() {
            return Err("run on a dedicated native thread");
        }
        let control = ExecutionControl {
            cancelled,
            deadline: deadline.min(Instant::now() + Duration::from_secs(60)),
        };
        let reply = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            super::dispatch(request, self, &control)
        }))
        .unwrap_or(Ok(r#""indeterminate""#.to_owned()));
        let stopped = control.stopped();
        if reply.as_ref().is_err()
            || stopped
            || reply.as_deref().is_ok_and(|s| {
                matches!(
                    s,
                    r#""indeterminate""#
                        | r#""partial_effect""#
                        | r#""stale_target""#
                        | r#""revoked""#
                )
            })
        {
            self.ended = true;
        }
        // A late success must not authorize another call or look like a
        // timely acknowledgement to the embedding host.
        if stopped && reply.as_deref().is_ok_and(|s| !s.starts_with('"')) {
            return Ok(r#""indeterminate""#.into());
        }
        reply
    }
}

impl Backend for ComputerSession {
    fn capabilities(&self) -> Result<String, Failure> {
        Ok(r#"{"capabilities":["capabilities","open_session","list_windows","observe_semantic","set_value","close_session"]}"#.into())
    }

    fn open(&mut self) -> Result<Uuid, Failure> {
        if self.session.is_some() {
            return Err(Failure::StaleTarget);
        }
        let id = fresh()?;
        self.session = Some(id);
        Ok(id)
    }

    fn close(&mut self, id: Uuid) -> Result<(), Failure> {
        self.ended = true;
        if self.session.take() != Some(id) {
            return Err(Failure::StaleTarget);
        }
        Ok(())
    }

    fn windows(
        &mut self,
        session: Uuid,
        control: &ExecutionControl<'_>,
    ) -> Result<Vec<Window>, Failure> {
        if self.session != Some(session) {
            return Err(Failure::StaleTarget);
        }
        #[cfg(target_os = "macos")]
        if let Some(on_logout) = self.on_logout.take() {
            if control.stopped() || !crate::macos::console_session_live() {
                return Err(Failure::StaleTarget);
            }
            crate::macos::monitor_logout(on_logout).map_err(|_| Failure::StaleTarget)?;
        }
        self.platform.windows(session, control)
    }

    fn observe_semantic(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<(ObservationRef, Vec<Uuid>), Failure> {
        if self.session != Some(window.session) {
            return Err(Failure::StaleTarget);
        }
        self.platform.observe(window, control)
    }

    fn set_value(
        &mut self,
        target: ElementRef,
        text: &str,
        control: &ExecutionControl<'_>,
    ) -> Result<(), Failure> {
        if self.session != Some(target.observation.window.session) || text.contains('\0') {
            return Err(Failure::StaleTarget);
        }
        self.platform.replace(target, text, control)
    }

    fn focus(&mut self, _: Window, _: &ExecutionControl<'_>) -> Result<(), Failure> {
        Err(Failure::Unsupported)
    }
}
