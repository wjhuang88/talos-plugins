#[cfg(any(
    all(target_os = "linux", feature = "atspi"),
    all(target_os = "macos", feature = "macos-ax"),
    all(target_os = "windows", feature = "windows-uia")
))]
mod transport;

fn main() -> Result<(), &'static str> {
    #[cfg(any(
        all(target_os = "linux", feature = "atspi"),
        all(target_os = "macos", feature = "macos-ax"),
        all(target_os = "windows", feature = "windows-uia")
    ))]
    if std::env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--session")) {
        // Never forward a dependency panic, OS detail or operator payload.
        std::panic::set_hook(Box::new(|_| {}));
        return std::panic::catch_unwind(transport::run)
            .unwrap_or(Err("Computer session interrupted"));
    }
    talos_computer_helper::fixture_main(|| std::process::exit(1))
}
