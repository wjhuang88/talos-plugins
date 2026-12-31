//! The target is a retained direct child, never a desktop, thread queue or
//! broadcast handle. Use only system-defined synchronous messages. A missing
//! acknowledgement after the first send is never safe to replay.
use super::{Gesture, HWND, Kind, Leaf, POINT, WriteOutcome};
use crate::domain::session::actions::input::Key;
use windows_sys::Win32::UI::{
    Controls::{EM_GETSEL, EM_REPLACESEL},
    Input::KeyboardAndMouse::*,
    WindowsAndMessaging::*,
};

struct Message(u32, usize, isize);

fn send(hwnd: isize, message: Message) -> Option<usize> {
    if hwnd == 0 || hwnd == -1 || hwnd == HWND_BROADCAST as isize {
        return None;
    }
    let mut result = 0;
    // SAFETY: the only payload containing a pointer is EM_REPLACESEL. USER32
    // marshals this system message across processes. Its NUL-terminated buffer
    // lives across the synchronous call. Never address our own process.
    let sent = unsafe {
        SendMessageTimeoutW(
            hwnd as HWND,
            message.0,
            message.1,
            message.2,
            SMTO_ABORTIFHUNG | SMTO_BLOCK | SMTO_ERRORONEXIT,
            500,
            &mut result,
        )
    };
    (sent != 0).then_some(result)
}

// Do not replace selected text during insertion or request an editable value.
pub(super) fn caret(hwnd: isize) -> Option<u16> {
    let range = u32::try_from(send(hwnd, Message(EM_GETSEL, 0, 0))?).ok()?;
    (range != u32::MAX && range >> 16 == range & 0xffff).then_some(range as u16)
}

fn packed(point: POINT) -> Option<isize> {
    let x = u32::from(i16::try_from(point.x).ok()? as u16);
    let y = u32::from(i16::try_from(point.y).ok()? as u16);
    Some((x | y << 16) as isize)
}

fn wheel(point: POINT, h: i16, v: i16) -> Option<Message> {
    let (msg, steps) = match (h, v) {
        (0, -3..=-1 | 1..=3) => (WM_MOUSEWHEEL, v),
        (-3..=-1 | 1..=3, 0) => (WM_MOUSEHWHEEL, h),
        _ => return None,
    };
    let delta = steps.checked_mul(WHEEL_DELTA as i16)?;
    Some(Message(msg, (delta as u16 as usize) << 16, packed(point)?))
}

fn virtual_key(key: Key) -> VIRTUAL_KEY {
    match key {
        Key::Enter => VK_RETURN,
        Key::Escape => VK_ESCAPE,
        Key::Tab => VK_TAB,
        Key::Backspace => VK_BACK,
        Key::Left => VK_LEFT,
        Key::Right => VK_RIGHT,
        Key::Up => VK_UP,
        Key::Down => VK_DOWN,
    }
}

fn key_messages(key: Key) -> Option<(Message, Message)> {
    let vk = virtual_key(key);
    // SAFETY: a fixed, allow-listed navigation key, no keyboard state changes.
    let scan = unsafe { MapVirtualKeyW(u32::from(vk), MAPVK_VK_TO_VSC) };
    if !(1..=255).contains(&scan) {
        return None;
    }
    let extended = matches!(key, Key::Left | Key::Right | Key::Up | Key::Down);
    let data = 1 | (scan as isize) << 16 | (extended as isize) << 24;
    Some((
        Message(WM_KEYDOWN, vk.into(), data),
        Message(WM_KEYUP, vk.into(), data | 3 << 30),
    ))
}

pub(super) fn activity() -> Option<u32> {
    let mut input = LASTINPUTINFO {
        cbSize: size_of::<LASTINPUTINFO>() as u32,
        dwTime: 0,
    };
    // SAFETY: the system supplies a session-local tick only.
    (unsafe { GetLastInputInfo(&mut input) } != 0).then_some(input.dwTime)
}

fn quiet(gesture: Gesture<'_>) -> Option<u32> {
    let key = if let Gesture::Press(key) = gesture {
        Some(virtual_key(key))
    } else {
        None
    };
    // SAFETY: check only the last activity tick, modifiers, pointing buttons
    // and the requested key. No characters or input history are collected.
    unsafe {
        if [
            VK_SHIFT,
            VK_CONTROL,
            VK_MENU,
            VK_LWIN,
            VK_RWIN,
            VK_LBUTTON,
            VK_RBUTTON,
            VK_MBUTTON,
            VK_XBUTTON1,
            VK_XBUTTON2,
        ]
        .into_iter()
        .chain(key)
        .any(|vk| GetAsyncKeyState(i32::from(vk)) < 0)
        {
            return None;
        }
    }
    activity()
}

pub(super) fn dispatch(
    target: &Leaf,
    gesture: Gesture<'_>,
    screen: POINT,
    local: POINT,
    tick: u32,
    ready: impl Fn() -> bool,
    final_gate: impl Fn() -> bool,
) -> WriteOutcome {
    let hwnd = target.native.hwnd;
    let text;
    let (first, last) = match gesture {
        Gesture::Click(..) => {
            let Some(point) = packed(local) else {
                return WriteOutcome::Refused;
            };
            (
                Message(WM_LBUTTONDOWN, 1, point),
                Some(Message(WM_LBUTTONUP, 0, point)),
            )
        }
        Gesture::Scroll(_, _, h, v) => {
            let Some(wheel) = wheel(screen, h, v) else {
                return WriteOutcome::Refused;
            };
            (wheel, None)
        }
        Gesture::Insert(s) => {
            let Kind::Edit(Some(position)) = target.kind else {
                return WriteOutcome::Refused;
            };
            if super::insertion_end(position, s).is_none() {
                return WriteOutcome::Refused;
            }
            text = s.encode_utf16().chain([0]).collect::<Vec<_>>();
            (Message(EM_REPLACESEL, 1, text.as_ptr() as isize), None)
        }
        Gesture::Press(key) => {
            let Some((down, up)) = key_messages(key) else {
                return WriteOutcome::Refused;
            };
            (down, Some(up))
        }
    };
    let selection = || match target.kind {
        Kind::Edit(Some(position)) => caret(hwnd) == Some(position),
        Kind::Edit(None) => false,
        _ => true,
    };
    deliver(
        first,
        last,
        ready,
        selection,
        || quiet(gesture) == Some(tick) && final_gate(),
        |msg| send(hwnd, msg).is_some(),
    )
}

fn deliver(
    first: Message,
    last: Option<Message>,
    ready: impl Fn() -> bool,
    selection: impl Fn() -> bool,
    current: impl Fn() -> bool,
    send: impl Fn(Message) -> bool,
) -> WriteOutcome {
    // All expensive checks precede the final selection and cancellation
    // samples. Revalidate both halves, never send a release to a new owner.
    let allowed = || ready() && selection() && current();
    if !allowed() {
        return WriteOutcome::Refused;
    }
    if !send(first) || last.is_some_and(|msg| !allowed() || !send(msg)) {
        return WriteOutcome::Indeterminate;
    }
    if current() {
        WriteOutcome::Completed
    } else {
        WriteOutcome::Indeterminate
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn changes_while_inspecting_never_reach_the_first_or_second_send() {
        use std::cell::Cell;
        for after_first in [false, true] {
            for revoked in [false, true] {
                let sent = Cell::new(0);
                let valid = Cell::new(true);
                let receipt = deliver(
                    Message(0, 0, 0),
                    Some(Message(0, 0, 0)),
                    || {
                        if sent.get() == usize::from(after_first) {
                            valid.set(false);
                        }
                        true
                    },
                    || revoked || valid.get(),
                    || !revoked || valid.get(),
                    |_| {
                        sent.set(sent.get() + 1);
                        true
                    },
                );
                assert_eq!(sent.get(), usize::from(after_first));
                assert!(matches!(
                    (receipt, after_first),
                    (WriteOutcome::Refused, false) | (WriteOutcome::Indeterminate, true)
                ));
            }
        }
    }
    #[test]
    fn packed_coordinates_and_wheels_are_signed_and_checked() {
        let p = POINT { x: -10, y: 15 };
        assert_eq!(packed(p), Some(0x000f_fff6));
        let m = wheel(p, 0, -1).unwrap();
        assert_eq!((m.0, m.1, m.2), (WM_MOUSEWHEEL, 0xff88_0000, 0x000f_fff6));
        assert_eq!(wheel(p, 3, 0).unwrap().1, 360 << 16);
        assert!(wheel(p, 0, 0).is_none());
        assert!(wheel(p, 1, 1).is_none());
        assert!(wheel(p, i16::MIN, 0).is_none());
        assert!(packed(POINT { x: 32768, y: 0 }).is_none());
        assert!(packed(POINT { x: 0, y: -32769 }).is_none());
    }
}
