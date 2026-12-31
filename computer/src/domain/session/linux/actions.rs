//! Semantic actions on a single authorized AT-SPI connection. Do not open
//! a bus, probe a window or start a runtime for negotiation alone.
mod authority;
#[cfg(feature = "linux-visual")]
mod screen;
mod tree;
use super::{
    super::{
        actions::{Control, Intent, Provider, Role},
        native::Desktop,
    },
    connect,
};
#[cfg(feature = "linux-visual")]
use crate::domain::session::actions::{input::Gesture, visual::Capture};
use crate::{WriteOutcome, atspi::inventory::registered_owner};
use authority::{Login, Process, Watch};
use std::{cell::Cell, time::Instant};
use tokio::{runtime::Runtime, time::timeout_at};
use tree::{Child, Node};
use zbus::{Connection, connection::Builder, names::OwnedUniqueName};

struct DesktopBus {
    atspi: Connection,
    owner: OwnedUniqueName,
    system: Connection,
    login: Login,
    watch: Watch,
}

impl DesktopBus {
    async fn open(process: &Process, live: &impl Fn() -> bool) -> Option<Self> {
        // Do not use DBUS_SYSTEM_BUS_ADDRESS from the caller.
        let system = Builder::address("unix:path=/run/dbus/system_bus_socket")
            .ok()?
            .build()
            .await
            .ok()?;
        let login = Login::inspect(&system, process).await?;
        live().then_some(())?;
        let watch = Watch::arm(&system, &login).await?;
        let atspi = connect().await?;
        let owner = registered_owner(&atspi, process.pid, live).await?;
        Some(Self {
            atspi,
            owner,
            system,
            login,
            watch,
        })
    }

    async fn check(&self, process: &Process, live: &impl Fn() -> bool) -> Option<()> {
        live().then_some(())?;
        let login = Login::inspect(&self.system, process).await?;
        if self.login != login || !live() {
            return None;
        }
        let owner = registered_owner(&self.atspi, process.pid, live).await?;
        (self.owner == owner && self.watch.unchanged() && process.live() && live()).then_some(())
    }
}

pub(crate) struct Application {
    process: Process,
    bus: Option<DesktopBus>,
    runtime: Option<Runtime>,
    deadline: Cell<Instant>,
}

impl Drop for Application {
    fn drop(&mut self) {
        if let Some(runtime) = self.runtime.take() {
            // Dropping a zbus match stream queues deregistration on Tokio.
            // Enter this worker even on EOF, failure and passive stop.
            {
                let _guard = runtime.enter();
                drop(self.bus.take());
            }
            runtime.shutdown_background();
        }
    }
}

fn run<T>(runtime: &Runtime, end: Instant, task: impl Future<Output = Option<T>>) -> Option<T> {
    if Instant::now() >= end || tokio::runtime::Handle::try_current().is_ok() {
        return None;
    }
    runtime.block_on(async { timeout_at(end.into(), task).await.ok()? })
}

impl Desktop for Application {
    type Handle = Node;
    fn bind(pid: u32) -> Option<Self> {
        Some(Self {
            process: Process::bind(pid)?,
            bus: None,
            runtime: None,
            deadline: Cell::new(Instant::now()),
        })
    }
    fn windows(&mut self, allowed: impl Fn() -> bool) -> Option<Vec<Node>> {
        if !allowed() || !self.process.live() {
            return None;
        }
        if self.runtime.is_none() {
            self.runtime = Some(
                tokio::runtime::Builder::new_current_thread()
                    .enable_all()
                    .build()
                    .ok()?,
            );
        }
        run(self.runtime.as_ref()?, self.deadline.get(), async {
            if self.bus.is_none() {
                self.bus = Some(DesktopBus::open(&self.process, &allowed).await?);
            }
            let bus = self.bus.as_ref()?;
            bus.check(&self.process, &allowed).await?;
            let window = bus.frame().await?;
            allowed().then_some(vec![window])
        })
    }
}

impl Provider for Application {
    type State = Node;
    type Child = Child;
    #[cfg(not(feature = "linux-visual"))]
    type Layout = ();
    #[cfg(feature = "linux-visual")]
    type Layout = screen::Layout;

    #[cfg(feature = "linux-visual")]
    fn supports_visual(&self) -> bool {
        screen::profile()
    }

    #[cfg(feature = "linux-visual")]
    fn layout(&self, window: &Node, current: impl Fn() -> bool) -> Option<Self::Layout> {
        screen::Layout::new(self, window, current)
    }

    #[cfg(feature = "linux-visual")]
    fn current_layout(
        &self,
        window: &Node,
        saved: &Self::Layout,
        current: impl Fn() -> bool,
    ) -> bool {
        saved.current(self, window, current)
    }

    #[cfg(feature = "linux-visual")]
    fn capture(
        &self,
        window: &Node,
        saved: &Self::Layout,
        current: impl Fn() -> bool,
        cancelled: &std::sync::atomic::AtomicBool,
    ) -> Option<Capture> {
        saved.capture(self, window, current, cancelled)
    }

    #[cfg(feature = "linux-visual")]
    fn disclose(&self, saved: &Self::Layout) -> bool {
        saved.disclose(self)
    }

    #[cfg(feature = "linux-visual")]
    fn deliver(
        &self,
        window: &Node,
        saved: &Self::Layout,
        gesture: Gesture<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
    ) -> WriteOutcome {
        saved.deliver(self, window, gesture, current, live)
    }

    fn begin(&self, deadline: Instant) {
        self.deadline.set(deadline);
    }

    fn state(&self, parent: &Node) -> Option<Node> {
        let bus = self.bus.as_ref()?;
        let end = self.deadline.get();
        run(self.runtime.as_ref()?, end, async {
            bus.check(&self.process, &|| Instant::now() < end).await?;
            let window = bus.frame().await?;
            (&window == parent).then_some(window)
        })
    }

    fn controls(&self, parent: &Node, live: impl Fn() -> bool) -> Option<Vec<Control<Child>>> {
        let bus = self.bus.as_ref()?;
        run(
            self.runtime.as_ref()?,
            self.deadline.get(),
            bus.controls(parent, &live),
        )
    }

    fn same(&self, left: &Child, right: &Child) -> bool {
        left == right
    }

    fn perform(
        &self,
        parent: &Node,
        selected: &Control<Child>,
        intent: Intent<'_>,
        current: impl Fn() -> bool,
        live: impl Fn() -> bool,
        checked: &[Control<Child>],
    ) -> WriteOutcome {
        let (Some(bus), Some(runtime)) = (&self.bus, &self.runtime) else {
            return WriteOutcome::Refused;
        };
        // current() drives this same worker runtime. Only call it outside run().
        if !current() {
            return WriteOutcome::Refused;
        }
        let end = self.deadline.get();
        let sent = Cell::new(false);
        let result = run(runtime, end, async {
            let interface = match (&intent, &selected.role) {
                (Intent::Invoke, Role::Button(_)) => tree::ACTION,
                (Intent::Replace(text), Role::Edit) if text.len() <= 16384 => tree::EDIT,
                _ => return None,
            };
            let target = bus.interface(&selected.handle.node.path, interface).await?;
            // Login and registry checks can suspend. Compare the entire approved
            // projection again afterwards, including order, focus and labels.
            bus.check(&self.process, &live).await?;
            if !bus.login.interactive(&bus.system).await || !live() {
                return None;
            }
            // Keep the final sample close to dispatch even when a provider
            // stalls. Any intervening login1 signal also retires the binding.
            let sample = Instant::now();
            let last = end.min(sample + std::time::Duration::from_millis(250));
            let fresh = || live() && Instant::now() < last;
            if matches!(intent, Intent::Replace(_)) {
                timeout_at(last.into(), bus.replaceable(&selected.handle.node, fresh))
                    .await
                    .ok()??;
            }
            if bus.controls(parent, &fresh).await? != checked
                || bus.frame().await? != *parent
                || !fresh()
                || !bus.watch.unchanged()
                || !self.process.live()
                || !live()
            {
                return None;
            }
            sent.set(true);
            let accepted: bool = match intent {
                Intent::Invoke => target.call("DoAction", &(0i32,)).await.ok()?,
                Intent::Replace(text) => target.call("SetTextContents", &(text,)).await.ok()?,
            };
            accepted.then_some(())?;
            bus.check(&self.process, &live).await?;
            live().then_some(())
        });
        match (sent.get(), result) {
            (false, _) => WriteOutcome::Refused,
            (true, Some(())) if live() => WriteOutcome::Completed,
            _ => WriteOutcome::Indeterminate,
        }
    }
}
