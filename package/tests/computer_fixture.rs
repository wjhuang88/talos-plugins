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
fn real_candidate_binds_identity_cpu_entry_and_platform_notices() {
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
    let linux: &[u8] = include_bytes!("../COMPUTER-LINUX-NOTICES.txt");
    let mac: &[u8] = include_bytes!("../COMPUTER-MACOS-NOTICES.txt");
    let windows: &[u8] = include_bytes!("../COMPUTER-WINDOWS-NOTICES.txt");
    let targets = [
        (LINUX, linux, 62),
        ("aarch64-unknown-linux-musl", linux, 183),
        ("x86_64-apple-darwin", mac, 7),
        ("aarch64-apple-darwin", mac, 12),
        ("x86_64-pc-windows-msvc", windows, 0),
    ];
    for (target, notices, arch) in targets {
        // Inert header stubs exercise type selection. CI checks complete binaries.
        let mut header = [0u8; 96];
        match arch {
            62 | 183 => {
                header[..7].copy_from_slice(b"\x7fELF\x02\x01\x01");
                header[16..20].copy_from_slice(&[3, 0, arch, 0]);
            }
            7 | 12 => {
                header[..8].copy_from_slice(&[0xcf, 0xfa, 0xed, 0xfe, arch, 0, 0, 1]);
                header[12] = 2;
            }
            _ => {
                header[..2].copy_from_slice(b"MZ");
                header[60] = 64;
                header[64..70].copy_from_slice(b"PE\0\0\x64\x86");
                header[88..90].copy_from_slice(&[11, 2]);
            }
        }
        fs::write(root.join("input"), &header[..8]).unwrap();
        assert!(!encode(target, "bad.tbnd").status.success());
        fs::write(root.join("input"), header).unwrap();
        for other in [
            "portable",
            "x86_64-unknown-linux-gnu",
            "aarch64-pc-windows-msvc",
        ]
        .into_iter()
        .chain(targets.iter().map(|row| row.0).filter(|t| *t != target))
        {
            assert!(!encode(other, "bad.tbnd").status.success());
            assert!(!root.join("bad.tbnd").exists());
        }
        let name = format!("{target}.tbnd");
        assert!(encode(target, &name).status.success());
        let bytes = fs::read(root.join(&name)).unwrap();
        let size = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
        let manifest = std::str::from_utf8(&bytes[16..16 + size]).unwrap();
        assert!(manifest.contains("capability = \"computer\""));
        assert_eq!(manifest.matches("id = \"talos-computer\"").count(), 2);
        assert!(!manifest.contains("fixture"));
        let suffix = if arch == 0 { ".exe" } else { "" };
        assert!(manifest.contains(&format!(
            "entry = \"plugins/talos-computer/helper{suffix}\""
        )));
        assert!(manifest.contains(&format!("sha256:{}", hex::encode(Sha256::digest(notices)))));
    }
}
