//! Keep the last broad window query before the final control comparison.
//! The provider can change the selected control or a sibling during either
//! traversal. This is a bounded sample, not an atomic AX snapshot.
use crate::WriteOutcome;

pub(super) fn dispatch<T: PartialEq>(
    approved: &[T],
    current: impl Fn() -> bool,
    project: impl FnOnce() -> Option<Vec<T>>,
    selected: impl FnOnce() -> bool,
    fresh: impl Fn() -> bool,
    send: impl FnOnce() -> WriteOutcome,
) -> WriteOutcome {
    if !fresh()
        || !current()
        || !fresh()
        || project().as_deref() != Some(approved)
        || !fresh()
        || !selected()
        || !fresh()
    {
        return WriteOutcome::Refused;
    }
    match send() {
        WriteOutcome::Completed if !current() => WriteOutcome::Indeterminate,
        other => other,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[derive(Copy, Clone, PartialEq)]
    struct Controls {
        target: &'static str,
        neighbor: &'static str,
        writable: bool,
    }

    const APPROVED: Controls = Controls {
        target: "待办",
        neighbor: "Other",
        writable: true,
    };

    #[test]
    fn changes_during_window_query_refuse_before_either_setter() {
        for changed in [
            Controls {
                target: "Changed",
                ..APPROVED
            },
            Controls {
                neighbor: "待办",
                ..APPROVED
            },
            Controls {
                writable: false,
                ..APPROVED
            },
        ] {
            let observed = Cell::new(APPROVED);
            let calls = Cell::new(0);
            let result = dispatch(
                &[APPROVED],
                || {
                    // Focus and window stay the same while the provider changes.
                    observed.set(changed);
                    true
                },
                || Some(vec![observed.get()]),
                // Even if the selected control alone still matches.
                || true,
                || true,
                || {
                    calls.set(calls.get() + 1);
                    WriteOutcome::Completed
                },
            );
            assert!(matches!(result, WriteOutcome::Refused));
            assert_eq!(calls.get(), 0);
        }
    }

    #[test]
    fn check_the_selected_control_and_deadline_after_projection() {
        for expire in [false, true] {
            let live = Cell::new(true);
            let result = dispatch(
                &[APPROVED],
                || true,
                || Some(vec![APPROVED]),
                || {
                    live.set(!expire);
                    expire
                },
                || live.get(),
                || panic!("attempted a stale effect"),
            );
            assert!(matches!(result, WriteOutcome::Refused));
        }
    }

    #[test]
    fn after_dispatch_a_changed_window_is_uncertain_without_replay() {
        for changed in [false, true] {
            let attempts = Cell::new(0);
            let result = dispatch(
                &[APPROVED],
                || attempts.get() == 0 || !changed,
                || Some(vec![APPROVED]),
                || true,
                || true,
                || {
                    attempts.set(attempts.get() + 1);
                    WriteOutcome::Completed
                },
            );
            assert_eq!(attempts.get(), 1);
            assert!(matches!(
                (changed, result),
                (false, WriteOutcome::Completed) | (true, WriteOutcome::Indeterminate)
            ));
        }
    }
}
