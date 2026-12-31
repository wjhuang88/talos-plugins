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

pub(super) use crate::domain::session::actions::pixels::scroll::Range;
impl Range {
    pub(super) async fn read(bus: &DesktopBus, node: &Node) -> Option<Self> {
        let value = bus.interface(&node.path, VALUE).await?;
        let mut range = Self {
            min: value.get_property("MinimumValue").await.ok()?,
            max: value.get_property("MaximumValue").await.ok()?,
            now: value.get_property("CurrentValue").await.ok()?,
            step: value.get_property("MinimumIncrement").await.ok()?,
        };
        // GTK 4 has no ARIA equivalent for MinimumIncrement and
        // always reports zero. Use one accessible unit, never a page.
        if range.step == 0. {
            range.step = 1.;
        }
        range.valid().then_some(range)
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
}
