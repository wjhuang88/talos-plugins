//! Window-bound UI Automation operations for an explicitly provisioned application.
use uiautomation::{UIAutomation, UIElement, patterns::UIValuePattern};

use crate::{WriteOutcome, domain::session::native::Desktop, semantic_binding::SemanticBinding};
use std::{collections::HashSet, time::Instant};
use uiautomation::types::{ControlType, TreeScope, UIProperty};

#[cfg(feature = "windows-actions")]
mod actions;
mod platform;
pub(crate) use platform::{Apartment, Process};

struct Client {
    api: UIAutomation,
    _apartment: Apartment,
}

pub(crate) struct Application {
    pid: u32,
    process: platform::Process,
    client: Option<Client>,
}

// An omitted PID is inconclusive. Only independent native checks can resolve it.
fn pid_conflicts(pid: u32, reported: u32) -> bool {
    pid == 0 || (reported != 0 && reported != pid)
}

pub(crate) fn top_level(
    api: &UIAutomation,
    pid: u32,
    window: &UIElement,
) -> uiautomation::Result<bool> {
    let reported = window.get_process_id()?;
    if pid_conflicts(pid, reported) || window.get_control_type()? != ControlType::Window {
        return Ok(false);
    }
    let hwnd: isize = window.get_native_window_handle()?.into();
    Ok(platform::owned_window(hwnd, pid)
        && (reported != 0
            || (platform::form_class(hwnd) && window.get_framework_id()? == "WinForm"))
        && api.compare_elements(&api.element_from_handle(hwnd.into())?, window)?
        && api.compare_elements(
            &api.get_raw_view_walker()?.get_parent(window)?,
            &api.get_root_element()?,
        )?)
}

fn editable(
    api: &UIAutomation,
    pid: u32,
    window: &UIElement,
    child: &UIElement,
) -> uiautomation::Result<bool> {
    let parent_pid = window.get_process_id()?;
    let child_pid = child.get_process_id()?;
    if pid_conflicts(pid, parent_pid) || pid_conflicts(pid, child_pid) {
        return Ok(false);
    }
    // A missing UIA PID is never evidence of ownership. Bind both HWNDs to
    // the same native thread and verify the retained Edit against its HWND.
    if parent_pid == 0 || child_pid == 0 {
        let parent = window.get_native_window_handle()?;
        let handle: isize = child.get_native_window_handle()?.into();
        if !platform::owned_form_child(parent.into(), handle, pid)
            || window.get_framework_id()? != "WinForm"
            || child.get_framework_id()? != "WinForm"
            || !api.compare_elements(&api.element_from_handle(handle.into())?, child)?
        {
            return Ok(false);
        }
    }
    Ok(child.get_control_type()? == ControlType::Edit
        && child.is_enabled()?
        && !child.is_password()?
        && api.compare_elements(&api.get_raw_view_walker()?.get_parent(child)?, window)?
        && api.compare_elements(&api.get_control_view_walker()?.get_parent(child)?, window)?)
}

impl Desktop for Application {
    type Handle = UIElement;

    fn bind(pid: u32) -> Option<Self> {
        Some(Self {
            pid,
            process: platform::Process::bind(pid)?,
            client: None,
        })
    }

    fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<UIElement>> {
        let live = || allowed() && self.process.authorized() && allowed();
        if !live() {
            return None;
        }
        if self.client.is_none() {
            let apartment = Apartment::enter()?;
            self.client = Some(Client {
                api: UIAutomation::new_direct().ok()?,
                _apartment: apartment,
            });
        }
        let api = &self.client.as_ref()?.api;
        let mut condition = api
            .create_property_condition(UIProperty::ProcessId, (self.pid as i32).into(), None)
            .ok()?;
        // Some WinForms providers return the default UIA ProcessId. Never query
        // every zero-PID provider. Limit the extra predicates to verified HWNDs.
        for hwnd in platform::form_handles(self.pid)? {
            if !live() || !platform::owned_window(hwnd, self.pid) {
                return None;
            }
            let native = api
                .create_property_condition(
                    UIProperty::NativeWindowHandle,
                    i32::try_from(hwnd).ok()?.into(),
                    None,
                )
                .ok()?;
            condition = api.create_or_condition(condition, native).ok()?;
        }
        if !live() {
            return None;
        }
        let windows = api
            .get_root_element()
            .ok()?
            .find_all(TreeScope::Children, &condition)
            .ok()?;
        if windows.len() > platform::WINDOW_LIMIT {
            return None;
        }
        let mut result = Vec::new();
        let mut seen = HashSet::new();
        for window in windows {
            if !live() {
                return None;
            }
            if top_level(api, self.pid, &window).ok()? {
                let hwnd: isize = window.get_native_window_handle().ok()?.into();
                if !seen.insert(hwnd) {
                    return None;
                }
                result.push(window);
            }
        }
        live().then_some(result)
    }
}

impl crate::domain::session::native::LegacyDesktop for Application {
    fn observe(
        &self,
        handle: &UIElement,
        window: crate::WindowRef,
        expires: Instant,
        allowed: impl Fn() -> bool,
    ) -> Option<SemanticBinding<(UIElement, UIElement)>> {
        observe(
            &self.client.as_ref()?.api,
            self.pid,
            handle,
            window,
            expires,
            || allowed() && self.process.authorized() && allowed(),
        )
    }

    fn replace(
        &self,
        binding: &mut SemanticBinding<(UIElement, UIElement)>,
        target: crate::ElementRef,
        text: &str,
        allowed: impl Fn() -> bool,
    ) -> WriteOutcome {
        let Some(client) = &self.client else {
            return WriteOutcome::Refused;
        };
        replace_value(&client.api, self.pid, binding, target, text, || {
            allowed() && self.process.authorized() && allowed()
        })
    }
}

/// Replace an editable direct child's value after checking both retained identities.
pub fn replace_value(
    api: &UIAutomation,
    pid: u32,
    binding: &mut crate::semantic_binding::SemanticBinding<(UIElement, UIElement)>,
    target: crate::ElementRef,
    text: &str,
    authorized: impl Fn() -> bool,
) -> WriteOutcome {
    let Some((window, element)) = binding.take(target) else {
        return WriteOutcome::Refused;
    };
    let authorized = || binding.is_live() && authorized();
    let mut dispatched = false;
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(
        || -> uiautomation::Result<bool> {
            if !authorized() || text.len() > 16 * 1024 || text.contains('\0') {
                return Ok(false);
            }
            if !top_level(api, pid, &window)? || !editable(api, pid, &window, &element)? {
                return Ok(false);
            }
            let value = element.get_pattern::<UIValuePattern>()?;
            if value.is_readonly()?
                || !top_level(api, pid, &window)?
                || !editable(api, pid, &window, &element)?
                || !authorized()
            {
                return Ok(false);
            }
            dispatched = true;
            value.set_value(text)?;
            Ok(authorized()
                && top_level(api, pid, &window)?
                && editable(api, pid, &window, &element)?
                && authorized())
        },
    ));
    match result {
        Ok(Ok(true)) => WriteOutcome::Completed,
        _ if dispatched => WriteOutcome::Indeterminate,
        _ => WriteOutcome::Refused,
    }
}

/// Observe writable ValuePattern children of the authorized window.
/// A successful empty UIA query yields an empty observation; provider errors refuse it.
pub fn observe(
    api: &UIAutomation,
    pid: u32,
    window: &UIElement,
    reference: crate::WindowRef,
    expires: std::time::Instant,
    authorized: impl Fn() -> bool,
) -> Option<crate::semantic_binding::SemanticBinding<(UIElement, UIElement)>> {
    let live = || std::time::Instant::now() < expires && authorized();
    std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        if !live() || !top_level(api, pid, window).ok()? {
            return None;
        }
        let condition = api
            .create_property_condition(UIProperty::IsValuePatternAvailable, true.into(), None)
            .ok()?;
        let children = window.find_all(TreeScope::Children, &condition).ok()?;
        if children.len() > 256 || !live() {
            return None;
        }
        let mut controls = Vec::new();
        for child in children {
            if !live() {
                return None;
            }
            if editable(api, pid, window, &child).ok()?
                && !child
                    .get_pattern::<UIValuePattern>()
                    .ok()?
                    .is_readonly()
                    .ok()?
            {
                // Compare retained identities without allocating provider runtime-ID arrays.
                for (_, previous) in &controls {
                    if !live() || api.compare_elements(previous, &child).ok()? {
                        return None;
                    }
                }
                controls.push((window.clone(), child));
            }
        }
        if !live() || !top_level(api, pid, window).ok()? || !live() {
            return None;
        }
        crate::semantic_binding::SemanticBinding::issue(reference, expires, controls)
    }))
    .ok()
    .flatten()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn conflicting_process_identity_is_never_eligible_for_native_resolution() {
        assert!(!pid_conflicts(41, 41));
        assert!(!pid_conflicts(41, 0));
        assert!(pid_conflicts(41, 42));
        assert!(pid_conflicts(41, u32::MAX));
        assert!(pid_conflicts(0, 0));
        assert!(pid_conflicts(0, 41));
    }
}
