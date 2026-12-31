//! Local application receipts. They never enter a wire response or a log.
use super::input::Key;

const KEYS: [Key; 8] = [
    Key::Enter,
    Key::Escape,
    Key::Tab,
    Key::Backspace,
    Key::Left,
    Key::Right,
    Key::Up,
    Key::Down,
];

impl Key {
    pub(crate) fn name(self) -> &'static str {
        match self {
            Key::Enter => "enter",
            Key::Escape => "escape",
            Key::Tab => "tab",
            Key::Backspace => "backspace",
            Key::Left => "left",
            Key::Right => "right",
            Key::Up => "up",
            Key::Down => "down",
        }
    }

    pub(crate) fn named(token: &str) -> Option<Self> {
        KEYS.into_iter().find(|&k| k.name() == token)
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Receipt {
    sequence: u32,
    key: Option<Key>,
}

impl Receipt {
    pub(crate) fn parse(raw: &str) -> Option<Self> {
        let (sequence, name) = raw.strip_prefix("talos-key.receipt-")?.split_once('-')?;
        let n = sequence.parse::<u32>().ok()?;
        if n.to_string() != sequence {
            return None;
        }
        let key = match (n, name) {
            (0, "none") => None,
            (0, _) => return None,
            _ => Some(Key::named(name)?),
        };
        Some(Self { sequence: n, key })
    }

    pub(crate) fn next(self, key: Key) -> Option<Self> {
        Some(Self {
            sequence: self.sequence.checked_add(1)?,
            key: Some(key),
        })
    }

    #[cfg(all(target_os = "macos", feature = "macos-visual"))]
    pub(crate) fn initial(self) -> bool {
        self.sequence == 0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn receipts_are_one_based_exact_and_never_wrap() {
        let marker = |s: &str| Receipt::parse(&format!("talos-key.receipt-{s}"));
        let zero = marker("0-none").unwrap();
        for k in KEYS {
            let first = marker(&format!("1-{}", k.name())).unwrap();
            assert!(zero.next(k) == Some(first));
            assert!(first.next(k) != Some(first));
        }
        for bad in [
            "+0-none",
            "00-none",
            "1-none",
            "0-enter",
            "-1-up",
            "4294967296-left",
            "3-home",
            "1-right-extra",
            "1-Left",
        ] {
            assert!(marker(bad).is_none());
        }
        assert!(marker("4294967295-up").unwrap().next(Key::Left).is_none());
    }
}
