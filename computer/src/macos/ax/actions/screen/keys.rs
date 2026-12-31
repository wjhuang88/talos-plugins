//! Public Quartz process delivery only. No HID post, keyboard layout
//! modification, private window-server calls or fallback to another target.
use super::*;
use crate::domain::session::actions::input::Key;
use core_foundation::base::CFTypeRef;

#[link(name = "CoreGraphics", kind = "framework")]
unsafe extern "C" {
    fn CGPreflightPostEventAccess() -> bool;
    fn CGEventSourceFlagsState(state: i32) -> u64;
    fn CGEventSourceKeyState(state: i32, key: u16) -> bool;
    fn CGEventSourceCreate(state: i32) -> CFTypeRef;
    fn CGEventCreateKeyboardEvent(source: CFTypeRef, key: u16, down: bool) -> CFTypeRef;
    fn CGEventSetFlags(event: CFTypeRef, flags: u64);
    fn CGEventPostToPid(pid: i32, event: CFTypeRef);
}

// Fixed Carbon virtual key codes. No raw code, flags or Unicode payload
// cross this boundary.
fn code(key: Key) -> u16 {
    match key {
        Key::Enter => 36,
        Key::Escape => 53,
        Key::Tab => 48,
        Key::Backspace => 51,
        Key::Left => 123,
        Key::Right => 124,
        Key::Up => 126,
        Key::Down => 125,
    }
}

fn unmodified(key: u16) -> bool {
    // SAFETY: passive preflight and transient state only. Combined session
    // state ID is zero. Do not inspect unrelated keys or start an event tap.
    unsafe {
        CGPreflightPostEventAccess()
            && CGEventSourceFlagsState(0) & 0xffff0000 == 0
            && !CGEventSourceKeyState(0, key)
    }
}

fn pair<T>(
    down: T,
    up: T,
    ready: impl Fn(bool) -> bool,
    send: impl Fn(&T),
    confirmed: impl FnOnce() -> bool,
) -> WriteOutcome {
    if !ready(true) {
        return WriteOutcome::Refused;
    }
    send(&down);
    if !ready(false) {
        return WriteOutcome::Indeterminate;
    }
    send(&up);
    // PostToPid has no success return. Do not acknowledge a pair on
    // that evidence alone or replay it to try to elicit a change.
    if confirmed() {
        WriteOutcome::Completed
    } else {
        WriteOutcome::Indeterminate
    }
}

pub(super) fn press(
    pid: i32,
    key: Key,
    ready: impl Fn(bool) -> bool,
    confirmed: impl FnOnce() -> bool,
) -> WriteOutcome {
    let key = code(key);
    if pid <= 1 || !unmodified(key) {
        return WriteOutcome::Refused;
    }
    // SAFETY: allocate a private event source and both events up front.
    // All three return retained, nullable Core Foundation objects.
    let source = unsafe { CGEventSourceCreate(-1) };
    if source.is_null() {
        return WriteOutcome::Refused;
    }
    let source = unsafe { CFType::wrap_under_create_rule(source) };
    let make = |down| {
        let event = unsafe { CGEventCreateKeyboardEvent(source.as_CFTypeRef(), key, down) };
        if event.is_null() {
            return None;
        }
        // SAFETY: a retained keyboard event from this source only.
        unsafe { CGEventSetFlags(event, 0) };
        Some(unsafe { CFType::wrap_under_create_rule(event) })
    };
    let (Some(down), Some(up)) = (make(true), make(false)) else {
        return WriteOutcome::Refused;
    };
    pair(
        down,
        up,
        |first| ready(first) && unmodified(key),
        |event| {
            // SAFETY: the immediately preceding gate proves the bound process
            // generation, single foreground window, focus and current authority.
            unsafe { CGEventPostToPid(pid, event.as_CFTypeRef()) }
        },
        confirmed,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    #[test]
    fn complete_key_pairs_require_two_live_gates_and_a_receipt() {
        assert_eq!(
            [
                Key::Enter,
                Key::Escape,
                Key::Tab,
                Key::Backspace,
                Key::Left,
                Key::Right,
                Key::Up,
                Key::Down
            ]
            .map(code),
            [36, 53, 48, 51, 123, 124, 126, 125]
        );
        for (first, last, verified, expected) in [
            (false, true, true, 0),
            (true, false, true, 1),
            (true, true, false, 2),
            (true, true, true, 2),
        ] {
            let sent = RefCell::new(Vec::new());
            let out = pair(
                1,
                2,
                |down| if down { first } else { last },
                |e| sent.borrow_mut().push(*e),
                || verified,
            );
            assert_eq!(sent.into_inner(), [1, 2][..expected]);
            assert!(match out {
                WriteOutcome::Refused => !first,
                WriteOutcome::Indeterminate => first && !(last && verified),
                WriteOutcome::Completed => first && last && verified,
            });
        }
    }
}
