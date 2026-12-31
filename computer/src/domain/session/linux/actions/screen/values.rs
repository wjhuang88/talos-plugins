//! Numeric metadata only. Neither the textbox value nor selected text is read.
use super::{DesktopBus, Node};

pub(super) const VALUE: &str = "org.a11y.atspi.Value";

#[derive(PartialEq, Eq, Clone, Copy)]
pub(super) struct Cursor {
    pub(super) position: i32,
    count: i32,
    selections: i32,
}

impl Cursor {
    pub(super) async fn read(bus: &DesktopBus, node: &Node) -> Option<Self> {
        let text = bus.interface(&node.path, "org.a11y.atspi.Text").await?;
        let position = text.get_property("CaretOffset").await.ok()?;
        let count = text.get_property("CharacterCount").await.ok()?;
        let selections = text.call("GetNSelections", &()).await.ok()?;
        ((0..=count).contains(&position) && (0..=1).contains(&selections)).then_some(Self {
            position,
            count,
            selections,
        })
    }

    pub(super) fn collapsed(self) -> bool {
        self.selections == 0
    }

    pub(super) fn after(self, text: &str) -> Option<Self> {
        self.collapsed().then_some(())?;
        let length = i32::try_from(text.chars().count()).ok()?;
        Some(Self {
            position: self.position.checked_add(length)?,
            count: self.count.checked_add(length)?,
            selections: 0,
        })
    }
}

#[derive(Clone, Copy, PartialEq)]
pub(super) struct Range {
    min: f64,
    max: f64,
    pub(super) now: f64,
    step: f64,
}

impl Range {
    pub(super) async fn read(bus: &DesktopBus, node: &Node) -> Option<Self> {
        let value = bus.interface(&node.path, VALUE).await?;
        let range = Self {
            min: value.get_property("MinimumValue").await.ok()?,
            max: value.get_property("MaximumValue").await.ok()?,
            now: value.get_property("CurrentValue").await.ok()?,
            step: value.get_property("MinimumIncrement").await.ok()?,
        };
        range.valid().then_some(range)
    }

    fn valid(self) -> bool {
        [self.min, self.max, self.now, self.step]
            .into_iter()
            .all(f64::is_finite)
            && self.min < self.max
            && self.min <= self.now
            && self.now <= self.max
            && self.step >= 0.
    }

    pub(super) fn after(self, horizontal: bool, h: i16, v: i16) -> Option<Self> {
        // Positive wheel units mean right or up, as on the Windows path.
        let delta = match (horizontal, h, v) {
            (true, -3..=-1 | 1..=3, 0) => h,
            (false, 0, -3..=-1 | 1..=3) => -v,
            _ => return None,
        };
        // GTK 4 reports zero for MinimumIncrement. Use one accessible
        // unit in that case, never a page jump or a second attempt.
        let step = if self.step == 0. { 1. } else { self.step };
        let now = self.now + f64::from(delta) * step;
        let next = Self { now, ..self };
        (self.valid() && next.valid() && now != self.now).then_some(next)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn gtk_insert_uses_code_points_for_caret_only() {
        let cur = Cursor {
            position: 1,
            count: 2,
            selections: 0,
        };
        let after = cur.after("甲🦀").unwrap();
        assert_eq!((after.position, after.count), (3, 4));
        assert!(
            Cursor {
                selections: 1,
                ..cur
            }
            .after("a")
            .is_none()
        );
        assert!(
            Cursor {
                count: i32::MAX,
                ..cur
            }
            .after("a")
            .is_none()
        );
    }
    #[test]
    fn axis_sign_units_and_range_are_not_guessed() {
        let r = Range {
            min: 0.,
            max: 6.,
            now: 4.,
            step: 0.,
        };
        assert_eq!(r.after(true, 1, 0).unwrap().now, 5.);
        assert_eq!(r.after(false, 0, 2).unwrap().now, 2.);
        assert_eq!(
            Range { step: 0.5, ..r }.after(false, 0, -3).unwrap().now,
            5.5
        );
        for (h, v) in [(0, 0), (1, 0), (1, 1), (0, -3), (0, 4), (0, i16::MIN)] {
            assert!(r.after(false, h, v).is_none());
        }
        for step in [f64::NAN, f64::INFINITY, -1., f64::MIN_POSITIVE] {
            assert!(Range { step, ..r }.after(true, 1, 0).is_none());
        }
    }
}
