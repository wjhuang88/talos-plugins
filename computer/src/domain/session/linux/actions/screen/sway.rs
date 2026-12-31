//! A dedicated private Sway login. The host supplies the two reviewed
//! local sockets. Live checks precede both the one capture and any use of
//! the observation. Never request a screencopy of an output.
mod frame;
mod tree;

use super::super::authority::{Login, Process};
use super::{DesktopBus, run};
use crate::x11::{buttons::idle, timed};
use rustix::{
    fs::{StatVfsMountFlags, fstatvfs},
    net::{
        AddressFamily, SocketAddrUnix, SocketFlags, SocketType, connect, socket_with,
        sockopt::socket_peercred,
    },
};
use std::{
    env,
    fs::{self, File},
    io,
    os::unix::{
        fs::{FileTypeExt, MetadataExt},
        net::UnixStream,
    },
    path::{Path, PathBuf},
    sync::atomic::AtomicBool,
    time::{Duration, Instant},
};

#[derive(PartialEq, Eq)]
pub(super) struct Endpoints {
    dir: PathBuf,
    display: PathBuf,
    ipc: PathBuf,
    pid: u32,
}

impl Endpoints {
    fn parse(dir: &str, name: &str, ipc: &str, uid: u32) -> Option<Self> {
        let number: u32 = name.strip_prefix("wayland-")?.parse().ok()?;
        let pid: u32 = ipc
            .strip_prefix(&format!("{dir}/sway-ipc.{uid}."))?
            .strip_suffix(".sock")?
            .parse()
            .ok()?;
        if uid == 0
            || pid <= 1
            || pid > i32::MAX as u32
            || !dir.starts_with('/')
            || dir[1..]
                .split('/')
                .any(|c| c.is_empty() || matches!(c, "." | ".."))
            || dir.bytes().any(|b| !b.is_ascii_graphic())
            || format!("wayland-{number}") != name
            || format!("{dir}/sway-ipc.{uid}.{pid}.sock") != ipc
            || ipc.len() >= 108
            || dir.len() + 1 + name.len() >= 108
        {
            return None;
        }
        Some(Self {
            dir: dir.into(),
            display: Path::new(dir).join(name),
            ipc: ipc.into(),
            pid,
        })
    }

    // Read only names on the passive path. No display or IPC connection.
    pub(super) fn offered() -> Option<Self> {
        if env::var_os("DISPLAY").is_some()
            || env::var_os("WAYLAND_SOCKET").is_some()
            || env::var("XDG_SESSION_TYPE").ok()? != "wayland"
        {
            return None;
        }
        Self::parse(
            &env::var("XDG_RUNTIME_DIR").ok()?,
            &env::var("WAYLAND_DISPLAY").ok()?,
            &env::var("SWAYSOCK").ok()?,
            rustix::process::getuid().as_raw(),
        )
    }

    fn connect(&self, path: &Path) -> Option<UnixStream> {
        let uid = rustix::process::getuid().as_raw();
        let base = fs::symlink_metadata(&self.dir).ok()?;
        let socket = fs::symlink_metadata(path).ok()?;
        if !base.is_dir()
            || base.uid() != uid
            || base.mode() & 0o777 != 0o700
            || fs::canonicalize(&self.dir).ok()? != self.dir
            || !socket.file_type().is_socket()
            || socket.uid() != uid
        {
            return None;
        }
        let fd = socket_with(
            AddressFamily::UNIX,
            SocketType::STREAM,
            SocketFlags::CLOEXEC | SocketFlags::NONBLOCK,
            None,
        )
        .ok()?;
        connect(&fd, &SocketAddrUnix::new(path).ok()?).ok()?;
        let peer = socket_peercred(&fd).ok()?;
        if peer.uid.as_raw() != uid || peer.pid.as_raw_nonzero().get() != self.pid as i32 {
            return None;
        }
        let stream = UnixStream::from(fd);
        stream.set_nonblocking(false).ok()?;
        Some(stream)
    }

    fn trusted(&self, target: u32) -> Option<Process> {
        let client = Process::bind(self.pid)?;
        if self.pid == target || self.pid == std::process::id() {
            return None;
        }
        let namespace = |pid| {
            fs::metadata(format!("/proc/{pid}/ns/pid"))
                .ok()
                .map(|m| (m.dev(), m.ino()))
        };
        let own = namespace(std::process::id())?;
        if namespace(self.pid)? != own || namespace(target)? != own {
            return None;
        }
        let exe = format!("/proc/{}/exe", self.pid);
        let image = File::open(&exe).ok()?;
        let path = fs::read_link(exe).ok()?;
        let info = fs::symlink_metadata(&path).ok()?;
        let loaded = image.metadata().ok()?;
        let trusted = match path.to_str()? {
            "/usr/bin/sway" => info.uid() == 0,
            // The isolated harness mounts the locally verified compositor read-only.
            "/sway" => fstatvfs(&image)
                .ok()?
                .f_flag
                .contains(StatVfsMountFlags::RDONLY),
            _ => false,
        };
        (trusted
            && info.is_file()
            && info.mode() & 0o022 == 0
            && (info.dev(), info.ino()) == (loaded.dev(), loaded.ino())
            && client.live())
        .then_some(client)
    }
}

pub(super) struct Source {
    addresses: Endpoints,
    compositor: Process,
    events: UnixStream,
    target: u32,
    window: tree::Window,
}

fn bounded<T>(
    socket: &UnixStream,
    end: Instant,
    cancelled: &AtomicBool,
    f: impl FnOnce() -> Option<T>,
) -> Option<T> {
    timed(socket, end, cancelled, || {
        f().ok_or(io::ErrorKind::InvalidData.into())
    })
    .ok()
}

impl Source {
    pub(super) fn bind(
        bus: &DesktopBus,
        runtime: &tokio::runtime::Runtime,
        target: u32,
        end: Instant,
    ) -> Option<Self> {
        if !bus.login.wayland() {
            return None;
        }
        let addresses = Endpoints::offered()?;
        let compositor = addresses.trusted(target)?;
        if run(runtime, end, Login::inspect(&bus.system, &compositor))? != bus.login {
            return None;
        }
        let events = addresses.connect(&addresses.ipc)?;
        let window = bounded(&events, end, &AtomicBool::new(false), || {
            tree::subscribe(&events)?;
            tree::Window::read(&events, target)
        })?;
        let this = Self {
            addresses,
            compositor,
            events,
            target,
            window,
        };
        this.quiet().then_some(this)
    }
    pub(super) fn size(&self) -> (u32, u32) {
        self.window.size()
    }
    pub(super) async fn matches(&self, bus: &DesktopBus) -> Option<()> {
        (self.quiet() && Login::inspect(&bus.system, &self.compositor).await? == bus.login)
            .then_some(())
    }
    pub(super) fn quiet(&self) -> bool {
        Endpoints::offered().as_ref() == Some(&self.addresses)
            && self.compositor.live()
            && idle(&self.events)
    }
    pub(super) fn current(&self, end: Instant) -> bool {
        self.quiet()
            && bounded(
                &self.events,
                end.min(Instant::now() + Duration::from_millis(200)),
                &AtomicBool::new(false),
                || tree::Window::read(&self.events, self.target),
            )
            .as_ref()
                == Some(&self.window)
            && self.quiet()
    }
    pub(super) fn final_scene(&self, end: Instant) -> bool {
        self.current(end.min(Instant::now() + Duration::from_millis(50)))
    }

    pub(super) fn capture(
        &self,
        end: Instant,
        cancelled: &AtomicBool,
        approved: impl Fn() -> bool,
        interactive: impl Fn(Instant) -> bool,
    ) -> Option<Vec<u8>> {
        let socket = self.addresses.connect(&self.addresses.display)?;
        let interrupt = socket.try_clone().ok()?;
        let authorized = || {
            if !approved() || !self.current(end) {
                return false;
            }
            let last = end.min(Instant::now() + Duration::from_millis(250));
            interactive(last)
                && self.final_scene(last)
                && self.quiet()
                && Instant::now() < last
                && !cancelled.load(std::sync::atomic::Ordering::Acquire)
        };
        bounded(&interrupt, end, cancelled, || {
            frame::capture(socket, &self.window, authorized)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_socket_names_are_required() {
        let dir = "/run/user/1000";
        let good = "/run/user/1000/sway-ipc.1000.213.sock";
        let parse = |dir, name, path| Endpoints::parse(dir, name, path, 1000);
        assert_eq!(parse(dir, "wayland-2", good).unwrap().pid, 213);
        for name in [
            "",
            "wayland-01",
            "wayland-+1",
            "../wayland-1",
            "/tmp/wayland-1",
            "wayland-1/",
        ] {
            assert!(parse(dir, name, good).is_none());
        }
        for path in [
            "sway-ipc.1000.213.sock",
            "/tmp/sway-ipc.1000.213.sock",
            "/run/user/1000/sway-ipc.1000.0213.sock",
            "/run/user/1000/sway-ipc.1001.213.sock",
        ] {
            assert!(parse(dir, "wayland-2", path).is_none());
        }
        for root in [
            "",
            "/",
            "relative",
            "/tmp/../tmp",
            "/tmp//dir",
            "/run/user/1000/",
        ] {
            assert!(
                Endpoints::parse(
                    root,
                    "wayland-2",
                    &format!("{root}/sway-ipc.1000.213.sock"),
                    1000
                )
                .is_none()
            );
        }
    }
}
