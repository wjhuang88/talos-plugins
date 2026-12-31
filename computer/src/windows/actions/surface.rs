//! A narrow visual profile for opaque, flat native windows. Keep UIA identities
//! together with their client rectangles. Never route keys to "whatever has focus".
mod message;

use super::{
    Application, Dpi, MAX_CONTROLS, State, UIElement, UIValuePattern, WriteOutcome, pid_conflicts,
    platform, rect,
};
use crate::domain::session::actions::{input::Gesture, visual::match_children};
use uiautomation::types::{ControlType, TreeScope};
use windows_sys::Win32::{
    Foundation::{GetLastError, HWND, POINT, RECT, SetLastError},
    Graphics::Gdi::ScreenToClient,
    UI::{
        HiDpi::{
            DPI_AWARENESS_PER_MONITOR_AWARE, GetAwarenessFromDpiAwarenessContext, GetDpiForWindow,
            GetWindowDpiAwarenessContext,
        },
        Input::KeyboardAndMouse::IsWindowEnabled,
        WindowsAndMessaging::*,
    },
};

#[derive(PartialEq, Eq)]
struct Native {
    hwnd: isize,
    bounds: [i32; 4],
    style: i32,
    class: String,
}

impl Native {
    fn contains(&self, point: POINT) -> bool {
        let [l, t, r, b] = self.bounds;
        (l..r).contains(&point.x) && (t..b).contains(&point.y)
    }

    fn edit(&self) -> bool {
        self.class.eq_ignore_ascii_case("edit") || self.class.starts_with("WindowsForms10.EDIT.")
    }
}

// Keep the traversal bounded even if the application rearranges its children.
// Do not accept nested HWNDs, other owners, clipping or coordinate virtualization.
fn children(app: &Application, state: &State) -> Option<Vec<Native>> {
    let top = state.window as HWND;
    let [x, y, w, h] = state.client;
    let mut result = Vec::new();
    // SAFETY: all handles are borrowed from USER32 and passed back to it.
    // Only one bounded UTF-16 buffer is used for each class query.
    unsafe {
        let unsupported = |hwnd| {
            SetLastError(0);
            let style = GetWindowLongW(hwnd, GWL_EXSTYLE) as u32;
            (style == 0 && GetLastError() != 0)
                || style & (WS_EX_LAYERED | WS_EX_LAYOUTRTL | WS_EX_TRANSPARENT) != 0
                || GetDpiForWindow(hwnd) != state.dpi
                || GetAwarenessFromDpiAwarenessContext(GetWindowDpiAwarenessContext(hwnd))
                    != DPI_AWARENESS_PER_MONITOR_AWARE
        };
        if unsupported(top) || app.pid == std::process::id() {
            return None;
        }
        let mut hwnd = GetWindow(top, GW_CHILD);
        while !hwnd.is_null() {
            if result.len() == MAX_CONTROLS
                || result.iter().any(|v: &Native| v.hwnd == hwnd as isize)
                || !platform::owned_child(state.window, hwnd as isize, app.pid)
                || unsupported(hwnd)
                || !GetWindow(hwnd, GW_CHILD).is_null()
            {
                return None;
            }
            let bounds = rect(hwnd)?;
            if bounds[0] < x
                || bounds[1] < y
                || bounds[2] > x.checked_add(w)?
                || bounds[3] > y.checked_add(h)?
            {
                return None;
            }
            let mut name = [0; 256];
            let n = GetClassNameW(hwnd, name.as_mut_ptr(), name.len() as i32);
            if !(1..256).contains(&n) {
                return None;
            }
            let style = GetWindowLongW(hwnd, GWL_STYLE);
            if style as u32 & (WS_CHILD | WS_VISIBLE) != (WS_CHILD | WS_VISIBLE) {
                return None;
            }
            result.push(Native {
                hwnd: hwnd as isize,
                bounds,
                style,
                class: String::from_utf16(&name[..n as usize]).ok()?,
            });
            hwnd = GetWindow(hwnd, GW_HWNDNEXT);
        }
    }
    (!result.is_empty()).then_some(result)
}

#[derive(PartialEq, Eq)]
enum Kind {
    // The trusted application must expose a bounded accessible status
    // that changes whenever the meaning of the painted surface changes.
    Surface(String),
    Edit(Option<u16>),
    Display,
}

impl Kind {
    // A successful SendMessageTimeout only proves that a window procedure
    // returned. Require a change on the exact same retained control. Neither
    // the old nor the new value of an edit is ever requested.
    fn confirms(&self, other: &Self, gesture: Gesture<'_>) -> bool {
        match (self, other, gesture) {
            (
                Self::Surface(a),
                Self::Surface(b),
                Gesture::Click(..) | Gesture::Scroll(..) | Gesture::Press(_),
            ) => a != b,
            (Self::Edit(Some(before)), Self::Edit(Some(after)), Gesture::Insert(text)) => {
                insertion_end(*before, text) == Some(*after)
            }
            _ => false,
        }
    }
}

fn insertion_end(position: u16, text: &str) -> Option<u16> {
    // EM_GETSEL cannot disambiguate a collapsed range at 0xffff.
    let end = position.checked_add(text.encode_utf16().count().try_into().ok()?)?;
    (end > position && end != u16::MAX).then_some(end)
}

struct Leaf {
    native: Native,
    element: UIElement,
    role: ControlType,
    kind: Kind,
}

pub(crate) struct Layout {
    leaves: Vec<Leaf>,
    tick: u32,
}

impl Layout {
    pub(super) fn read(app: &Application, state: &State, live: impl Fn() -> bool) -> Option<Self> {
        let _dpi = Dpi::enter()?;
        let tick = message::activity()?;
        let api = &app.client.as_ref()?.api;
        if !live() {
            return None;
        }
        let root = api.element_from_handle(state.window.into()).ok()?;
        let condition = api.create_true_condition().ok()?;
        let walker = api.get_raw_view_walker().ok()?;
        let native = children(app, state)?;
        let raw = root.find_all(TreeScope::Children, &condition).ok()?;
        if native.len() != raw.len() || !live() {
            return None;
        }
        let handles = raw
            .iter()
            .map(|child| {
                if !live() || child.is_password().ok()? {
                    return None;
                }
                Some(isize::from(child.get_native_window_handle().ok()?))
            })
            .collect::<Option<Vec<_>>>()?;
        let matched = match_children(&native.iter().map(|c| c.hwnd).collect::<Vec<_>>(), &handles)?;
        let mut leaves = Vec::new();
        for (native, index) in native.into_iter().zip(matched) {
            if !live() {
                return None;
            }
            let element = api.element_from_handle(native.hwnd.into()).ok()?;
            let reported = element.get_process_id().ok()?;
            let handle: isize = element.get_native_window_handle().ok()?.into();
            if handle != native.hwnd
                || !api.compare_elements(raw.get(index)?, &element).ok()?
                || pid_conflicts(app.pid, reported)
                || (reported == 0
                    && !(platform::owned_form_child(state.window, handle, app.pid)
                        && element.get_framework_id().ok()? == "WinForm"))
                || element.is_password().ok()?
                || element.is_offscreen().ok()?
                || !api
                    .compare_elements(&walker.get_parent(&element).ok()?, &root)
                    .ok()?
                || !element
                    .find_all(TreeScope::Children, &condition)
                    .ok()?
                    .is_empty()
            {
                return None;
            }
            let role = element.get_control_type().ok()?;
            if native.edit() != (role == ControlType::Edit) {
                return None;
            }
            let kind = match role {
                ControlType::Edit => {
                    if native.style & ES_PASSWORD != 0 {
                        return None;
                    }
                    let caret = if handle == state.focus
                        && native.style & ES_READONLY == 0
                        && element.is_enabled().ok()?
                        && !element
                            .get_pattern::<UIValuePattern>()
                            .ok()?
                            .is_readonly()
                            .ok()?
                        && live()
                        && platform::owned_child(state.window, handle, app.pid)
                    {
                        message::caret(handle)
                    } else {
                        None
                    };
                    Kind::Edit(caret)
                }
                ControlType::Pane | ControlType::Custom | ControlType::Group
                    if element.is_enabled().ok()? =>
                {
                    let name = element.get_name().ok()?;
                    if name.is_empty()
                        || name.len() > super::MAX_LABEL
                        || name.trim() != name
                        || name.chars().any(char::is_control)
                    {
                        return None;
                    }
                    Kind::Surface(name)
                }
                ControlType::Text | ControlType::Button => Kind::Display,
                _ => return None,
            };
            leaves.push(Leaf {
                native,
                element,
                role,
                kind,
            });
        }
        let layout = Self { leaves, tick };
        (live() && layout.still_present(app, state)).then_some(layout)
    }

    pub(super) fn still_present(&self, app: &Application, state: &State) -> bool {
        message::activity() == Some(self.tick)
            && children(app, state)
                .is_some_and(|list| list.iter().eq(self.leaves.iter().map(|leaf| &leaf.native)))
    }

    pub(super) fn matches(
        &self,
        app: &Application,
        state: &State,
        live: impl Fn() -> bool,
    ) -> bool {
        self.compare(app, state, live, None)
    }

    fn compare(
        &self,
        app: &Application,
        state: &State,
        live: impl Fn() -> bool,
        effect: Option<(isize, Gesture<'_>)>,
    ) -> bool {
        let Some(client) = &app.client else {
            return false;
        };
        let Some(other) = Self::read(app, state, &live) else {
            return false;
        };
        let mut confirmed = effect.is_none();
        self.tick == other.tick
            && self.leaves.len() == other.leaves.len()
            && self.leaves.iter().zip(other.leaves).all(|(a, b)| {
                live()
                    && a.native == b.native
                    && a.role == b.role
                    && client
                        .api
                        .compare_elements(&a.element, &b.element)
                        .unwrap_or(false)
                    && match effect {
                        Some((hwnd, gesture)) if a.native.hwnd == hwnd => {
                            if confirmed || !a.kind.confirms(&b.kind, gesture) {
                                return false;
                            }
                            confirmed = true;
                            true
                        }
                        _ => a.kind == b.kind,
                    }
            })
            && confirmed
            && live()
    }

    pub(super) fn redact(&self, state: State, pixels: &mut [u8]) -> Option<()> {
        let [left, top, width, _] = state.client;
        for leaf in &self.leaves {
            if matches!(leaf.kind, Kind::Edit(_)) {
                let [l, t, r, b] = leaf.native.bounds;
                for y in (t - top)..(b - top) {
                    let row = y.checked_mul(width)?;
                    let start = usize::try_from(row.checked_add(l - left)?)
                        .ok()?
                        .checked_mul(3)?;
                    let end = usize::try_from(row.checked_add(r - left)?)
                        .ok()?
                        .checked_mul(3)?;
                    pixels.get_mut(start..end)?.fill(0);
                }
            }
        }
        Some(())
    }

    fn destination(&self, state: &State, gesture: Gesture<'_>) -> Option<(&Leaf, POINT)> {
        let [left, top, _, _] = state.client;
        let screen = match gesture {
            Gesture::Click(x, y) | Gesture::Scroll(x, y, _, _) => POINT {
                x: left.checked_add(x.try_into().ok()?)?,
                y: top.checked_add(y.try_into().ok()?)?,
            },
            Gesture::Press(_) | Gesture::Insert(_) => {
                // A visual receipt carries no focus identifier. Require an
                // unambiguous recipient for an operator reviewing this action.
                if self
                    .leaves
                    .iter()
                    .filter(|leaf| {
                        matches!(
                            (&leaf.kind, gesture),
                            (Kind::Surface(_), Gesture::Press(_))
                                | (Kind::Edit(_), Gesture::Insert(_))
                        )
                    })
                    .count()
                    != 1
                {
                    return None;
                }
                let [l, t, r, b] = self
                    .leaves
                    .iter()
                    .find(|leaf| leaf.native.hwnd == state.focus)?
                    .native
                    .bounds;
                POINT {
                    x: l.midpoint(r),
                    y: t.midpoint(b),
                }
            }
        };
        let mut hits = self
            .leaves
            .iter()
            .filter(|leaf| leaf.native.contains(screen));
        let leaf = hits.next()?;
        if hits.next().is_some() {
            return None;
        }
        match (&leaf.kind, gesture) {
            (Kind::Surface(_), Gesture::Click(..) | Gesture::Scroll(..)) => (),
            (Kind::Surface(_), Gesture::Press(_)) | (Kind::Edit(Some(_)), Gesture::Insert(_))
                if leaf.native.hwnd == state.focus => {}
            _ => return None,
        }
        Some((leaf, screen))
    }

    pub(super) fn send(
        &self,
        app: &Application,
        state: &State,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        let Some(_dpi) = Dpi::enter() else {
            return WriteOutcome::Refused;
        };
        let Some((target, screen)) = self.destination(state, gesture) else {
            return WriteOutcome::Refused;
        };
        let Some(local) = target.hit(state, screen) else {
            return WriteOutcome::Refused;
        };
        let verified = || {
            current()
                && self.matches(app, state, &current)
                && current()
                && self.still_present(app, state)
                && target
                    .hit(state, screen)
                    .is_some_and(|point| point.x == local.x && point.y == local.y)
                && platform::owned_child(state.window, target.native.hwnd, app.pid)
        };
        let ready = || {
            verified()
                && app.process.authorized()
                && super::foreground(state.window, app.pid).as_ref() == Some(state)
                && live()
        };
        // Only short local queries after the final selection sample.
        let final_gate = || {
            let hwnd = target.native.hwnd as HWND;
            let mut info = GUITHREADINFO {
                cbSize: size_of::<GUITHREADINFO>() as u32,
                ..Default::default()
            };
            // SAFETY: sized output and borrowed handles already bound to the
            // same process and desktop. No remote UIA or WTS call in this gate.
            unsafe {
                live()
                    && GetForegroundWindow() == state.window as HWND
                    && GetGUIThreadInfo(state.thread, &mut info) != 0
                    && info.hwndActive == state.window as HWND
                    && info.hwndFocus == state.focus as HWND
                    && info.flags & !GUI_CARETBLINKING == 0
                    && info.hwndCapture.is_null()
                    && info.hwndMenuOwner.is_null()
                    && info.hwndMoveSize.is_null()
                    && GetWindowLongW(hwnd, GWL_STYLE) == target.native.style
                    && GetDpiForWindow(hwnd) == state.dpi
                    && rect(hwnd) == Some(target.native.bounds)
                    && super::unobstructed(state.window, target.native.hwnd, screen)
                    && platform::owned_child(state.window, target.native.hwnd, app.pid)
                    && live()
            }
        };
        match message::dispatch(target, gesture, screen, local, self.tick, ready, final_gate) {
            WriteOutcome::Completed => {
                // One readback, never a retry or another capture. Loss of
                // authority after dispatch cannot become a fresh refusal.
                if current()
                    && self.compare(app, state, &current, Some((target.native.hwnd, gesture)))
                    && current()
                    && self.still_present(app, state)
                    && final_gate()
                    && message::activity() == Some(self.tick)
                    && live()
                {
                    WriteOutcome::Completed
                } else {
                    WriteOutcome::Indeterminate
                }
            }
            other => other,
        }
    }
}

impl Leaf {
    fn hit(&self, state: &State, screen: POINT) -> Option<POINT> {
        let hwnd = self.native.hwnd as HWND;
        let mut local = screen;
        let mut client = RECT::default();
        // SAFETY: borrowed validated HWND and local out parameters. Recheck
        // screen hits even though delivery uses only a retained native child.
        unsafe {
            if !super::unobstructed(state.window, self.native.hwnd, screen)
                || IsWindowEnabled(hwnd) == 0
                || IsWindowUnicode(hwnd) == 0
                || ScreenToClient(hwnd, &mut local) == 0
                || GetClientRect(hwnd, &mut client) == 0
                || !(0..client.right).contains(&local.x)
                || !(0..client.bottom).contains(&local.y)
            {
                return None;
            }
        }
        Some(local)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::domain::session::actions::input::Key;

    #[test]
    fn a_handled_message_needs_a_target_specific_change() {
        let old = Kind::Surface("Page A".into());
        let next = Kind::Surface("Page B".into());
        for gesture in [
            Gesture::Click(3, 4),
            Gesture::Scroll(3, 4, 0, -1),
            Gesture::Press(Key::Right),
        ] {
            assert!(!old.confirms(&old, gesture));
            assert!(old.confirms(&next, gesture));
            assert!(!old.confirms(&Kind::Display, gesture));
            assert!(!old.confirms(&Kind::Edit(Some(4)), gesture));
        }
        assert!(!old.confirms(&next, Gesture::Insert("x")));
    }

    #[test]
    fn only_an_exact_utf16_caret_advance_counts() {
        let before = Kind::Edit(Some(1));
        let insert = Gesture::Insert("字🦀");
        assert!(before.confirms(&Kind::Edit(Some(4)), insert));
        for other in [None, Some(1), Some(3), Some(5)] {
            assert!(!before.confirms(&Kind::Edit(other), insert));
        }
        assert!(!Kind::Edit(None).confirms(&Kind::Edit(Some(4)), insert));
        assert_eq!(insertion_end(65533, "x"), Some(65534));
        assert_eq!(insertion_end(65533, "🦀"), None);
        assert_eq!(insertion_end(65534, "🦀"), None);
        assert_eq!(insertion_end(0, ""), None);
    }
}
