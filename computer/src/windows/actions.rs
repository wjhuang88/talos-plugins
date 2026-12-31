//! Direct UIA children of the selected foreground window only.
mod capture;
mod surface;
use super::{
    Application, UIAutomation, UIElement, UIValuePattern, pid_conflicts, platform, top_level,
};
use crate::{
    WriteOutcome,
    domain::session::actions::{Control, Intent, MAX_CONTROLS, MAX_LABEL, Provider, Role},
};
use uiautomation::{
    patterns::UIInvokePattern,
    types::{ControlType, TreeScope},
};
use windows_sys::Win32::{
    Foundation::{HWND, POINT, RECT},
    Graphics::Gdi::{ClientToScreen, MONITOR_DEFAULTTONULL, MonitorFromWindow},
    UI::{
        HiDpi::{
            DPI_AWARENESS_CONTEXT, DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, GetDpiForWindow,
            SetThreadDpiAwarenessContext,
        },
        Input::KeyboardAndMouse::IsWindowEnabled,
        WindowsAndMessaging::*,
    },
};

struct Dpi(DPI_AWARENESS_CONTEXT);
impl Dpi {
    fn enter() -> Option<Self> {
        // SAFETY: change only the calling thread, restore the previous context on return.
        let old =
            unsafe { SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2) };
        (!old.is_null()).then(|| Self(old))
    }
}
impl Drop for Dpi {
    fn drop(&mut self) {
        // SAFETY: the context came from a successful call on this thread.
        unsafe {
            SetThreadDpiAwarenessContext(self.0);
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct State {
    window: isize,
    thread: u32,
    focus: isize,
    monitor: isize,
    dpi: u32,
    bounds: [i32; 4],
    client: [i32; 4],
}

fn rect(hwnd: HWND) -> Option<[i32; 4]> {
    let mut r = RECT::default();
    // SAFETY: USER32 validates the borrowed handle and writes one RECT.
    if unsafe { GetWindowRect(hwnd, &mut r) } == 0 || r.left >= r.right || r.top >= r.bottom {
        return None;
    }
    Some([r.left, r.top, r.right, r.bottom])
}

// WindowFromPoint alone can skip disabled and transparent windows. Fail
// closed on any visible top-level bounds above the selected hit, including
// overlays that would normally let a pointer through. Read no window text.
fn unobstructed(top: isize, child: isize, point: POINT) -> bool {
    // SAFETY: pass only opaque handles and a screen point to USER32. Bound
    // the walk in case the window order changes during the check.
    unsafe {
        let mut above = GetWindow(top as HWND, GW_HWNDPREV);
        for _ in 0..256 {
            if above.is_null() {
                return WindowFromPoint(point) == child as HWND;
            }
            if IsWindowVisible(above) != 0 {
                let mut area = RECT::default();
                if GetWindowRect(above, &mut area) == 0
                    || ((area.left..area.right).contains(&point.x)
                        && (area.top..area.bottom).contains(&point.y))
                {
                    return false;
                }
            }
            above = GetWindow(above, GW_HWNDPREV);
        }
    }
    false
}

fn foreground(window: isize, pid: u32) -> Option<State> {
    let _dpi = Dpi::enter()?;
    if !platform::owned_window(window, pid) {
        return None;
    }
    let hwnd = window as HWND;
    let mut owner = 0;
    let mut info = GUITHREADINFO {
        cbSize: std::mem::size_of::<GUITHREADINFO>() as u32,
        ..Default::default()
    };
    let mut client = RECT::default();
    let mut origin = POINT::default();
    // SAFETY: all handles are borrowed, never dereferenced. The out parameters are
    // sized, initialized records. No focus changes or desktop-wide input.
    unsafe {
        let thread = GetWindowThreadProcessId(hwnd, &mut owner);
        if thread == 0
            || owner != pid
            || GetForegroundWindow() != hwnd
            || IsIconic(hwnd) != 0
            || IsWindowEnabled(hwnd) == 0
            || GetLastActivePopup(hwnd) != hwnd
            || !GetWindow(hwnd, GW_OWNER).is_null()
            || GetGUIThreadInfo(thread, &mut info) == 0
            || info.hwndActive != hwnd
            || info.hwndFocus.is_null()
            || GetAncestor(info.hwndFocus, GA_ROOT) != hwnd
            || GetWindowThreadProcessId(info.hwndFocus, &mut owner) != thread
            || owner != pid
            || info.flags & !GUI_CARETBLINKING != 0
            || !info.hwndCapture.is_null()
            || !info.hwndMenuOwner.is_null()
            || !info.hwndMoveSize.is_null()
            || GetClientRect(hwnd, &mut client) == 0
            || client.right <= 0
            || client.bottom <= 0
            || ClientToScreen(hwnd, &mut origin) == 0
        {
            return None;
        }
        let monitor = MonitorFromWindow(hwnd, MONITOR_DEFAULTTONULL);
        let dpi = GetDpiForWindow(hwnd);
        if monitor.is_null() || dpi == 0 || GetForegroundWindow() != hwnd {
            return None;
        }
        Some(State {
            window,
            thread,
            focus: info.hwndFocus as isize,
            monitor: monitor as isize,
            dpi,
            bounds: rect(hwnd)?,
            client: [origin.x, origin.y, client.right, client.bottom],
        })
    }
}

pub(crate) struct Child {
    retained: UIElement,
    hwnd: isize,
    bounds: [i32; 4],
}

fn inspect(
    api: &UIAutomation,
    pid: u32,
    parent: &UIElement,
    element: &UIElement,
) -> uiautomation::Result<Option<Control<Child>>> {
    let kind = element.get_control_type()?;
    if !matches!(kind, ControlType::Button | ControlType::Edit)
        || !element.is_enabled()?
        || element.is_password()?
        || element.is_offscreen()?
    {
        return Ok(None);
    }
    let top: isize = parent.get_native_window_handle()?.into();
    let hwnd: isize = element.get_native_window_handle()?.into();
    let parent_pid = parent.get_process_id()?;
    let reported = element.get_process_id()?;
    // Require a dedicated direct HWND even when a provider reports the expected PID.
    if pid_conflicts(pid, parent_pid)
        || pid_conflicts(pid, reported)
        || !platform::owned_child(top, hwnd, pid)
        || ((parent_pid == 0 || reported == 0)
            && !(platform::form_class(top)
                && platform::form_class(hwnd)
                && parent.get_framework_id()? == "WinForm"
                && element.get_framework_id()? == "WinForm"))
        || !api.compare_elements(&api.element_from_handle(hwnd.into())?, element)?
        || !api.compare_elements(&api.get_raw_view_walker()?.get_parent(element)?, parent)?
        || !api.compare_elements(&api.get_control_view_walker()?.get_parent(element)?, parent)?
    {
        return Ok(None);
    }
    // SAFETY: IsWindowEnabled validates the borrowed child handle.
    if unsafe { IsWindowEnabled(hwnd as HWND) } == 0 {
        return Ok(None);
    }
    let Some(_dpi) = Dpi::enter() else {
        return Ok(None);
    };
    let Some(bounds) = rect(hwnd as HWND) else {
        return Ok(None);
    };
    // Reject a covered or clipped control. This is a hit test only. Dispatch
    // still goes through a retained UIA pattern, never through screen input.
    let center = POINT {
        x: bounds[0].midpoint(bounds[2]),
        y: bounds[1].midpoint(bounds[3]),
    };
    if !unobstructed(top, hwnd, center) {
        return Ok(None);
    }
    drop(_dpi);
    let role = if kind == ControlType::Button {
        element.get_pattern::<UIInvokePattern>()?;
        Role::Button(element.get_name()?)
    } else {
        if element.get_pattern::<UIValuePattern>()?.is_readonly()? {
            return Ok(None);
        }
        Role::Edit
    };
    Ok(Some(Control {
        role,
        handle: Child {
            retained: element.clone(),
            hwnd,
            bounds,
        },
    }))
}

impl Provider for Application {
    type State = State;
    type Child = Child;
    type Layout = surface::Layout;

    fn visual_inputs(&self) -> Option<crate::domain::session::actions::visual::Inputs> {
        capture::supported().then_some(crate::domain::session::actions::visual::Inputs::ALL)
    }

    fn layout(&self, state: &State, live: impl Fn() -> bool) -> Option<Self::Layout> {
        surface::Layout::read(self, state, live)
    }

    fn current_layout(
        &self,
        state: &State,
        layout: &Self::Layout,
        live: impl Fn() -> bool,
    ) -> bool {
        layout.matches(self, state, live)
    }

    fn deliver(
        &self,
        state: &State,
        layout: &Self::Layout,
        gesture: crate::domain::session::actions::input::Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        layout.send(self, state, gesture, current, live)
    }

    fn capture(
        &self,
        state: &State,
        layout: &Self::Layout,
        live: impl Fn() -> bool,
        _: &std::sync::atomic::AtomicBool,
    ) -> Option<crate::domain::session::actions::visual::Capture> {
        capture::one(*state, layout, || {
            live() && layout.still_present(self, state) && live()
        })
    }

    fn state(&self, parent: &UIElement) -> Option<State> {
        let api = &self.client.as_ref()?.api;
        if !self.process.authorized() || !top_level(api, self.pid, parent).ok()? {
            return None;
        }
        foreground(parent.get_native_window_handle().ok()?.into(), self.pid)
    }

    fn controls(&self, parent: &UIElement, live: impl Fn() -> bool) -> Option<Vec<Control<Child>>> {
        let api = &self.client.as_ref()?.api;
        let allowed = || live() && self.process.authorized() && live();
        if !allowed() || !top_level(api, self.pid, parent).ok()? {
            return None;
        }
        let children = parent
            .find_all(TreeScope::Children, &api.create_true_condition().ok()?)
            .ok()?;
        if children.len() > 256 {
            return None;
        }
        let mut result = Vec::new();
        let mut handles = std::collections::HashSet::new();
        for child in children {
            if !allowed() {
                return None;
            }
            if let Some(control) = inspect(api, self.pid, parent, &child).ok()? {
                if result.len() == MAX_CONTROLS
                    || matches!(&control.role, Role::Button(s) if s.len() > MAX_LABEL)
                    || !handles.insert(control.handle.hwnd)
                {
                    return None;
                }
                result.push(control);
            }
        }
        allowed().then_some(result)
    }

    fn same(&self, left: &Child, right: &Child) -> bool {
        left.hwnd == right.hwnd
            && left.bounds == right.bounds
            && self.client.as_ref().is_some_and(|client| {
                client
                    .api
                    .compare_elements(&left.retained, &right.retained)
                    .unwrap_or(false)
            })
    }

    fn perform(
        &self,
        parent: &UIElement,
        selected: &Control<Child>,
        intent: Intent<'_>,
        live: impl Fn() -> bool,
        permitted: impl Fn() -> bool,
        checked: &[Control<Self::Child>],
    ) -> WriteOutcome {
        let Some(client) = self.client.as_ref() else {
            return WriteOutcome::Refused;
        };
        let element = &selected.handle.retained;
        let allowed = || live() && self.process.authorized() && live();
        // Fetching either UIA pattern can suspend while a sibling changes.
        // Recheck the entire ordered projection, then the retained element.
        let current = || {
            allowed()
                && self.controls(parent, &permitted).is_some_and(|now| {
                    now.len() == checked.len()
                        && now.iter().zip(checked).all(|(a, b)| {
                            permitted() && a.role == b.role && self.same(&a.handle, &b.handle)
                        })
                })
                && allowed()
                && inspect(&client.api, self.pid, parent, element)
                    .ok()
                    .flatten()
                    .is_some_and(|now| {
                        now.role == selected.role && self.same(&selected.handle, &now.handle)
                    })
                && allowed()
        };
        if !current() {
            return WriteOutcome::Refused;
        }
        let result = match (intent, &selected.role) {
            (Intent::Invoke, Role::Button(_)) => {
                let Ok(pattern) = element.get_pattern::<UIInvokePattern>() else {
                    return WriteOutcome::Refused;
                };
                if !current() {
                    return WriteOutcome::Refused;
                }
                pattern.invoke()
            }
            (Intent::Replace(value), Role::Edit) => {
                let Ok(pattern) = element.get_pattern::<UIValuePattern>() else {
                    return WriteOutcome::Refused;
                };
                if !matches!(pattern.is_readonly(), Ok(false)) || !current() {
                    return WriteOutcome::Refused;
                }
                pattern.set_value(value)
            }
            _ => return WriteOutcome::Refused,
        };
        // A button may change its name, focus or existence. Completion acknowledges
        // provider dispatch only. The application effect requires fresh observation.
        if result.is_ok()
            && self.process.authorized()
            && top_level(&client.api, self.pid, parent).unwrap_or(false)
        {
            WriteOutcome::Completed
        } else {
            WriteOutcome::Indeterminate
        }
    }
}
