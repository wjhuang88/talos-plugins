use super::{DesktopBus, run, sway};
use crate::x11::buttons::{self, display};
use std::{sync::atomic::AtomicBool, time::Instant};

pub(super) enum Source {
    X11(u16, Box<buttons::Source>),
    Wayland(Box<sway::Source>),
}

impl Source {
    pub(super) fn offered() -> bool {
        display().is_some() || sway::Endpoints::offered().is_some()
    }

    pub(super) fn bind(
        bus: &DesktopBus,
        runtime: &tokio::runtime::Runtime,
        pid: u32,
        end: Instant,
    ) -> Option<Self> {
        if bus.login.wayland() {
            return Some(Self::Wayland(Box::new(sway::Source::bind(
                bus, runtime, pid, end,
            )?)));
        }
        let number = run(runtime, end, bus.login.display(&bus.system))?;
        Some(Self::X11(
            number,
            Box::new(buttons::Source::bind(number, pid, end)?),
        ))
    }

    pub(super) fn size(&self) -> (u32, u32) {
        match self {
            Self::X11(_, s) => s.size(),
            Self::Wayland(s) => s.size(),
        }
    }

    pub(super) async fn matches(&self, bus: &DesktopBus) -> Option<()> {
        match self {
            Self::X11(number, _) => {
                (bus.login.display(&bus.system).await? == *number).then_some(())
            }
            Self::Wayland(s) => s.matches(bus).await,
        }
    }

    pub(super) fn current(&self, end: Instant) -> bool {
        match self {
            Self::X11(_, s) => s.current(end),
            Self::Wayland(s) => s.current(end),
        }
    }
    // Only before the last async login1 barrier. A later Sway transition
    // will invalidate the subscribed socket without another blocking read.
    pub(super) fn before_disclosure(&self, end: Instant) -> bool {
        match self {
            Self::X11(_, s) => s.quiet(),
            Self::Wayland(s) => s.current(end),
        }
    }

    pub(super) fn quiet(&self) -> bool {
        match self {
            Self::X11(_, s) => s.quiet(),
            Self::Wayland(s) => s.quiet(),
        }
    }
    pub(super) fn capture(
        &self,
        end: Instant,
        cancelled: &AtomicBool,
        approved: impl Fn() -> bool,
        interactive: impl Fn(Instant) -> bool,
    ) -> Option<Vec<u8>> {
        match self {
            Self::X11(_, s) => s.capture(end, cancelled, approved, interactive),
            Self::Wayland(s) => s.capture(end, cancelled, approved, interactive),
        }
    }
}
