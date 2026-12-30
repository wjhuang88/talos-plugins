//! Targeted AX operations for one standard foreground window. Never use
//! a system-wide AX element, a screen recording API or synthesized input.
use super::{Element, trusted};
use crate::{
    WriteOutcome,
    domain::session::actions::{Control, Intent, MAX_CONTROLS, MAX_LABEL, Provider, Role},
    macos::Application,
};
use accessibility_sys::*;
use core_foundation::{
    array::CFArray,
    base::{CFRange, CFType, TCFType},
    boolean::CFBoolean,
    string::{CFString, CFStringGetCharacters},
};
use std::{
    ptr::{null, null_mut},
    time::{Duration, Instant},
};

mod geometry;
use geometry::Bounds;

#[derive(PartialEq)]
pub(crate) struct State {
    bounds: Bounds,
    focused: Element,
}

// The only CF objects compared here are retained AX elements. AX uses
// CFEqual for their identity. Bounds store finite coordinates by bits.
impl Eq for State {}

#[derive(PartialEq)]
pub(crate) struct Child {
    element: Element,
    bounds: Bounds,
}

fn bounded_title(value: CFType) -> Option<String> {
    let text = value.downcast_into::<CFString>()?;
    let count = usize::try_from(text.char_len()).ok()?;
    if !(1..=MAX_LABEL).contains(&count) {
        return None;
    }
    // Avoid a C-string fast path that could silently truncate a title.
    let mut units = [0u16; MAX_LABEL];
    // SAFETY: count UTF-16 code units fit and the CF string is retained.
    unsafe {
        CFStringGetCharacters(
            text.as_concrete_TypeRef(),
            CFRange::init(0, count as isize),
            units.as_mut_ptr(),
        )
    };
    let name = String::from_utf16(&units[..count]).ok()?;
    (name.len() <= MAX_LABEL && !name.contains('\0')).then_some(name)
}

// Exclude secure and specialized fields as well as window decorations.
// NoValue and unsupported are the two normal representations of no subrole.
fn plain(subrole: Result<CFType, AXError>) -> Option<bool> {
    match subrole {
        Ok(value) => value.downcast_into::<CFString>().map(|_| false),
        Err(code) if code == kAXErrorNoValue || code == kAXErrorAttributeUnsupported => Some(true),
        Err(_) => None,
    }
}

fn press_supported(value: CFType) -> Option<bool> {
    let names = value.downcast_into::<CFArray>()?;
    if !(1..=16).contains(&names.len()) {
        return None;
    }
    let mut found = false;
    for name in names.get_all_values() {
        if name.is_null() {
            return None;
        }
        // SAFETY: AX action names are borrowed CF objects retained by the
        // checked array. Verify each dynamic type before using it.
        let value = unsafe { CFType::wrap_under_get_rule(name) };
        if value.downcast_into::<CFString>()? == CFString::new(kAXPressAction) {
            if found {
                return None;
            }
            found = true;
        }
    }
    Some(found)
}

impl Element {
    fn flag(&self, attribute: &str) -> Option<bool> {
        self.attribute(attribute)
            .ok()?
            .downcast_into::<CFBoolean>()
            .map(bool::from)
    }

    fn related(&self, attribute: &str) -> Option<Self> {
        Self::checked(self.attribute(attribute).ok()?)
    }

    fn supports_press(&self) -> Option<bool> {
        let mut raw = null();
        // SAFETY: retained AX receiver, writable array pointer. A successful
        // Copy transfers a reference. Validate the result before using it.
        let status = unsafe { AXUIElementCopyActionNames(self.raw(), &mut raw) };
        if status != kAXErrorSuccess || raw.is_null() {
            return None;
        }
        press_supported(unsafe { CFType::wrap_under_create_rule(raw.cast()) })
    }

    fn press(&self, allowed: impl Fn() -> bool) -> WriteOutcome {
        let action = CFString::new(kAXPressAction);
        if !allowed() {
            return WriteOutcome::Refused;
        }
        // SAFETY: retained AX element and action string. A failure can
        // follow an effect, so never retry or use another action.
        let status = unsafe { AXUIElementPerformAction(self.raw(), action.as_concrete_TypeRef()) };
        if status == kAXErrorSuccess && allowed() {
            WriteOutcome::Completed
        } else {
            WriteOutcome::Indeterminate
        }
    }

    fn hit(&self, x: f32, y: f32) -> Option<Element> {
        let mut raw = null_mut();
        // SAFETY: self is the selected application's retained AX element.
        // This is an application-scoped hit test without any pointer action.
        let status = unsafe { AXUIElementCopyElementAtPosition(self.raw(), x, y, &mut raw) };
        if status != kAXErrorSuccess || raw.is_null() {
            return None;
        }
        Self::checked(unsafe { CFType::wrap_under_create_rule(raw.cast()) })
    }
}

impl Application {
    fn active(&self) -> bool {
        self.process.live() && trusted()
    }

    fn inspect(
        &self,
        parent: &Element,
        child: &Element,
        window: Bounds,
        allowed: impl Fn() -> bool,
    ) -> Option<Option<Control<Child>>> {
        let pid = self.process.pid;
        if !allowed() || child.pid()? != pid {
            return None;
        }
        let role = child
            .attribute(kAXRoleAttribute)
            .ok()?
            .downcast_into::<CFString>()?;
        if role == CFString::new(kAXSheetRole) || role == CFString::new(kAXWindowRole) {
            return None;
        }
        let button = role == CFString::new(kAXButtonRole);
        if !(button || role == CFString::new(kAXTextFieldRole))
            || !plain(child.attribute(kAXSubroleAttribute))?
            || !child.flag(kAXEnabledAttribute)?
        {
            return Some(None);
        }
        if !allowed()
            || child.related(kAXWindowAttribute)? != *parent
            || child.related(kAXParentAttribute)? != *parent
        {
            return None;
        }
        if !button && !child.editable(pid, parent)? {
            return Some(None);
        }
        let bounds = child.bounds()?;
        let (x, y) = bounds.center_in(window)?;
        if !allowed() || self.root.as_ref()?.hit(x, y)? != *child {
            return None;
        }
        let role = if button {
            if !child.supports_press()? {
                return Some(None);
            }
            if !allowed()
                || !child.matches(kAXRoleAttribute, kAXButtonRole)?
                || !plain(child.attribute(kAXSubroleAttribute))?
            {
                return None;
            }
            Role::Button(bounded_title(child.attribute(kAXTitleAttribute).ok()?)?)
        } else {
            // Never read AXTitle or AXValue on a text control.
            Role::Edit
        };
        Some(Some(Control {
            role,
            handle: Child {
                element: child.clone(),
                bounds,
            },
        }))
    }
}

impl Provider for Application {
    type State = State;
    type Child = Child;
    type Layout = ();

    fn state(&self, parent: &Element) -> Option<State> {
        let app = self.root.as_ref()?;
        let pid = self.process.pid;
        if !self.active()
            || app.pid()? != pid
            || !app.flag(kAXFrontmostAttribute)?
            || app.flag(kAXHiddenAttribute)?
            || app.elements(kAXWindowsAttribute, 1)?.as_slice() != std::slice::from_ref(parent)
            || parent.pid()? != pid
            || !parent.matches(kAXRoleAttribute, kAXWindowRole)?
            || !parent.matches(kAXSubroleAttribute, kAXStandardWindowSubrole)?
            || parent.related(kAXParentAttribute)? != *app
            || !parent.flag(kAXMainAttribute)?
            || parent.flag(kAXMinimizedAttribute)?
            || parent.flag(kAXModalAttribute)?
        {
            return None;
        }
        let bounds = parent.bounds()?;
        let focused = app.related(kAXFocusedUIElementAttribute)?;
        if focused.pid()? != pid
            || (focused != *parent && focused.related(kAXWindowAttribute)? != *parent)
            || app.related(kAXMainWindowAttribute)? != *parent
            || app.related(kAXFocusedWindowAttribute)? != *parent
            || !app.flag(kAXFrontmostAttribute)?
            || !self.active()
        {
            return None;
        }
        Some(State { bounds, focused })
    }

    fn controls(&self, parent: &Element, live: impl Fn() -> bool) -> Option<Vec<Control<Child>>> {
        let allowed = || live() && self.active() && live();
        if !allowed() {
            return None;
        }
        let window = parent.bounds()?;
        let mut controls = Vec::new();
        for child in parent.elements(kAXChildrenAttribute, MAX_CONTROLS)? {
            if let Some(control) = self.inspect(parent, &child, window, allowed)? {
                controls.push(control);
            }
        }
        allowed().then_some(controls)
    }

    fn same(&self, left: &Child, right: &Child) -> bool {
        left == right
    }

    fn perform(
        &self,
        parent: &Element,
        child: &Control<Child>,
        intent: Intent<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
        checked: &[Control<Child>],
    ) -> WriteOutcome {
        // Perform another full comparison after the last window check.
        // Bound the age of this final projection, including the final
        // focused-window check. No dispatch if any AX call stalls.
        let end = Instant::now() + Duration::from_millis(250);
        let fresh = || live() && Instant::now() < end;
        if self.controls(parent, fresh).as_deref() != Some(checked)
            || !fresh()
            || !current()
            || !fresh()
        {
            return WriteOutcome::Refused;
        }
        let element = &child.handle.element;
        // State inspection invokes the provider too. Recheck the selected
        // control after it, including title or writability and the scoped hit.
        let Some(window) = parent.bounds() else {
            return WriteOutcome::Refused;
        };
        let guard = || fresh() && self.active() && fresh();
        let Some(Some(latest)) = self.inspect(parent, element, window, guard) else {
            return WriteOutcome::Refused;
        };
        if &latest != child || !guard() || !current() || !guard() {
            return WriteOutcome::Refused;
        }
        // Both native setters call this gate immediately before dispatch,
        // and once more only on a successful result. The result may arrive
        // after the shorter projection budget, within the operation deadline.
        let first = std::cell::Cell::new(true);
        let allowed = || {
            let before = first.replace(false);
            live() && self.active() && live() && (!before || fresh())
        };
        let result = match (&child.role, intent) {
            (Role::Button(_), Intent::Invoke) => element.press(allowed),
            (Role::Edit, Intent::Replace(text))
                if text.len() <= 16 * 1024 && !text.contains('\0') =>
            {
                element.set_value(text, allowed)
            }
            _ => return WriteOutcome::Refused,
        };
        match result {
            WriteOutcome::Completed if !current() => WriteOutcome::Indeterminate,
            other => other,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn title_conversion_is_bounded_and_lossless() {
        let label = |s: &str| bounded_title(CFString::new(s).as_CFType());
        for s in ["待办", "Other", &"x".repeat(MAX_LABEL)] {
            assert_eq!(label(s).as_deref(), Some(s));
        }
        for s in [
            "",
            "ok\0hidden",
            &"x".repeat(MAX_LABEL + 1),
            &"字".repeat(43),
        ] {
            assert!(label(s).is_none());
        }
        assert!(bounded_title(CFBoolean::true_value().as_CFType()).is_none());
    }

    #[test]
    fn secure_and_specialized_subroles_are_never_plain() {
        for role in [
            kAXSecureTextFieldSubrole,
            kAXCloseButtonSubrole,
            kAXSearchFieldSubrole,
            "other",
        ] {
            assert_eq!(plain(Ok(CFString::new(role).as_CFType())), Some(false));
        }
        assert_eq!(plain(Err(kAXErrorAttributeUnsupported)), Some(true));
        assert_eq!(plain(Err(kAXErrorNoValue)), Some(true));
        assert!(plain(Err(kAXErrorCannotComplete)).is_none());
        assert!(plain(Ok(CFBoolean::true_value().as_CFType())).is_none());
    }

    #[test]
    fn require_exactly_one_press_in_a_bounded_typed_action_list() {
        let list = |names: &[CFType]| press_supported(CFArray::from_CFTypes(names).as_CFType());
        let press = CFString::new(kAXPressAction).as_CFType();
        let other = CFString::new("Other").as_CFType();
        assert_eq!(list(std::slice::from_ref(&press)), Some(true));
        assert_eq!(list(std::slice::from_ref(&other)), Some(false));
        assert_eq!(list(&[other.clone(), press.clone()]), Some(true));
        assert!(list(&[press.clone(), press.clone()]).is_none());
        assert!(list(&[press, CFBoolean::true_value().as_CFType()]).is_none());
        assert!(list(&vec![other; 17]).is_none());
        assert!(press_supported(CFBoolean::true_value().as_CFType()).is_none());
    }
}
