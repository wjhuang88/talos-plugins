//! A procfs generation and a local graphical logind session. A session bus
//! can be shared between logins and is not proof of an interactive seat.
use super::super::started;
use std::{
    cell::RefCell,
    fs::{self, File},
    os::unix::fs::MetadataExt,
    path::PathBuf,
    pin::Pin,
    task::{Context, Waker},
};
use zbus::{
    Connection, MatchRule, MessageStream, Proxy, export::futures_core::Stream,
    names::OwnedUniqueName, proxy::CacheProperties, zvariant::OwnedObjectPath,
};

pub(super) struct Process {
    pub(super) pid: u32,
    uid: u32,
    dir: File,
    start: u64,
    exe: (u64, u64, PathBuf),
}

fn executable(pid: u32) -> Option<(u64, u64, PathBuf)> {
    let name = format!("/proc/{pid}/exe");
    let image = fs::metadata(&name).ok()?;
    Some((image.dev(), image.ino(), fs::read_link(name).ok()?))
}

fn same_user(pid: u32, uid: u32) -> bool {
    // All four UIDs (real, effective, saved and filesystem) must agree.
    let Ok(bytes) = fs::read(format!("/proc/{pid}/status")) else {
        return false;
    };
    bytes
        .split(|b| *b == b'\n')
        .find_map(|line| line.strip_prefix(b"Uid:"))
        .and_then(|line| std::str::from_utf8(line).ok())
        .is_some_and(|uids| {
            uids.split_ascii_whitespace()
                .map(str::parse::<u32>)
                .eq(std::iter::repeat_n(uid, 4).map(Ok))
        })
}

impl Process {
    pub(super) fn bind(pid: u32) -> Option<Self> {
        let dir = File::open(format!("/proc/{pid}")).ok()?;
        let this = Self {
            pid,
            uid: fs::metadata("/proc/self").ok()?.uid(),
            dir,
            start: started(pid)?,
            exe: executable(pid)?,
        };
        this.live().then_some(this)
    }

    pub(super) fn live(&self) -> bool {
        let (Ok(old), Ok(now)) = (
            self.dir.metadata(),
            fs::metadata(format!("/proc/{}", self.pid)),
        ) else {
            return false;
        };
        old.ino() == now.ino()
            && old.dev() == now.dev()
            && now.uid() == self.uid
            && same_user(std::process::id(), self.uid)
            && same_user(self.pid, self.uid)
            && started(self.pid) == Some(self.start)
            && executable(self.pid).as_ref() == Some(&self.exe)
    }
}

const LOGIN: &str = "org.freedesktop.login1";
const ROOT: &str = "/org/freedesktop/login1";

#[derive(PartialEq, Eq)]
pub(super) struct Login {
    owner: OwnedUniqueName,
    session: OwnedObjectPath,
    seat: (String, OwnedObjectPath),
    kind: String,
}

async fn proxy<'a>(
    bus: &'a Connection,
    owner: &'a str,
    path: &'a str,
    interface: &'static str,
) -> Option<Proxy<'a>> {
    zbus::proxy::Builder::new(bus)
        .destination(owner)
        .ok()?
        .path(path)
        .ok()?
        .interface(interface)
        .ok()?
        .cache_properties(CacheProperties::No)
        .build()
        .await
        .ok()
}

// Follow only the selected session and seat on the original system bus.
// Changes invalidate the binding even if the next sample looks the same.
// No subscription to application data or accessibility text events.
pub(super) struct Watch(RefCell<Vec<MessageStream>>);

impl Watch {
    pub(super) async fn arm(bus: &Connection, login: &Login) -> Option<Self> {
        let mut streams = Vec::with_capacity(3);
        for path in [&login.session, &login.seat.1] {
            let rule = MatchRule::builder()
                .msg_type(zbus::message::Type::Signal)
                .sender(login.owner.as_str())
                .ok()?
                .path(path.as_str())
                .ok()?
                .build();
            streams.push(
                MessageStream::for_match_rule(rule, bus, Some(8))
                    .await
                    .ok()?,
            );
        }
        let owner = MatchRule::builder()
            .msg_type(zbus::message::Type::Signal)
            .sender("org.freedesktop.DBus")
            .ok()?
            .interface("org.freedesktop.DBus")
            .ok()?
            .member("NameOwnerChanged")
            .ok()?
            .add_arg(LOGIN)
            .ok()?
            .build();
        streams.push(
            MessageStream::for_match_rule(owner, bus, Some(8))
                .await
                .ok()?,
        );
        Some(Self(RefCell::new(streams)))
    }

    // Only pending is safe. A signal, error, closed or previously tripped
    // stream is terminal. Check queued changes synchronously at dispatch.
    pub(super) fn unchanged(&self) -> bool {
        let mut streams = self.0.borrow_mut();
        let mut cx = Context::from_waker(Waker::noop());
        if streams
            .iter_mut()
            .any(|s| Pin::new(s).poll_next(&mut cx).is_ready())
        {
            streams.clear();
        }
        !streams.is_empty()
    }
}

impl Login {
    #[cfg(feature = "linux-visual")]
    pub(super) async fn display(&self, bus: &Connection) -> Option<u16> {
        if self.kind != "x11" {
            return None;
        }
        let requested = crate::x11::buttons::display()?;
        let session = proxy(
            bus,
            self.owner.as_str(),
            self.session.as_str(),
            "org.freedesktop.login1.Session",
        )
        .await?;
        let name: String = session.get_property("Display").await.ok()?;
        (name == format!(":{requested}")).then_some(requested)
    }

    #[cfg(feature = "linux-visual")]
    pub(super) fn wayland(&self) -> bool {
        self.kind == "wayland"
    }

    // Repeat the lock and activity checks before the final control comparison.
    // A query failure is never an unlocked indication.
    pub(super) async fn interactive(&self, bus: &Connection) -> bool {
        let Some(session) = proxy(
            bus,
            self.owner.as_str(),
            self.session.as_str(),
            "org.freedesktop.login1.Session",
        )
        .await
        else {
            return false;
        };
        matches!(session.get_property::<bool>("Active").await, Ok(true))
            && matches!(session.get_property::<bool>("LockedHint").await, Ok(false))
    }

    pub(super) async fn inspect(bus: &Connection, app: &Process) -> Option<Self> {
        let dbus = zbus::fdo::DBusProxy::new(bus).await.ok()?;
        let owner = dbus.get_name_owner(LOGIN.try_into().ok()?).await.ok()?;
        let manager = proxy(bus, owner.as_str(), ROOT, "org.freedesktop.login1.Manager").await?;
        let session: OwnedObjectPath = manager.call("GetSessionByPID", &(app.pid,)).await.ok()?;
        let own: OwnedObjectPath = manager
            .call("GetSessionByPID", &(std::process::id(),))
            .await
            .ok()?;
        if session != own {
            return None;
        }
        let login = proxy(
            bus,
            owner.as_str(),
            session.as_str(),
            "org.freedesktop.login1.Session",
        )
        .await?;
        let user: (u32, OwnedObjectPath) = login.get_property("User").await.ok()?;
        let kind: String = login.get_property("Type").await.ok()?;
        let seat: (String, OwnedObjectPath) = login.get_property("Seat").await.ok()?;
        if user.0 == 0
            || user.0 != app.uid
            || !matches!(kind.as_str(), "wayland" | "x11")
            || seat.0.is_empty()
            || login.get_property::<String>("Class").await.ok()? != "user"
            || login.get_property::<bool>("Remote").await.ok()?
        {
            return None;
        }
        let station = proxy(
            bus,
            owner.as_str(),
            seat.1.as_str(),
            "org.freedesktop.login1.Seat",
        )
        .await?;
        let active: (String, OwnedObjectPath) = station.get_property("ActiveSession").await.ok()?;
        if active.0.is_empty()
            || active.1 != session
            || login.get_property::<String>("State").await.ok()? != "active"
            || !login.get_property::<bool>("Active").await.ok()?
            || login.get_property::<bool>("LockedHint").await.ok()?
            || !app.live()
        {
            return None;
        }
        Some(Self {
            owner,
            session,
            seat,
            kind,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn refuse_reused_pid_different_user_and_changed_image() {
        let mut app = Process::bind(std::process::id()).unwrap();
        assert!(app.live());
        app.uid ^= 1;
        assert!(!app.live());
        app.uid ^= 1;
        app.start ^= 1;
        assert!(!app.live());
        app.start ^= 1;
        app.exe.1 ^= 1;
        assert!(!app.live());
        app.exe.1 ^= 1;
        app.dir = File::open("/proc").unwrap();
        assert!(!app.live());
    }
}
