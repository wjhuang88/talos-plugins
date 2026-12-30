//! Inventory lifetime and invalidation shared by the native desktop providers.
use super::{ExecutionControl, Failure, REFERENCE_LIFETIME, Uuid, Window, fresh};
use crate::semantic_binding::SemanticBinding;
#[cfg(any(test, not(target_os = "linux")))]
use crate::{ElementRef, ObservationRef, WriteOutcome};
use std::time::Instant;

type Snapshot<H> = SemanticBinding<(H, H)>;

pub(crate) trait Desktop: Sized {
    type Handle;
    /// Bind the selected process only. No desktop, UIA, AX or prompt at construction.
    fn bind(pid: u32) -> Option<Self>;
    fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<Self::Handle>>;
}

#[cfg(any(test, not(target_os = "linux")))]
pub(crate) trait LegacyDesktop: Desktop {
    fn observe(
        &self,
        handle: &Self::Handle,
        window: Window,
        expires: Instant,
        allowed: impl Fn() -> bool,
    ) -> Option<Snapshot<Self::Handle>>;
    fn replace(
        &self,
        binding: &mut Snapshot<Self::Handle>,
        target: ElementRef,
        text: &str,
        allowed: impl Fn() -> bool,
    ) -> WriteOutcome;
}

pub(super) struct Inventory<D: Desktop> {
    snapshot: Option<Snapshot<D::Handle>>,
    windows: Vec<(Window, D::Handle)>,
    expires: Instant,
    // Drop retained elements before the application releases its COM apartment.
    app: D,
}

impl<D: Desktop> Inventory<D> {
    #[cfg(any(
        test,
        all(target_os = "macos", feature = "macos-actions"),
        all(target_os = "windows", feature = "windows-actions"),
        all(target_os = "linux", feature = "linux-actions")
    ))]
    pub(super) fn bound(&self) -> &D {
        &self.app
    }

    pub(super) fn new(pid: u32) -> Option<Self> {
        Some(Self {
            snapshot: None,
            windows: Vec::new(),
            expires: Instant::now(),
            app: D::bind(pid)?,
        })
    }

    pub(super) fn windows(
        &mut self,
        session: Uuid,
        control: &ExecutionControl<'_>,
    ) -> Result<Vec<Window>, Failure> {
        self.snapshot = None;
        self.windows.clear();
        self.expires = Instant::now() + REFERENCE_LIFETIME;
        let live = || Instant::now() < self.expires && !control.stopped();
        if !live() {
            return Err(Failure::StaleTarget);
        }
        let handles = self.app.windows(live).ok_or(Failure::StaleTarget)?;
        if handles.len() > 165 || !live() {
            return Err(Failure::StaleTarget);
        }
        let mut windows = Vec::with_capacity(handles.len());
        for handle in handles {
            let reference = Window {
                session,
                window: fresh()?,
            };
            if windows.iter().any(|(w, _)| *w == reference) {
                return Err(Failure::StaleTarget);
            }
            windows.push((reference, handle));
        }
        self.windows = windows;
        Ok(self.windows.iter().map(|(window, _)| *window).collect())
    }

    #[cfg(any(
        test,
        all(target_os = "macos", feature = "macos-actions"),
        all(target_os = "windows", feature = "windows-actions"),
        all(target_os = "linux", feature = "linux-actions")
    ))]
    pub(super) fn resolve(&self, window: Window) -> Option<(&D, &D::Handle, Instant)> {
        let (_, handle) = self.windows.iter().find(|(w, _)| *w == window)?;
        (Instant::now() < self.expires).then_some((&self.app, handle, self.expires))
    }
}

#[cfg(any(test, not(target_os = "linux")))]
impl<D: LegacyDesktop> Inventory<D> {
    pub(super) fn observe(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<(ObservationRef, Vec<Uuid>), Failure> {
        self.snapshot = None;
        let (_, handle) = self
            .windows
            .iter()
            .find(|(w, _)| *w == window)
            .ok_or(Failure::StaleTarget)?;
        let live = || Instant::now() < self.expires && !control.stopped();
        if !live() {
            return Err(Failure::StaleTarget);
        }
        let snapshot = self
            .app
            .observe(handle, window, self.expires, live)
            .ok_or(Failure::StaleTarget)?;
        let receipt = snapshot.receipt();
        if !live() || !snapshot.is_live() || receipt.0.window != window {
            return Err(Failure::StaleTarget);
        }
        self.snapshot = Some(snapshot);
        Ok(receipt)
    }

    pub(super) fn replace(
        &mut self,
        target: ElementRef,
        text: &str,
        control: &ExecutionControl<'_>,
    ) -> Result<(), Failure> {
        let binding = self.snapshot.as_mut().ok_or(Failure::StaleTarget)?;
        let live = || Instant::now() < self.expires && !control.stopped();
        if !live() || !binding.is_live() {
            return Err(Failure::StaleTarget);
        }
        match self.app.replace(binding, target, text, live) {
            WriteOutcome::Completed if live() => Ok(()),
            WriteOutcome::Refused => Err(Failure::StaleTarget),
            _ => {
                self.snapshot = None;
                Err(Failure::Indeterminate)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{cell::Cell, sync::atomic::AtomicBool, time::Duration};

    struct Fake {
        writes: Cell<usize>,
        count: usize,
        uncertain: bool,
    }

    impl Desktop for Fake {
        type Handle = u32;
        fn bind(_: u32) -> Option<Self> {
            Some(Self {
                writes: Cell::default(),
                count: 2,
                uncertain: false,
            })
        }
        fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<u32>> {
            allowed().then(|| (0..self.count as u32).collect())
        }
    }

    impl LegacyDesktop for Fake {
        fn observe(
            &self,
            handle: &u32,
            window: Window,
            expires: Instant,
            allowed: impl Fn() -> bool,
        ) -> Option<Snapshot<u32>> {
            if !allowed() {
                return None;
            }
            SemanticBinding::new(
                ObservationRef {
                    window,
                    observation: fresh().ok()?,
                },
                expires,
                vec![(fresh().ok()?, (*handle, 3))],
            )
        }
        fn replace(
            &self,
            binding: &mut Snapshot<u32>,
            target: ElementRef,
            _: &str,
            allowed: impl Fn() -> bool,
        ) -> WriteOutcome {
            if binding.take(target).is_none() || !allowed() {
                return WriteOutcome::Refused;
            }
            self.writes.set(self.writes.get() + 1);
            if self.uncertain {
                WriteOutcome::Indeterminate
            } else {
                WriteOutcome::Completed
            }
        }
    }

    fn target(
        inventory: &mut Inventory<Fake>,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> ElementRef {
        let (observation, elements) = inventory.observe(window, control).ok().unwrap();
        ElementRef {
            observation,
            element: elements[0],
        }
    }

    #[test]
    fn relisting_and_observing_invalidate_native_references() {
        let control = ExecutionControl {
            cancelled: &AtomicBool::new(false),
            deadline: Instant::now() + Duration::from_secs(10),
        };
        let mut app = Inventory::<Fake>::new(42).unwrap();
        let session = fresh().ok().unwrap();
        let windows = app.windows(session, &control).ok().unwrap();
        let first = target(&mut app, windows[0], &control);
        let second = target(&mut app, windows[1], &control);
        assert!(app.replace(first, "old", &control).is_err());
        let next = app.windows(session, &control).ok().unwrap();
        assert_ne!(windows, next);
        assert!(app.replace(second, "stale", &control).is_err());
        assert!(app.observe(windows[0], &control).is_err());
        let current = target(&mut app, next[0], &control);
        assert!(app.replace(current, "once", &control).is_ok());
        assert!(app.replace(current, "twice", &control).is_err());
        let uncertain = target(&mut app, next[0], &control);
        app.app.uncertain = true;
        assert!(matches!(
            app.replace(uncertain, "lost", &control),
            Err(Failure::Indeterminate)
        ));
        assert!(app.snapshot.is_none());
        assert_eq!(app.app.writes.get(), 2);
    }

    #[test]
    fn expiry_cancellation_and_oversize_fail_closed() {
        let control = ExecutionControl {
            cancelled: &AtomicBool::new(false),
            deadline: Instant::now() + Duration::from_secs(10),
        };
        let mut app = Inventory::<Fake>::new(42).unwrap();
        let session = fresh().ok().unwrap();
        let window = app.windows(session, &control).ok().unwrap()[0];
        let field = target(&mut app, window, &control);
        let stopped = ExecutionControl {
            cancelled: &AtomicBool::new(true),
            deadline: control.deadline,
        };
        assert!(app.replace(field, "cancelled", &stopped).is_err());
        app.expires = Instant::now();
        assert!(app.replace(field, "expired", &control).is_err());
        assert!(app.observe(window, &control).is_err());
        app.app.count = 166;
        assert!(app.windows(session, &control).is_err());
        assert!(app.windows.is_empty());
        assert_eq!(app.app.writes.get(), 0);
    }
}
