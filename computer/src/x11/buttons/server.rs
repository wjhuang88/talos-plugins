//! The host chooses a trusted display. Reject unrelated Unix peers,
//! Xwayland and ambiguous PID mappings before speaking X11.
use rustix::fs::{StatVfsMountFlags, fstatvfs};
use std::{
    fs::{self, File, Metadata},
    os::unix::fs::MetadataExt,
    path::{Path, PathBuf},
};

fn same(a: &Metadata, b: &Metadata) -> bool {
    (a.dev(), a.ino()) == (b.dev(), b.ino())
}

fn trusted(path: &Path, image: &File) -> Option<()> {
    let meta = image.metadata().ok()?;
    if !meta.is_file() || meta.mode() & 0o022 != 0 {
        return None;
    }
    let allowed = match path.to_str()? {
        "/usr/lib/Xorg" | "/usr/lib/xorg/Xorg" | "/usr/bin/Xorg" | "/usr/bin/Xvfb" => {
            meta.uid() == 0
        }
        // Private namespaces can bind the local test server here read-only.
        // No search path, user installation or arbitrary executable name.
        "/usr/lib/xorg/Xvfb" => fstatvfs(image)
            .ok()?
            .f_flag
            .contains(StatVfsMountFlags::RDONLY),
        _ => false,
    };
    (allowed && same(&meta, &fs::symlink_metadata(path).ok()?)).then_some(())
}

pub(super) struct Server {
    proc: PathBuf,
    generation: File,
    image: File,
}

impl Server {
    pub(super) fn bind(pid: i32, target: u32) -> Option<Self> {
        let proc = PathBuf::from(format!("/proc/{pid}"));
        let this = Self {
            generation: File::open(&proc).ok()?,
            image: File::open(proc.join("exe")).ok()?,
            proc,
        };
        let ns = fs::metadata("/proc/self/ns/pid").ok()?;
        if !same(&ns, &fs::metadata(this.proc.join("ns/pid")).ok()?)
            || !same(&ns, &fs::metadata(format!("/proc/{target}/ns/pid")).ok()?)
        {
            return None;
        }
        this.live().then_some(this)
    }

    pub(super) fn live(&self) -> bool {
        self.check().is_some()
    }

    fn check(&self) -> Option<()> {
        let exe = self.proc.join("exe");
        trusted(&fs::read_link(&exe).ok()?, &self.image)?;
        if !same(&self.image.metadata().ok()?, &fs::metadata(exe).ok()?)
            || !same(
                &self.generation.metadata().ok()?,
                &fs::metadata(&self.proc).ok()?,
            )
        {
            return None;
        }
        Some(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reject_untrusted_peers_and_substituted_paths() {
        let pid = std::process::id();
        assert!(Server::bind(pid as i32, pid).is_none());
        let file = File::open("/proc/self/exe").unwrap();
        for path in [
            "/tmp/Xvfb",
            "/usr/bin/Xwayland",
            "/usr/bin/Xorg",
            "/usr/lib/xorg/Xvfb",
        ] {
            assert!(trusted(Path::new(path), &file).is_none());
        }
    }
}
