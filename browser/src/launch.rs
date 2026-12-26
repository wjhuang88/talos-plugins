//! Linux containment for the local Chromium fixture.
use crate::{Error, Result};
use std::{
    fs,
    io::{self, Read},
    os::{
        fd::AsRawFd,
        unix::{fs::MetadataExt, net::UnixStream, process::CommandExt},
    },
    path::Path,
    process::{Child, Command, Stdio},
    time::Duration,
};

const BWRAP: &str = "/usr/bin/bwrap";
const CHROME: &str = "/opt/google/chrome/chrome";
const CHROMIUM: &str = "/usr/lib/chromium/chromium";

fn trusted(path: &Path) -> Result<()> {
    for p in path.ancestors() {
        let m = fs::symlink_metadata(p).map_err(|_| Error::Installation)?;
        if m.uid() != 0
            || m.mode() & 0o022 != 0
            || m.is_symlink()
            || (p == path && (!m.is_file() || m.mode() & 0o111 == 0))
        {
            return Err(Error::Installation);
        }
    }
    let mut header = [0; 20];
    fs::File::open(path)
        .and_then(|mut f| f.read_exact(&mut header))
        .map_err(|_| Error::Installation)?;
    // System x86-64 ELF, either executable or position-independent.
    if &header[..7] != b"\x7fELF\x02\x01\x01" || !matches!(header[16..20], [2 | 3, 0, 62, 0]) {
        return Err(Error::Installation);
    }
    Ok(())
}

/// Only the two pinned system binary names can reach the fixture launcher.
/// Ownership, executable type and all ancestors are checked at startup.
pub fn fixture_path(path: &std::ffi::OsStr) -> bool {
    matches!(path.to_str(), Some(CHROME | CHROMIUM))
}

fn command(binary: &Path) -> Result<Command> {
    let name = binary.to_str().ok_or(Error::Installation)?;
    if !fixture_path(binary.as_os_str()) {
        return Err(Error::Installation);
    }
    trusted(binary)?;
    trusted(Path::new(BWRAP))?;
    let mut cmd = Command::new(BWRAP);
    cmd.env_clear()
        .current_dir("/")
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .args([
            "--unshare-all",
            "--unshare-user",
            "--unshare-pid",
            "--unshare-net",
            "--die-with-parent",
            "--new-session",
            "--clearenv",
            "--ro-bind",
            "/usr/lib",
            "/usr/lib",
            "--ro-bind-try",
            "/usr/lib64",
            "/usr/lib64",
            "--ro-bind-try",
            "/usr/share/fonts",
            "/usr/share/fonts",
            "--ro-bind-try",
            "/usr/share/fontconfig",
            "/usr/share/fontconfig",
            "--symlink",
            "usr/lib",
            "/lib",
            "--symlink",
            "usr/lib64",
            "/lib64",
            "--ro-bind",
            "/etc/fonts",
            "/etc/fonts",
            "--ro-bind-try",
            "/etc/ld.so.cache",
            "/etc/ld.so.cache",
            "--dev",
            "/dev",
            "--proc",
            "/proc",
            "--tmpfs",
            "/tmp",
            "--dir",
            "/tmp/home",
            "--setenv",
            "HOME",
            "/tmp/home",
            "--setenv",
            "LANG",
            "C.UTF-8",
            "--chdir",
            "/tmp",
        ]);
    if name == CHROME {
        cmd.args(["--ro-bind", "/opt/google/chrome", "/opt/google/chrome"]);
    }
    #[cfg(test)]
    if crate::probe::ENABLED.get() {
        cmd.args(["--ro-bind"]).arg(std::env::current_exe()?).args([
            "/witness",
            "--setenv",
            "TEST_BROWSER",
            name,
            "--setenv",
            "TEST_PARENT_NET",
            fs::read_link("/proc/self/ns/net")?
                .to_str()
                .ok_or(Error::Installation)?,
            "--",
            "/witness",
            "--ignored",
            "--exact",
            "driver::tests::redirect_never_reaches_loopback",
            "--nocapture",
        ]);
        return Ok(cmd);
    }
    cmd.args(["--", name]).args(FLAGS);
    Ok(cmd)
}

pub(crate) const FLAGS: &[&str] = &[
    "--headless",
    "--remote-debugging-pipe",
    "--user-data-dir=/tmp/profile",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-extensions",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-default-apps",
    "--disable-sync",
    "--disable-breakpad",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--no-proxy-server",
    "--password-store=basic",
    "--disable-features=Translate,MediaRouter",
    "about:blank",
];

pub(crate) struct Process(Child);

impl Process {
    pub(crate) fn start(path: &Path) -> Result<(Self, UnixStream)> {
        let mut cmd = command(path)?;
        let (local, remote) = UnixStream::pair()?;
        // SAFETY: the closure only makes async-signal-safe descriptor syscalls.
        // Copy first, even if the socket or another Rust pipe occupies fd 3/4.
        // close_range(CLOEXEC) leaves Rust's exec-error channel alive until exec.
        unsafe {
            cmd.pre_exec(move || {
                let fd = libc::fcntl(remote.as_raw_fd(), libc::F_DUPFD_CLOEXEC, 5);
                if fd < 0
                    || libc::syscall(
                        libc::SYS_close_range,
                        3u32,
                        u32::MAX,
                        libc::CLOSE_RANGE_CLOEXEC,
                    ) < 0
                    || libc::dup2(fd, 3) < 0
                    || libc::dup2(fd, 4) < 0
                {
                    return Err(io::Error::last_os_error());
                }
                Ok(())
            });
        }
        Ok((Self(cmd.spawn().map_err(|_| Error::Installation)?), local))
    }

    pub(crate) fn finish(&mut self, control: crate::Control) -> Result<()> {
        loop {
            if let Some(status) = self.0.try_wait()? {
                control.budget()?;
                return if status.success() {
                    Ok(())
                } else {
                    Err(Error::Shutdown)
                };
            }
            std::thread::sleep(control.budget()?.min(Duration::from_millis(10)));
        }
    }

    pub(crate) fn abort(&mut self) {
        let _ = self.0.kill();
        let _ = self.0.wait();
    }

    #[cfg(test)]
    pub(crate) fn pid(&self) -> u32 {
        self.0.id()
    }
}

impl Drop for Process {
    fn drop(&mut self) {
        self.abort();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn refuses_unselected_paths_before_spawn() {
        for name in [
            "",
            "chrome",
            "/bin/sh",
            "/opt/google/chrome/./chrome",
            "/tmp/chromium",
            "http://localhost",
        ] {
            assert!(matches!(command(Path::new(name)), Err(Error::Installation)));
        }
    }
}
