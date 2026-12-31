//! A window-sized AT-SPI panel and one dedicated native surface.
//! Input stays on the retained unique bus owner and widget paths.
mod keys;
mod values;
mod widget;
use widget::Widget;
mod source;
mod sway;
use super::{Application, DesktopBus, Node, WriteOutcome, run, tree};
use crate::domain::session::actions::{input::Gesture, pixels::Mask, visual::Capture};
use source::Source;
use std::{
    cell::Cell,
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};

pub(crate) struct Layout {
    screen: Source,
    mask: Mask,
    controls: Vec<Widget>,
}

pub(super) fn profile() -> bool {
    Source::offered()
}

impl Layout {
    pub(super) fn new(
        app: &Application,
        window: &Node,
        current: impl Fn() -> bool,
    ) -> Option<Self> {
        let bus = app.bus.as_ref()?;
        let runtime = app.runtime.as_ref()?;
        let end = app.deadline.get();
        current().then_some(())?;
        let screen = Source::bind(bus, runtime, app.process.pid, end)?;
        current().then_some(())?;
        let controls = run(
            runtime,
            end,
            Widget::read(bus, window, &|| Instant::now() < end),
        )?;
        let size = window.size()?;
        let (w, h) = screen.size();
        let scale = w.checked_div(size.0)?;
        let mask = Mask::from_regions(size, scale, controls.iter().map(Widget::region))?;
        if (mask.extent.width, mask.extent.height) != (w, h) || !screen.current(end) || !current() {
            return None;
        }
        Some(Self {
            screen,
            mask,
            controls,
        })
    }

    async fn matches(
        &self,
        bus: &DesktopBus,
        window: &Node,
        live: &impl Fn() -> bool,
    ) -> Option<()> {
        self.screen.matches(bus).await?;
        (Widget::read(bus, window, live).await? == self.controls
            && bus.frame().await? == *window
            && live())
        .then_some(())
    }

    pub(super) fn current(
        &self,
        app: &Application,
        window: &Node,
        current: impl Fn() -> bool,
    ) -> bool {
        let (Some(runtime), Some(bus)) = (&app.runtime, &app.bus) else {
            return false;
        };
        let end = app.deadline.get();
        current()
            && run(
                runtime,
                end,
                self.matches(bus, window, &|| Instant::now() < end),
            )
            .is_some()
            && self.screen.current(end)
            && current()
    }

    // The current-thread runtime cannot receive lock signals during a
    // synchronous X11 or Sway query. Keep the async login1 barrier last.
    // Then inspect event sockets without waiting for any further reply.
    async fn interactive(bus: &DesktopBus, app: &Application) -> bool {
        bus.login.interactive(&bus.system).await && bus.watch.unchanged() && app.process.live()
    }

    pub(super) fn disclose(&self, app: &Application) -> bool {
        let (Some(runtime), Some(bus)) = (&app.runtime, &app.bus) else {
            return false;
        };
        let last = app
            .deadline
            .get()
            .min(Instant::now() + Duration::from_millis(250));
        self.screen.before_disclosure(last)
            && run(runtime, last, async {
                Self::interactive(bus, app).await.then_some(())
            })
            .is_some()
            && self.screen.quiet()
            && bus.watch.unchanged()
            && app.process.live()
            && Instant::now() < last
    }

    pub(super) fn capture(
        &self,
        app: &Application,
        window: &Node,
        current: impl Fn() -> bool,
        cancelled: &AtomicBool,
    ) -> Option<Capture> {
        let end = app.deadline.get();
        // The X11 watchdog covers AT-SPI revalidation too. Avoid re-entering
        // the connection from the authorization callback.
        let bus = app.bus.as_ref()?;
        let runtime = app.runtime.as_ref()?;
        let authorized = || {
            current()
                && run(
                    runtime,
                    end,
                    self.matches(bus, window, &|| Instant::now() < end),
                )
                .is_some()
                && current()
        };
        let interactive = |last| {
            run(runtime, last, async {
                Self::interactive(bus, app).await.then_some(())?;
                // The login reply can itself be delayed. Recheck the
                // widgets before the final event and deadline checks.
                self.matches(bus, window, &|| Instant::now() < last).await?;
                (bus.watch.unchanged() && app.process.live()).then_some(())
            })
            .is_some()
        };
        let rgba = self
            .screen
            .capture(end, cancelled, authorized, interactive)?;
        current().then_some(())?;
        self.mask.capture(&rgba)
    }

    pub(super) fn deliver(
        &self,
        app: &Application,
        window: &Node,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        let (Some(runtime), Some(bus)) = (&app.runtime, &app.bus) else {
            return WriteOutcome::Refused;
        };
        let scale = self.mask.extent.scale_milli / 1000;
        let (index, point) = match gesture {
            Gesture::Click(x, y) | Gesture::Scroll(x, y, _, _) => (
                self.mask.target(x, y),
                Some(((x / scale) as i32, (y / scale) as i32)),
            ),
            Gesture::Insert(_) | Gesture::Press(_) => (
                self.controls
                    .iter()
                    .position(|w| w.item.handle.node.focused()),
                None,
            ),
        };
        let Some(widget) = index.and_then(|i| self.controls.get(i)) else {
            return WriteOutcome::Refused;
        };
        let end = app.deadline.get();
        let sent = Cell::new(false);
        if !current() {
            return WriteOutcome::Refused;
        }
        let result = run(runtime, end, async {
            let (target, delivery) = widget.prepare(bus, gesture).await?;
            bus.check(&app.process, &live).await?;
            let last = end.min(Instant::now() + Duration::from_millis(250));
            let fresh = || live() && Instant::now() < last;
            self.matches(bus, window, &fresh).await?;
            if let Some((x, y)) = point {
                bus.hit(&widget.item.handle, x, y).await?;
            }
            if !bus.login.interactive(&bus.system).await
                || !fresh()
                || !self.screen.current(last)
                || !fresh()
                || !Self::interactive(bus, app).await
            {
                return None;
            }
            self.matches(bus, window, &fresh).await?;
            if let Some((x, y)) = point {
                bus.hit(&widget.item.handle, x, y).await?;
            }
            let index = delivery.index(&target).await?;
            if !fresh()
                || !bus.watch.unchanged()
                || !app.process.live()
                || !self.screen.quiet()
                || !fresh()
            {
                return None;
            }
            sent.set(true);
            delivery.send(&target, index).await?;
            bus.check(&app.process, &live).await?;
            delivery.verify(bus, window, &widget.item).await?;
            Self::interactive(bus, app).await.then_some(())?;
            (live() && self.screen.current(end) && live()).then_some(())
        });
        match (sent.get(), result) {
            (false, _) => WriteOutcome::Refused,
            (true, Some(())) if live() => WriteOutcome::Completed,
            _ => WriteOutcome::Indeterminate,
        }
    }
}
