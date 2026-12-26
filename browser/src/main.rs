//! Private stdin/stdout helper for a single installed Talos fixture.
use std::{env, fs, os::unix::fs::MetadataExt, path::PathBuf, process::ExitCode};
mod wire;

fn invocation() -> Option<PathBuf> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [flag, option, binary] = args.as_slice() else {
        return None;
    };
    if flag != "--fixture" || option != "--chromium" || !talos_browser::fixture_path(binary) {
        return None;
    }
    let home = PathBuf::from(env::var_os("HOME")?);
    let metadata = fs::symlink_metadata(&home).ok()?;
    // SAFETY: these three queries have no arguments or memory effects.
    let (uid, group, pid) = unsafe { (libc::geteuid(), libc::getpgrp(), libc::getpid()) };
    if uid == 0
        || pid != group
        || !home.is_absolute()
        || !metadata.is_dir()
        || metadata.uid() != uid
        || metadata.mode() & 0o777 != 0o700
        || env::var_os("TMPDIR")? != home.as_os_str()
        || env::vars_os().count() != 2
    {
        return None;
    }
    Some(binary.into())
}

fn main() -> ExitCode {
    // Fail without printing arguments, protocol data, peer diagnostics or paths.
    std::panic::set_hook(Box::new(|_| {}));
    match invocation().and_then(|path| wire::serve(&path).ok()) {
        Some(()) => ExitCode::SUCCESS,
        None => ExitCode::FAILURE,
    }
}
