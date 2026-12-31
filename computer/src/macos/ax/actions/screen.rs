//! One window, one verified display and a short-lived ScreenCaptureKit filter.
//! A pixel can select a regular AX button only. No Quartz event injection.
use super::*;
use crate::domain::session::actions::{
    input::Gesture,
    pixels::Buttons,
    visual::{Capture, Inputs},
};
use std::{ffi::c_void, ptr::NonNull};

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

struct Filter(NonNull<c_void>);

impl Drop for Filter {
    fn drop(&mut self) {
        // SAFETY: one retained filter from talos_prepare, released once.
        unsafe { talos_drop_filter(self.0.as_ptr()) }
    }
}

pub(super) fn profile() -> Option<Inputs> {
    // SAFETY: passive access check. No other screen API during negotiation.
    unsafe { CGPreflightScreenCaptureAccess() }.then_some(Inputs {
        click: true,
        ..Inputs::default()
    })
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
    controls: Vec<Control<Child>>,
    buttons: Buttons,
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
        let live = || current() && app.active() && profile().is_some();
        live().then_some(())?;
        let parent = app.root.as_ref()?.related(kAXFocusedWindowAttribute)?;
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
            if !child.matches(kAXRoleAttribute, kAXButtonRole)? {
                return None;
            }
            controls.push(app.inspect(&parent, &child, state, live)??);
        }
        if controls.is_empty()
            || !(state.focused == parent
                || controls.iter().any(|c| c.handle.element == state.focused))
            || !live()
        {
            return None;
        }
        let surface = geometry.checked()?;
        let buttons = Buttons::new(
            (surface.width, surface.height),
            surface.scale,
            &controls,
            |child| {
                let rect = surface.relative(child.bounds)?;
                (rect[1] >= title_bottom).then_some(rect)
            },
        )?;
        if !live() || geometry.checked()? != surface || !current() {
            return None;
        }
        Some(Self {
            surface,
            parent,
            controls,
            buttons,
        })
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
        let size = self.buttons.extent;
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
        self.buttons.capture(&rgba)
    }

    pub(super) fn click(
        &self,
        app: &Application,
        state: &State,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        let Gesture::Click(x, y) = gesture else {
            return WriteOutcome::Refused;
        };
        let Some(index) = self.buttons.target(x, y) else {
            return WriteOutcome::Refused;
        };
        let button = &self.controls[index].handle.element;
        let scale = self.surface.scale as f32;
        let hit = || {
            let x = self.surface.x as f32 + (x as f32 + 0.5) / scale;
            let y = self.surface.y as f32 + (y as f32 + 0.5) / scale;
            app.root.as_ref().and_then(|root| root.hit(x, y)).as_ref() == Some(button)
        };
        let start = Instant::now();
        let fresh = || live() && start.elapsed() < Duration::from_millis(250);
        if !fresh() || !app.current_layout(state, self, &current) || !fresh() || !hit() {
            return WriteOutcome::Refused;
        }
        let before = std::cell::Cell::new(true);
        button.press(|| {
            let initial = before.replace(false);
            permit_press(
                || {
                    live()
                        && (!initial
                            || (fresh()
                                && hit()
                                && app
                                    .inspect(&self.parent, button, state, fresh)
                                    .flatten()
                                    .as_ref()
                                    == Some(&self.controls[index])
                                && fresh()
                                && leaf(button) == Some(true)
                                && fresh()))
                },
                &current,
                || self.surface.checked() == Some(self.surface),
                || {
                    app.root
                        .as_ref()
                        .and_then(|root| root.flag(kAXFrontmostAttribute))
                        == Some(true)
                        && app.active()
                        && profile().is_some()
                },
                || live() && (!initial || fresh()),
            )
        })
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
