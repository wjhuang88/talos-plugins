//! A window-sized AT-SPI button panel and one dedicated X11 event queue.
//! Input always targets the retained unique bus owner and button path.
use super::{Application, Child, Control, DesktopBus, Node, WriteOutcome, run, tree};
use crate::{
    domain::session::actions::{
        input::Gesture,
        pixels::Buttons,
        visual::{Capture, Inputs},
    },
    x11::buttons::{Source, display},
};
use std::{
    cell::Cell,
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};

pub(crate) struct Layout {
    screen: Source,
    display: u16,
    buttons: Buttons,
    controls: Vec<Control<Child>>,
}

pub(super) fn profile() -> Option<Inputs> {
    display()?;
    Some(Inputs {
        click: true,
        ..Inputs::default()
    })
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
        let display = run(runtime, end, bus.login.display(&bus.system))?;
        let screen = Source::bind(display, app.process.pid, end)?;
        current().then_some(())?;
        let controls = run(runtime, end, bus.buttons(window, &|| Instant::now() < end))?;
        let size = window.size()?;
        let (w, h) = screen.size();
        let scale = w.checked_div(size.0)?;
        let buttons = Buttons::new(size, scale, &controls, |child| child.node.bounds())?;
        if (buttons.extent.width, buttons.extent.height) != (w, h)
            || !screen.current(end)
            || !current()
        {
            return None;
        }
        Some(Self {
            screen,
            display,
            buttons,
            controls,
        })
    }

    async fn matches(
        &self,
        bus: &DesktopBus,
        window: &Node,
        live: &impl Fn() -> bool,
    ) -> Option<()> {
        let display = bus.login.display(&bus.system).await?;
        (display == self.display
            && bus.buttons(window, live).await? == self.controls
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

    // Run this async barrier *after* any synchronous round trip to X.
    // On this current-thread runtime the lock stream cannot advance
    // while the X server is stalled.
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
        run(runtime, last, async {
            Self::interactive(bus, app).await.then_some(())
        })
        .is_some()
            && self.screen.quiet()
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
                // buttons before the final event and deadline checks.
                self.matches(bus, window, &|| Instant::now() < last).await?;
                (bus.watch.unchanged() && app.process.live()).then_some(())
            })
            .is_some()
        };
        let rgba = self
            .screen
            .capture(end, cancelled, authorized, interactive)?;
        current().then_some(())?;
        self.buttons.capture(&rgba)
    }

    pub(super) fn click(
        &self,
        app: &Application,
        window: &Node,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        let (Some(runtime), Some(bus), Gesture::Click(x, y)) = (&app.runtime, &app.bus, gesture)
        else {
            return WriteOutcome::Refused;
        };
        let Some(index) = self.buttons.target(x, y) else {
            return WriteOutcome::Refused;
        };
        let child = &self.controls[index].handle;
        let scale = self.buttons.extent.scale_milli / 1000;
        let end = app.deadline.get();
        let sent = Cell::new(false);
        if !current() {
            return WriteOutcome::Refused;
        }
        let result = run(runtime, end, async {
            let target = bus.interface(&child.node.path, tree::ACTION).await?;
            bus.check(&app.process, &live).await?;
            let last = end.min(Instant::now() + Duration::from_millis(250));
            let fresh = || live() && Instant::now() < last;
            self.matches(bus, window, &fresh).await?;
            bus.hit(child, (x / scale) as i32, (y / scale) as i32)
                .await?;
            if !bus.login.interactive(&bus.system).await
                || !fresh()
                || !self.screen.current(last)
                || !fresh()
                || !Self::interactive(bus, app).await
            {
                return None;
            }
            self.matches(bus, window, &fresh).await?;
            bus.hit(child, (x / scale) as i32, (y / scale) as i32)
                .await?;
            if !bus.watch.unchanged() || !app.process.live() || !self.screen.quiet() || !fresh() {
                return None;
            }
            sent.set(true);
            let ok: bool = target.call("DoAction", &(0i32,)).await.ok()?;
            ok.then_some(())?;
            bus.check(&app.process, &live).await?;
            (live() && self.screen.current(end) && live()).then_some(())
        });
        match (sent.get(), result) {
            (false, _) => WriteOutcome::Refused,
            (true, Some(())) if live() => WriteOutcome::Completed,
            _ => WriteOutcome::Indeterminate,
        }
    }
}
