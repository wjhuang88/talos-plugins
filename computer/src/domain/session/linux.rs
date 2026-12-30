#[cfg(feature = "linux-actions")]
pub(in crate::domain::session) mod actions;

use super::{
    ElementRef, ExecutionControl, Failure, ObservationRef, REFERENCE_LIFETIME, Uuid, Window,
};
use crate::atspi::{SetValueReceipt, inventory::WindowInventory};
use tokio::{
    runtime::Runtime,
    time::{Instant, timeout_at},
};
use zbus::{Connection, Proxy, address::Transport, connection::Builder};

/// Pin the selected process across inventory and effect-time checks.
struct Application {
    pid: u32,
    start: u64,
}

fn started(pid: u32) -> Option<u64> {
    let bytes = std::fs::read(format!("/proc/{pid}/stat")).ok()?;
    // comm can contain spaces, non-UTF8 bytes and closing parentheses. Field
    // three follows the last ')', starttime is field 22.
    let end = bytes.iter().rposition(|b| *b == b')')?;
    std::str::from_utf8(&bytes[end + 1..])
        .ok()?
        .split_ascii_whitespace()
        .nth(19)?
        .parse()
        .ok()
}

impl Application {
    fn live(&self, control: &ExecutionControl<'_>) -> bool {
        !control.stopped() && started(self.pid) == Some(self.start) && !control.stopped()
    }
}

fn local_address(s: &str) -> Option<zbus::Address> {
    if s.len() > 4096 || s.contains(';') {
        return None;
    }
    let address = s.parse::<zbus::Address>().ok()?;
    matches!(address.transport(), Transport::Unix(_)).then_some(address)
}

async fn connect() -> Option<Connection> {
    let address = local_address(&std::env::var("DBUS_SESSION_BUS_ADDRESS").ok()?)?;
    let session = Builder::address(address).ok()?.build().await.ok()?;
    let bus = Proxy::new(&session, "org.a11y.Bus", "/org/a11y/bus", "org.a11y.Bus")
        .await
        .ok()?;
    let address: String = bus.call("GetAddress", &()).await.ok()?;
    Builder::address(local_address(&address)?)
        .ok()?
        .build()
        .await
        .ok()
}

pub(super) struct Platform {
    app: Application,
    runtime: Option<Runtime>,
    inventory: Option<WindowInventory>,
}

impl Drop for Platform {
    fn drop(&mut self) {
        self.inventory.take();
        if let Some(runtime) = self.runtime.take() {
            runtime.shutdown_background();
        }
    }
}

impl Platform {
    pub(super) fn new(pid: u32) -> Option<Self> {
        Some(Self {
            app: Application {
                pid,
                start: started(pid)?,
            },
            runtime: None,
            inventory: None,
        })
    }

    pub(super) fn windows(
        &mut self,
        session: Uuid,
        control: &ExecutionControl<'_>,
    ) -> Result<Vec<Window>, Failure> {
        let app = &self.app;
        if !app.live(control) {
            return Err(Failure::StaleTarget);
        }
        if self.runtime.is_none() {
            self.runtime = Some(
                tokio::runtime::Builder::new_current_thread()
                    .enable_all()
                    .build()
                    .map_err(|_| Failure::Unsupported)?,
            );
        }
        let runtime = self.runtime.as_ref().ok_or(Failure::Unsupported)?;
        runtime.block_on(async {
            let authorize = || app.live(control);
            let deadline = control.deadline.into();
            timeout_at(deadline, async {
                if self.inventory.is_none() {
                    let connection = connect().await.ok_or(Failure::Unsupported)?;
                    let inventory =
                        WindowInventory::for_pid(connection, session, app.pid, authorize)
                            .await
                            .ok_or(Failure::StaleTarget)?;
                    self.inventory = Some(inventory);
                }
                self.inventory
                    .as_mut()
                    .ok_or(Failure::StaleTarget)?
                    .refresh(Instant::now() + REFERENCE_LIFETIME, authorize)
                    .await
                    .ok_or(Failure::StaleTarget)
            })
            .await
            .unwrap_or(Err(Failure::StaleTarget))
        })
    }

    pub(super) fn observe(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<(ObservationRef, Vec<Uuid>), Failure> {
        let inventory = self.inventory.as_mut().ok_or(Failure::StaleTarget)?;
        let app = &self.app;
        let result = self
            .runtime
            .as_ref()
            .ok_or(Failure::StaleTarget)?
            .block_on(async {
                timeout_at(
                    control.deadline.into(),
                    inventory.observe_editable(window, Instant::now() + REFERENCE_LIFETIME, || {
                        app.live(control)
                    }),
                )
                .await
                .ok()
                .flatten()
            })
            .ok_or(Failure::StaleTarget)?;
        Ok((
            result.observation,
            result
                .elements
                .into_iter()
                .map(|element| element.element)
                .collect(),
        ))
    }

    pub(super) fn replace(
        &mut self,
        target: ElementRef,
        text: &str,
        control: &ExecutionControl<'_>,
    ) -> Result<(), Failure> {
        let inventory = self.inventory.as_mut().ok_or(Failure::StaleTarget)?;
        let app = &self.app;
        let result = self
            .runtime
            .as_ref()
            .ok_or(Failure::StaleTarget)?
            .block_on(async {
                inventory
                    .replace(target, text, control.deadline.into(), || app.live(control))
                    .await
            });
        match result {
            SetValueReceipt::Accepted => Ok(()),
            SetValueReceipt::Refused => Err(Failure::StaleTarget),
            // A provider declining a dispatched write is not proof of no effect.
            SetValueReceipt::Indeterminate | SetValueReceipt::Declined => {
                Err(Failure::Indeterminate)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn admit_only_one_local_bus() {
        assert!(local_address("unix:path=/run/talos/test").is_some());
        for s in [
            "tcp:host=localhost,port=8080",
            "unixexec:path=/invalid",
            "unix:path=/run/test;unix:path=/other",
            "",
        ] {
            assert!(local_address(s).is_none());
        }
    }
}
