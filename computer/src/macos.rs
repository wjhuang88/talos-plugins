//! Application-scoped macOS accessibility inventory.
mod ax;
pub(crate) use ax::Element;
pub(crate) use ax::console_session_live;
pub use ax::trusted;

use crate::{
    ElementRef, WindowRef, WriteOutcome, domain::session::native::Desktop,
    semantic_binding::SemanticBinding,
};
use accessibility_sys::{
    kAXChildrenAttribute, kAXRoleAttribute, kAXWindowRole, kAXWindowsAttribute,
};
use std::time::Instant;

pub(crate) struct Application {
    process: ax::Process,
    root: Option<Element>,
}

type Snapshot = SemanticBinding<(Element, Element)>;

impl Desktop for Application {
    type Handle = Element;

    fn bind(pid: u32) -> Option<Self> {
        Some(Self {
            process: ax::Process::bind(pid)?,
            root: None,
        })
    }

    fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<Element>> {
        let live = || allowed() && self.process.live() && allowed();
        if !live() || !trusted() {
            return None;
        }
        if self.root.is_none() {
            self.root = Some(Element::application(self.process.pid)?);
        }
        let application = self.root.as_ref()?;
        if application.pid()? != self.process.pid {
            return None;
        }
        windows(application, live)
    }
}

impl crate::domain::session::native::LegacyDesktop for Application {
    fn observe(
        &self,
        handle: &Element,
        window: WindowRef,
        expires: Instant,
        allowed: impl Fn() -> bool,
    ) -> Option<Snapshot> {
        observe(self.root.as_ref()?, handle, window, expires, || {
            allowed() && self.process.live() && allowed()
        })
    }

    fn replace(
        &self,
        binding: &mut Snapshot,
        target: ElementRef,
        text: &str,
        allowed: impl Fn() -> bool,
    ) -> WriteOutcome {
        let Some(application) = &self.root else {
            return WriteOutcome::Refused;
        };
        replace_value(application, binding, target, text, || {
            allowed() && self.process.live() && allowed()
        })
    }
}

/// Read retained windows from one bound application while its grant is live.
pub(crate) fn windows(
    application: &Element,
    authorized: impl Fn() -> bool,
) -> Option<Vec<Element>> {
    let live = || authorized() && trusted();
    if !live() {
        return None;
    }
    let pid = application.pid()?;
    let windows = application.elements(kAXWindowsAttribute, 165)?;
    for window in &windows {
        if !live() || window.pid()? != pid || !window.matches(kAXRoleAttribute, kAXWindowRole)? {
            return None;
        }
    }
    live().then_some(windows)
}

/// Replace a retained AX text field only while it remains a direct, editable child.
pub(crate) fn replace_value(
    application: &Element,
    binding: &mut Snapshot,
    target: ElementRef,
    text: &str,
    authorized: impl Fn() -> bool,
) -> WriteOutcome {
    let Some((window, field)) = binding.take(target) else {
        return WriteOutcome::Refused;
    };
    let live = || binding.is_live() && authorized() && trusted() && authorized();
    let attached = || -> Option<bool> {
        if !live()
            || !windows(application, live)?.contains(&window)
            || !window.elements(kAXChildrenAttribute, 256)?.contains(&field)
            || !live()
        {
            return Some(false);
        }
        field.editable(application.pid()?, &window)
    };
    if text.len() > 16 * 1024 || text.contains('\0') || attached() != Some(true) {
        return WriteOutcome::Refused;
    }
    match field.set_value(text, live) {
        WriteOutcome::Completed if attached() != Some(true) || !live() => {
            WriteOutcome::Indeterminate
        }
        result => result,
    }
}

/// Observe direct non-secure writable text fields in a live, authorized window.
pub(crate) fn observe(
    application: &Element,
    window: &Element,
    reference: WindowRef,
    expires: Instant,
    authorized: impl Fn() -> bool,
) -> Option<Snapshot> {
    let live = || Instant::now() < expires && authorized() && trusted();
    if !windows(application, live)?.contains(window) {
        return None;
    }
    let pid = application.pid()?;
    let mut controls = Vec::new();
    for child in window.elements(kAXChildrenAttribute, 256)? {
        if !live() {
            return None;
        }
        if child.editable(pid, window)? {
            controls.push((window.clone(), child));
        }
    }
    if !windows(application, live)?.contains(window) || !live() {
        return None;
    }
    SemanticBinding::issue(reference, expires, controls)
}

// Only the separately supervised helper can end its process. Embedders own termination.
pub(crate) fn monitor_logout(on_logout: fn() -> !) -> Result<(), &'static str> {
    std::thread::Builder::new()
        .name("console-session".into())
        .spawn(move || {
            loop {
                if !console_session_live() {
                    on_logout();
                }
                std::thread::sleep(std::time::Duration::from_millis(250));
            }
        })
        .map(|_| ())
        .map_err(|_| "console monitor unavailable")
}
