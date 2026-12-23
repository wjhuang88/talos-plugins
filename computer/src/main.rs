#[cfg(all(target_os = "linux", feature = "atspi"))]
mod transport;

fn main() -> Result<(), &'static str> {
    #[cfg(all(target_os = "linux", feature = "atspi"))]
    if std::env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--session")) {
        // Never forward a dependency panic, OS detail or operator payload.
        std::panic::set_hook(Box::new(|_| {}));
        return std::panic::catch_unwind(transport::run)
            .unwrap_or(Err("Computer session interrupted"));
    }
    talos_computer_helper::fixture_main(|| std::process::exit(1))
}
