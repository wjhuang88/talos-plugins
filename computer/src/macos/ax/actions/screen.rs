//! One window, one verified display and a short-lived ScreenCaptureKit filter.
//! Do not use WindowServer metadata alone as authority for an AX operation.
mod delivery;
mod keys;
mod values;
mod widget;
use super::*;
use crate::domain::session::actions::{input::Gesture, pixels::Mask, visual::Capture};
use std::{ffi::c_void, ptr::NonNull};
use widget::Widget;

#[repr(C)]
#[derive(Clone, Copy, PartialEq, Eq)]
struct Surface {
    pid: i32,
    x: i32,
    y: i32,
    width: u32,
    height: u32,
    window: u32,
    display: u32,
    scale: u32,
}

unsafe extern "C" {
    fn CGPreflightScreenCaptureAccess() -> bool;
    fn talos_surface(surface: &mut Surface) -> i32;
    fn talos_prepare(surface: Surface) -> *mut c_void;
    fn talos_drop_filter(filter: *mut c_void);
    fn talos_pixels(
        filter: *mut c_void,
        surface: Surface,
        rgba: *mut u8,
        length: usize,
        authorized: unsafe extern "C" fn(*const c_void) -> bool,
        context: *const c_void,
    ) -> bool;
}

struct Gate<'a>(&'a dyn Fn() -> bool);

unsafe extern "C" fn authorized(context: *const c_void) -> bool {
    // SAFETY: talos_pixels calls back synchronously on this thread, once,
    // before starting capture. Neither callbacks nor the context escape.
    let gate = unsafe { &*context.cast::<Gate<'_>>() };
    std::panic::catch_unwind(std::panic::AssertUnwindSafe(gate.0)).unwrap_or(false)
}

fn permit_press(
    inspect: impl FnOnce() -> bool,
    current: impl FnOnce() -> bool,
    surface: impl FnOnce() -> bool,
    interactive: impl FnOnce() -> bool,
    timely: impl FnOnce() -> bool,
) -> bool {
    // Either the AX queries or the window server can suspend.
    inspect() && current() && surface() && interactive() && timely()
}

fn allow_disclosure(
    active: impl Fn() -> bool,
    visible: impl FnOnce() -> bool,
    screen_access: impl FnOnce() -> bool,
) -> bool {
    // Any window or AX query may suspend. End with fresh session and TCC
    // checks. The caller tests expiry and cancellation after this returns.
    active() && visible() && active() && screen_access()
}

struct Filter(NonNull<c_void>);

impl Drop for Filter {
    fn drop(&mut self) {
        // SAFETY: one retained filter from talos_prepare, released once.
        unsafe { talos_drop_filter(self.0.as_ptr()) }
    }
}

pub(super) fn profile() -> bool {
    // SAFETY: passive access check. No other screen API during negotiation.
    unsafe { CGPreflightScreenCaptureAccess() }
}

impl Surface {
    fn from_ax(pid: i32, bounds: Bounds) -> Option<Self> {
        let [x, y, w, h] = bounds.whole()?;
        Some(Self {
            pid,
            x,
            y,
            width: w.try_into().ok()?,
            height: h.try_into().ok()?,
            window: 0,
            display: 0,
            scale: 0,
        })
    }

    fn checked(mut self) -> Option<Self> {
        // SAFETY: Surface has the shared C layout, valid for this synchronous call.
        (unsafe { talos_surface(&mut self) } == 0).then_some(self)
    }

    fn relative(self, bounds: Bounds) -> Option<[u32; 4]> {
        let [x, y, w, h] = bounds.whole()?;
        Some([
            (x - self.x).try_into().ok()?,
            (y - self.y).try_into().ok()?,
            w.try_into().ok()?,
            h.try_into().ok()?,
        ])
    }
}

#[derive(PartialEq)]
pub(crate) struct Layout {
    surface: Surface,
    parent: Element,
    controls: Vec<Widget>,
    mask: Mask,
}

fn leaf(child: &Element) -> Option<bool> {
    no_children(|name| child.attribute(name))
}

// AXChildren is required on a container. A leaf may have no value for
// this attribute. Contradictory visible children must also veto capture.
// Neither a failed message nor a malformed response means "no children".
fn no_children(mut read: impl FnMut(&str) -> Result<CFType, AXError>) -> Option<bool> {
    for key in [kAXChildrenAttribute, kAXVisibleChildrenAttribute] {
        match read(key) {
            Ok(value) => {
                if !value.downcast_into::<CFArray>()?.is_empty() {
                    return Some(false);
                }
            }
            Err(code) if code == kAXErrorNoValue || code == kAXErrorAttributeUnsupported => {}
            Err(_) => return None,
        }
    }
    Some(true)
}

impl Layout {
    pub(super) fn read(
        app: &Application,
        state: &State,
        current: impl Fn() -> bool,
    ) -> Option<Self> {
        let live = || current() && app.active() && profile();
        live().then_some(())?;
        let parent = state.parent.clone();
        if app.root.as_ref()?.related(kAXFocusedWindowAttribute)? != parent {
            return None;
        }
        // Reject private and unrecognized AX children before querying
        // WindowServer. The AX rectangle alone suffices for this pass.
        let geometry = Surface::from_ax(app.process.pid, state.bounds)?;
        let mut controls = Vec::new();
        let mut title_bottom = 0;
        for child in parent.elements(kAXChildrenAttribute, MAX_CONTROLS)? {
            if !live() || child.pid()? != app.process.pid || leaf(&child) != Some(true) {
                return None;
            }
            // A titled NSWindow can also expose its own noninteractive title.
            // Never read the text or disclose any part of that strip.
            if child.matches(kAXRoleAttribute, kAXStaticTextRole)? {
                let [_, y, _, h] = geometry.relative(child.bounds()?)?;
                if title_bottom != 0
                    || parent.related(kAXTitleUIElementAttribute)? != child
                    || y + h > 48
                {
                    return None;
                }
                title_bottom = y + h;
                continue;
            }
            if controls.iter().any(|w: &Widget| w.handle.element == child) {
                return None;
            }
            controls.push(Widget::read(app, state, &child, live)?);
        }
        if controls.is_empty()
            || !(state.focused == parent
                || controls.iter().any(|c| c.handle.element == state.focused))
            || !live()
        {
            return None;
        }
        let surface = geometry.checked()?;
        let mask = Mask::from_regions(
            (surface.width, surface.height),
            surface.scale,
            controls.iter().map(|w| {
                let rect = surface
                    .relative(w.handle.bounds)
                    .filter(|r| r[1] >= title_bottom);
                (w.region(), rect)
            }),
        )?;
        if !live() || geometry.checked()? != surface || !current() {
            return None;
        }
        Some(Self {
            surface,
            parent,
            controls,
            mask,
        })
    }

    pub(super) fn disclose(&self, app: &Application) -> bool {
        allow_disclosure(
            || app.active(),
            || self.surface.checked() == Some(self.surface),
            profile,
        )
    }

    pub(super) fn capture(
        &self,
        app: &Application,
        state: &State,
        current: impl Fn() -> bool,
    ) -> Option<Capture> {
        current().then_some(())?;
        // SAFETY: only metadata crosses this call. No pointer to Rust is retained.
        let filter = Filter(NonNull::new(unsafe { talos_prepare(self.surface) })?);
        let size = self.mask.extent;
        let mut rgba = vec![0; (size.width * size.height * 4) as usize];
        // Preparing the filter can suspend. Revalidate every AX and window
        // binding again before the only call that can acquire pixels.
        if !app.current_layout(state, self, &current) || !current() {
            return None;
        }
        let gate = Gate(&current);
        // SAFETY: retained filter and an exclusive, checked-size RGBA buffer.
        // The native implementation draws synchronously and retains neither.
        let ok = unsafe {
            talos_pixels(
                filter.0.as_ptr(),
                self.surface,
                rgba.as_mut_ptr(),
                rgba.len(),
                authorized,
                std::ptr::from_ref(&gate).cast(),
            )
        };
        (ok && current()).then_some(())?;
        self.mask.capture(&rgba)
    }
}

#[cfg(test)]
mod probe;

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn require_two_consistent_child_checks_for_an_ax_leaf() {
        let absent = [
            Err(kAXErrorNoValue),
            Err(kAXErrorAttributeUnsupported),
            Ok(CFArray::from_CFTypes(&[] as &[CFType]).as_CFType()),
        ];
        let denied = [
            Err(kAXErrorCannotComplete),
            Err(kAXErrorInvalidUIElement),
            Err(kAXErrorNotImplemented),
            Err(kAXErrorSuccess), // a null result on success
            Ok(CFBoolean::false_value().as_CFType()),
        ];
        for first in &absent {
            for second in &absent {
                let mut keys = Vec::new();
                assert_eq!(
                    no_children(|key| {
                        keys.push(key.to_owned());
                        if key == kAXChildrenAttribute {
                            first.clone()
                        } else {
                            second.clone()
                        }
                    }),
                    Some(true)
                );
                assert_eq!(keys, [kAXChildrenAttribute, kAXVisibleChildrenAttribute]);
            }
            for name in [kAXChildrenAttribute, kAXVisibleChildrenAttribute] {
                let check = |item: &Result<CFType, AXError>| {
                    no_children(|key| {
                        if key == name {
                            item.clone()
                        } else {
                            first.clone()
                        }
                    })
                };
                for invalid in &denied {
                    assert_eq!(check(invalid), None);
                }
                let child = CFString::new("child");
                assert_eq!(
                    check(&Ok(CFArray::from_CFTypes(&[child]).as_CFType())),
                    Some(false)
                );
            }
        }
    }

    #[test]
    fn final_probe_can_withdraw_focus_surface_authority_or_time() {
        let delivered = Cell::new(0);
        for lost in 0..4 {
            let status = Cell::new(None);
            if permit_press(
                || {
                    status.set(Some(lost));
                    true
                },
                || status.get() != Some(0),
                || status.get() != Some(1),
                || status.get() != Some(2),
                || status.get() != Some(3),
            ) {
                delivered.set(delivered.get() + 1);
            }
        }
        assert_eq!(delivered.get(), 0);
    }

    #[test]
    fn late_login_ax_or_recording_withdrawal_vetoes_disclosure() {
        for (active, recording, visible) in [
            (false, true, true),
            (true, false, true),
            (true, true, false),
            (true, true, true),
        ] {
            let login = Cell::new(true);
            let screen = Cell::new(true);
            assert_eq!(
                allow_disclosure(
                    || login.get(),
                    || {
                        login.set(active);
                        screen.set(recording);
                        visible
                    },
                    || screen.get()
                ),
                active && recording && visible
            );
        }
    }

    #[test]
    fn native_callback_reads_withdrawal_after_preparation() {
        let live = Cell::new(true);
        let check = || live.get();
        let gate = Gate(&check);
        let context = std::ptr::from_ref(&gate).cast();
        // SAFETY: same borrowed context and thread as the C adapter.
        assert!(unsafe { authorized(context) });
        live.set(false);
        assert!(!unsafe { authorized(context) });
    }
}
