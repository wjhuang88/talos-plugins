//! Public Quartz process delivery only. No HID post, keyboard layout
//! modification, private window-server calls or fallback to another target.
use super::*;
use crate::domain::session::actions::{input::Key, receipt::Receipt};
use core_foundation::base::CFTypeRef;

#[link(name = "CoreGraphics", kind = "framework")]
unsafe extern "C" {
    fn CGPreflightPostEventAccess() -> bool;
    fn CGEventSourceFlagsState(state: i32) -> u64;
    fn CGEventSourceKeyState(state: i32, key: u16) -> bool;
    fn CGEventSourceCreate(state: i32) -> CFTypeRef;
    fn CGEventCreateKeyboardEvent(source: CFTypeRef, key: u16, down: bool) -> CFTypeRef;
    fn CGEventSetIntegerValueField(event: CFTypeRef, field: u32, value: i64);
    fn CGEventGetIntegerValueField(event: CFTypeRef, field: u32) -> i64;
    fn CGEventSetFlags(event: CFTypeRef, flags: u64);
    fn CGEventPostToPid(pid: i32, event: CFTypeRef);
}

// An application can opt in on a single button. Its AXIdentifier changes
// only after handling the matching key-down AND key-up in this responder.
// The private tag correlates the receipt with this pair, not a user key.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) struct Pair {
    receipt: Receipt,
    tag: u64,
}

impl Pair {
    fn parse(id: &str) -> Option<Self> {
        let (token, hex) = id.rsplit_once('-')?;
        let receipt = Receipt::parse(token)?;
        let tag = u64::from_str_radix(hex, 16).ok()?;
        (hex == format!("{tag:016x}")
            && if receipt.initial() {
                tag == 0
            } else {
                tag >> 48 == 0x544b
            })
        .then_some(Self { receipt, tag })
    }

    pub(super) fn read(child: &Element, window: &Element) -> Option<Self> {
        let id = bounded_title(child.attribute(kAXIdentifierAttribute).ok()?)?;
        let marker = Self::parse(&id)?;
        if !child.flag(kAXFocusedAttribute)?
            || !plain(window.attribute(kAXDefaultButtonAttribute))?
            || !plain(window.attribute(kAXCancelButtonAttribute))?
        {
            return None;
        }
        Some(marker)
    }

    pub(super) fn next(self, key: Key) -> Option<Self> {
        let mut bytes = [0; 8];
        getrandom::fill(&mut bytes).ok()?;
        let tag = 0x544b_0000_0000_0000 | (u64::from_ne_bytes(bytes) >> 16);
        if tag == self.tag {
            return None;
        }
        Some(Self {
            receipt: self.receipt.next(key)?,
            tag,
        })
    }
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

fn unmodified(key: u16, first: bool) -> bool {
    // SAFETY: passive preflight and transient state only. Combined session
    // state ID is zero. Do not inspect unrelated keys or start an event tap.
    unsafe {
        CGPreflightPostEventAccess()
            && CGEventSourceFlagsState(0) & 0xffff0000 == 0
            && (!first || !CGEventSourceKeyState(0, key))
    }
}

fn pair<T>(
    down: T,
    up: T,
    ready: impl Fn(bool) -> bool,
    fresh: impl Fn() -> bool,
    send: impl Fn(&T),
    confirmed: impl FnOnce() -> bool,
) -> WriteOutcome {
    if !ready(true) || !fresh() {
        return WriteOutcome::Refused;
    }
    send(&down);
    if !ready(false) || !fresh() {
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
    expected: Pair,
    ready: impl Fn(bool) -> bool,
    fresh: impl Fn() -> bool,
    confirmed: impl FnOnce() -> bool,
) -> WriteOutcome {
    let key = code(key);
    if pid <= 1 || !fresh() || !unmodified(key, true) {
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
        let event = unsafe { CFType::wrap_under_create_rule(event) };
        let raw = event.as_CFTypeRef();
        // Public kCGEventSourceUserData. Never take this field from a client.
        const DATA: u32 = 42;
        unsafe {
            CGEventSetFlags(raw, 0);
            CGEventSetIntegerValueField(raw, DATA, expected.tag as i64);
            (CGEventGetIntegerValueField(raw, DATA) as u64 == expected.tag).then_some(event)
        }
    };
    let (Some(down), Some(up)) = (make(true), make(false)) else {
        return WriteOutcome::Refused;
    };
    pair(
        down,
        up,
        |first| ready(first) && unmodified(key, first),
        fresh,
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
    fn require_same_counter_key_and_event_tag() {
        let previous = Pair::parse("talos-key.receipt-0-none-0000000000000000").unwrap();
        let expected = previous.next(Key::Right).unwrap();
        assert!(expected != previous);
        assert!(
            expected
                == Pair::parse(&format!("talos-key.receipt-1-right-{:016x}", expected.tag))
                    .unwrap()
        );
        for mismatch in [
            format!("talos-key.receipt-1-left-{:016x}", expected.tag),
            format!("talos-key.receipt-2-right-{:016x}", expected.tag),
            format!("talos-key.receipt-1-right-{:016x}", expected.tag ^ 1),
        ] {
            assert!(Pair::parse(&mismatch) != Some(expected));
        }
        for bad in [
            "1-right-0000000000000000",
            "0-none-0000000000000001",
            "1-right-1",
            "1-right-000000000000000F",
            "0-none",
        ] {
            assert!(Pair::parse(&format!("talos-key.receipt-{bad}")).is_none());
        }
    }

    #[test]
    fn cancellation_during_either_post_preflight_prevents_that_half() {
        use std::cell::Cell;
        for expire_on_down in [true, false] {
            let sent = Cell::new(0);
            let live = Cell::new(true);
            let out = pair(
                1,
                2,
                |down| {
                    live.set(down != expire_on_down);
                    true
                },
                || live.get(),
                |_| sent.set(sent.get() + 1),
                || panic!("no receipt"),
            );
            assert_eq!(sent.get(), usize::from(!expire_on_down));
            assert!(matches!(
                (out, expire_on_down),
                (WriteOutcome::Refused, true) | (WriteOutcome::Indeterminate, false)
            ));
        }
    }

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
                || true,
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
