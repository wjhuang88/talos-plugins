//! Only the optional native macOS visual profile needs a system SDK.
use std::{env, path::PathBuf, process::Command};

fn main() {
    let file = "src/macos/ax/actions/screen.m";
    println!("cargo::rerun-if-changed={file}");
    if env::var_os("CARGO_FEATURE_MACOS_VISUAL").is_none()
        || env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("macos")
        || !cfg!(target_os = "macos")
    {
        return;
    }
    println!("cargo::rerun-if-env-changed=MACOSX_DEPLOYMENT_TARGET");
    assert_eq!(
        env::var("MACOSX_DEPLOYMENT_TARGET").as_deref(),
        Ok("15.0"),
        "build the entire visual candidate with MACOSX_DEPLOYMENT_TARGET=15.0"
    );
    let arch = match env::var("CARGO_CFG_TARGET_ARCH").unwrap().as_str() {
        "x86_64" => "x86_64",
        "aarch64" => "arm64",
        _ => panic!("unsupported macOS target"),
    };
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    let object = out.join("screen.o");
    println!("cargo::rerun-if-env-changed=TALOS_APPKIT_METADATA");
    let probe = env::var_os("TALOS_APPKIT_METADATA").is_some();
    if probe {
        assert_eq!(env::var("PROFILE").as_deref(), Ok("debug"));
        assert_eq!(env::var("TALOS_APPKIT_METADATA").as_deref(), Ok("test"));
    }
    assert!(
        Command::new("/usr/bin/xcrun")
            .args([
                "--sdk",
                "macosx",
                "clang",
                "-arch",
                arch,
                "-mmacosx-version-min=15.0",
                "-fobjc-arc",
                "-fblocks",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-O2",
            ])
            .args(probe.then_some("-DTALOS_APPKIT_METADATA"))
            .args(["-c", file, "-o"])
            .arg(&object)
            .status()
            .unwrap()
            .success()
    );
    assert!(
        Command::new("/usr/bin/xcrun")
            .env("ZERO_AR_DATE", "1")
            .args(["libtool", "-static", "-o"])
            .arg(out.join("libtalos_screen.a"))
            .arg(object)
            .status()
            .unwrap()
            .success()
    );
    println!("cargo::rustc-link-search=native={}", out.display());
    println!("cargo::rustc-link-lib=static=talos_screen");
    println!("cargo::rustc-link-lib=framework=ScreenCaptureKit");
    println!("cargo::rustc-link-lib=framework=Foundation");
    println!("cargo::rustc-link-lib=objc");
}
