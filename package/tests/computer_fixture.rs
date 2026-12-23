use sha2::{Digest, Sha256};
use std::{fs, path::Path, process::Command};

fn package(dir: &Path, target: &str, input: &str, output: &str) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
        .current_dir(dir)
        .args(["computer-fixture", target, input, output])
        .output()
        .expect("run fixture packager")
}

const LINUX: &str = "x86_64-unknown-linux-musl";

#[test]
fn fixture_identity_target_and_digest_are_reproducible() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    // Inert, non-executable bytes. Actual release builds are qualified in CI.
    fs::write(root.join("fixture input"), b"test bytes").unwrap();
    for (target, suffix) in [
        (LINUX, ""),
        ("aarch64-unknown-linux-musl", ""),
        ("x86_64-apple-darwin", ""),
        ("aarch64-apple-darwin", ""),
        ("x86_64-pc-windows-msvc", ".exe"),
    ] {
        let mut archives = Vec::new();
        for copy in ["one", "two"] {
            let name = format!("{target}-{copy}.tbnd");
            let result = package(root, target, "fixture input", &name);
            assert!(result.status.success(), "{:?}", result.stderr);
            let bytes = fs::read(root.join(&name)).unwrap();
            assert_eq!(&bytes[..8], b"TBND\x01\0\0\0");
            let size = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
            let text = std::str::from_utf8(&bytes[16..16 + size]).unwrap();
            assert!(text.starts_with("schema_version = 4\n"));
            assert_eq!(text.matches(&format!("target = \"{target}\"")).count(), 2);
            assert!(text.contains("capability = \"test.computer\""));
            assert!(text.contains(&format!(
                "entry = \"plugins/talos-computer-fixture/helper{suffix}\""
            )));
            assert!(text.contains(&format!(
                "size = 10\ndigest = \"sha256:{}\"",
                hex::encode(Sha256::digest(b"test bytes"))
            )));
            assert_eq!(
                String::from_utf8(result.stdout).unwrap(),
                format!(
                    "{name} {} bytes sha256:{}\n",
                    bytes.len(),
                    hex::encode(Sha256::digest(&bytes))
                )
            );
            archives.push(bytes);
        }
        assert_eq!(archives[0], archives[1]);
    }
}

#[test]
fn invalid_inputs_and_existing_outputs_are_left_alone() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    fs::write(root.join("input"), b"test bytes").unwrap();
    fs::write(root.join("empty"), []).unwrap();
    fs::File::create(root.join("large"))
        .unwrap()
        .set_len(64 * 1024 * 1024 + 1)
        .unwrap();
    let reject = |target: &str, input: &str, output: &str| {
        let result = package(root, target, input, output);
        assert_eq!(result.status.code(), Some(1));
        assert!(result.stdout.is_empty());
    };
    for target in [
        "portable",
        "aarch64-unknown-linux-gnu",
        "x86_64-unknown-linux-gnu",
        "x86_64-unknown-linux-musl\n",
        "x86_64-pc-windows-gnu",
        "linux",
        "aarch64-apple-darwin\"",
    ] {
        reject(target, "input", "result.tbnd");
    }
    for input in ["missing", "empty", "large", "."] {
        reject(LINUX, input, "result.tbnd");
    }
    #[cfg(unix)]
    {
        std::os::unix::fs::symlink("input", root.join("linked")).unwrap();
        reject(LINUX, "linked", "result.tbnd");
    }
    reject(LINUX, "input", "wrong.TBND");
    assert!(!root.join("wrong.TBND").exists());
    assert!(!root.join("result.tbnd").exists());
    fs::write(root.join("result.tbnd"), b"keep").unwrap();
    reject(LINUX, "input", "result.tbnd");
    assert_eq!(fs::read(root.join("result.tbnd")).unwrap(), b"keep");
}

#[test]
fn real_candidate_has_a_separate_identity_and_linux_notices() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    fs::write(root.join("input"), b"local candidate").unwrap();
    let encode = |target: &str, name: &str| {
        Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
            .current_dir(root)
            .args(["computer", target, "input", name])
            .output()
            .unwrap()
    };
    for target in [
        "portable",
        "x86_64-unknown-linux-gnu",
        "aarch64-apple-darwin",
        "x86_64-pc-windows-msvc",
    ] {
        assert!(!encode(target, "bad.tbnd").status.success());
        assert!(!root.join("bad.tbnd").exists());
    }
    assert!(encode(LINUX, "local.tbnd").status.success());
    let bytes = fs::read(root.join("local.tbnd")).unwrap();
    let size = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
    let manifest = std::str::from_utf8(&bytes[16..16 + size]).unwrap();
    assert!(manifest.contains("capability = \"computer\""));
    assert_eq!(manifest.matches("id = \"talos-computer\"").count(), 2);
    assert!(!manifest.contains("fixture"));
    assert!(manifest.contains(&format!(
        "sha256:{}",
        hex::encode(Sha256::digest(include_bytes!(
            "../COMPUTER-LINUX-NOTICES.txt"
        )))
    )));
}
