//! One retained, checked recipient and a bounded final dispatch sample.
use super::*;
use crate::domain::session::actions::input::Key;
use widget::{Kind, Widget};

impl Layout {
    fn select(&self, gesture: Gesture<'_>) -> Option<(usize, Option<(f32, f32)>)> {
        match gesture {
            Gesture::Click(x, y) | Gesture::Scroll(x, y, ..) => {
                let i = self.mask.target(x, y)?;
                let scale = self.surface.scale as f32;
                let x = self.surface.x as f32 + (x as f32 + 0.5) / scale;
                let y = self.surface.y as f32 + (y as f32 + 0.5) / scale;
                Some((i, Some((x, y))))
            }
            Gesture::Insert(_) | Gesture::Press(_) => Some((
                self.controls
                    .iter()
                    .position(|c| c.handle.element == c.handle.window.focused)?,
                None,
            )),
        }
    }

    fn key_sample(&self, other: &Self, index: usize, expected: keys::Pair) -> Option<bool> {
        if self.surface != other.surface
            || self.parent != other.parent
            || self.mask != other.mask
            || self.controls.len() != other.controls.len()
            || self.controls[index].handle != other.controls[index].handle
            || self.controls[index].kind != other.controls[index].kind
            || self
                .controls
                .iter()
                .zip(&other.controls)
                .enumerate()
                .any(|(i, (a, b))| i != index && a != b)
        {
            return None;
        }
        let receipt = other.controls[index].keys?;
        if receipt == expected {
            Some(true)
        } else if Some(receipt) == self.controls[index].keys {
            Some(false)
        } else {
            None
        }
    }

    pub(in super::super) fn deliver(
        &self,
        app: &Application,
        state: &State,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        let Some((index, point)) = self.select(gesture) else {
            return WriteOutcome::Refused;
        };
        let widget = &self.controls[index];
        let element = &widget.handle.element;
        let start = Instant::now();
        let fresh = || live() && start.elapsed() < Duration::from_millis(250);
        let hit = || {
            point.is_none_or(|(x, y)| {
                app.root.as_ref().and_then(|root| root.hit(x, y)).as_ref() == Some(element)
            })
        };
        let ready = |initial: bool| {
            permit_press(
                || {
                    if !live() || (initial && !fresh()) || !hit() {
                        return false;
                    }
                    if !initial {
                        return true;
                    }
                    Widget::read(app, state, element, fresh).as_ref() == Some(widget)
                        && fresh()
                        && hit()
                        && leaf(element) == Some(true)
                },
                &current,
                || self.surface.checked() == Some(self.surface),
                || {
                    app.root
                        .as_ref()
                        .and_then(|root| root.flag(kAXFrontmostAttribute))
                        == Some(true)
                        && app.active()
                        && profile()
                },
                || live() && (!initial || fresh()),
            )
        };
        if !fresh() || !app.current_layout(state, self, &current) || !fresh() || !hit() {
            return WriteOutcome::Refused;
        }
        let before = std::cell::Cell::new(true);
        let write = |name, value, expected: Kind| {
            let status = values::set(element, name, value, || ready(true));
            if !matches!(status, WriteOutcome::Completed) {
                return status;
            }
            if ready(false)
                && Self::read(app, state, &current).is_some_and(|after| {
                    self.surface == after.surface
                        && self.parent == after.parent
                        && self.mask == after.mask
                        && self.controls.len() == after.controls.len()
                        && self.controls.iter().zip(&after.controls).enumerate().all(
                            |(i, (a, b))| {
                                if i == index {
                                    a.handle == b.handle && a.keys == b.keys && b.kind == expected
                                } else {
                                    a == b
                                }
                            },
                        )
                })
                && ready(false)
            {
                WriteOutcome::Completed
            } else {
                WriteOutcome::Indeterminate
            }
        };
        match (&widget.kind, gesture) {
            (Kind::Control(Role::Button(_), _), Gesture::Click(..)) => {
                element.press(|| ready(before.replace(false)))
            }
            (Kind::Control(Role::Edit, Some(cursor)), Gesture::Insert(text)) => {
                let Some(after) = cursor.after(text) else {
                    return WriteOutcome::Refused;
                };
                write(
                    kAXSelectedTextAttribute,
                    CFString::new(text).as_CFType(),
                    Kind::Control(Role::Edit, Some(after)),
                )
            }
            (Kind::Scrollbar(range), Gesture::Scroll(_, _, h, v)) => {
                let Some(after) = range.after(h, v) else {
                    return WriteOutcome::Refused;
                };
                write(kAXValueAttribute, after.value(), Kind::Scrollbar(after))
            }
            (Kind::Control(Role::Button(_), None), Gesture::Press(key)) => {
                let Some(expected) = widget.keys.and_then(|r| r.next(key)) else {
                    return WriteOutcome::Refused;
                };
                let sample = || {
                    if !ready(false) {
                        return None;
                    }
                    let after = Self::read(app, state, &current)?;
                    self.key_sample(&after, index, expected)
                };
                post(app.process.pid, key, expected, ready, fresh, sample)
            }
            _ => WriteOutcome::Refused,
        }
    }
}

fn post(
    pid: i32,
    key: Key,
    expected: keys::Pair,
    ready: impl Fn(bool) -> bool,
    fresh: impl Fn() -> bool,
    sample: impl Fn() -> Option<bool>,
) -> WriteOutcome {
    keys::press(
        pid,
        key,
        expected,
        |down| {
            // Require the entire projection and old receipt between halves.
            // A receipt on key-down alone is an uncertain effect.
            (down || (fresh() && sample() == Some(false))) && ready(true)
        },
        &fresh,
        || {
            let end = Instant::now() + Duration::from_millis(100);
            confirmed(&sample, || {
                Instant::now() < end && ready(false) && Instant::now() < end
            })
        },
    )
}

fn confirmed(sample: impl Fn() -> Option<bool>, live: impl Fn() -> bool) -> bool {
    // Only retry read-only checks of an unchanged receipt. A delayed
    // response, changed target, or mismatched tag ends the wait.
    while live() {
        match sample() {
            Some(true) => return live(),
            Some(false) => std::thread::sleep(Duration::from_millis(5)),
            None => return false,
        }
    }
    false
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn no_receipt_after_expiry_or_inconsistent_sample() {
        let live = Cell::new(true);
        assert!(!confirmed(
            || {
                live.set(false);
                Some(true)
            },
            || live.get()
        ));
        let attempts = Cell::new(0);
        assert!(!confirmed(
            || {
                attempts.set(attempts.get() + 1);
                None
            },
            || true
        ));
        assert_eq!(attempts.get(), 1);
        assert!(confirmed(|| Some(true), || true));
    }
}
