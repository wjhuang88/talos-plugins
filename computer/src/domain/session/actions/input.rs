//! One bounded gesture on one consumed visual observation. No desktop coordinates,
//! arbitrary messages, key states, clipboard transfers or provider fallback.
use super::{
    ExecutionControl, Failure, ObservationRef, Provider, STALE, Session, Value, WriteOutcome,
    check, json, visual::Extent,
};
use serde::{Deserialize, Serialize};
use std::time::Instant;

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "snake_case", deny_unknown_fields)]
pub(super) enum Target {
    Pixel {
        observation: ObservationRef,
        x: u32,
        y: u32,
    },
}

#[derive(Clone, Copy, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Key {
    Enter,
    Escape,
    Tab,
    Backspace,
    Left,
    Right,
    Up,
    Down,
}

#[derive(Clone, Copy)]
pub(crate) enum Gesture<'a> {
    Click(u32, u32),
    Scroll(u32, u32, i16, i16),
    Insert(&'a str),
    Press(Key),
}

impl Gesture<'_> {
    pub(super) fn valid(self, extent: Extent) -> bool {
        let inside = |x, y| x < extent.width && y < extent.height;
        match self {
            Self::Click(x, y) => inside(x, y),
            Self::Scroll(x, y, h, v) => inside(x, y)
                && (h == 0) != (v == 0)
                && (-3..=3).contains(&h) && (-3..=3).contains(&v),
            Self::Insert(text) => (1..=4096).contains(&text.len())
                && !text.chars().any(|c| c.is_control() || matches!(c,
                '\u{061c}' | '\u{200e}' | '\u{200f}' | '\u{2028}'..='\u{202e}' | '\u{2066}'..='\u{2069}')),
            Self::Press(Key::Enter | Key::Escape | Key::Tab | Key::Backspace | Key::Left | Key::Right | Key::Up | Key::Down) => true,
        }
    }
}

impl<D: Provider> Session<D> {
    pub(super) fn input(
        &mut self,
        id: ObservationRef,
        gesture: Gesture<'_>,
        control: &ExecutionControl<'_>,
    ) -> Result<Value, Failure> {
        if !self.images || !self.inputs.allows(gesture) {
            return Err(Failure::Unsupported);
        }
        let binding = self.visual.take().ok_or(STALE)?;
        check(binding.reference == id && gesture.valid(binding.extent))?;
        let (app, parent, _) = self.inventory.resolve(id.window).ok_or(STALE)?;
        app.begin(control.deadline.min(binding.expires));
        let live = || !control.stopped() && Instant::now() < binding.expires;
        let current = || live() && app.state(parent).as_ref() == Some(&binding.state) && live();
        check(
            current() && app.current_layout(&binding.state, &binding.layout, current) && current(),
        )?;
        match app.deliver(&binding.state, &binding.layout, gesture, current, live) {
            WriteOutcome::Completed if current() => Ok(json!({"completed":{}})),
            WriteOutcome::Refused => Err(STALE),
            _ => Err(Failure::Indeterminate),
        }
    }
}
