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

// Inert ELF64 data. Leave room for a third program header and an interpreter.
fn linux_header(arch: u8, pie: bool) -> [u8; 384] {
    let mut data = [0u8; 384];
    data[..7].copy_from_slice(b"\x7fELF\x02\x01\x01");
    data[16..21].copy_from_slice(&[if pie { 3 } else { 2 }, 0, arch, 0, 1]);
    data[24..32].copy_from_slice(&320u64.to_le_bytes());
    data[32] = 64;
    data[52..57].copy_from_slice(&[64, 0, 56, 0, if pie { 2 } else { 1 }]);
    data[64] = 1; // PT_LOAD
    data[68] = 5; // PF_R | PF_X
    data[96..104].copy_from_slice(&384u64.to_le_bytes());
    data[104..112].copy_from_slice(&384u64.to_le_bytes());
    if pie {
        data[120] = 2; // PT_DYNAMIC
        data[128] = 232;
        data[152] = 48;
        data[160] = 48;
        data[232..240].copy_from_slice(&0x6fff_fffbu64.to_le_bytes()); // DT_FLAGS_1
        data[240..248].copy_from_slice(&0x0800_0000u64.to_le_bytes()); // DF_1_PIE
    }
    data
}

#[test]
fn musl_session_rejects_dynamic_and_incomplete_linux_inputs_before_export() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    for (target, arch) in [(LINUX, 62), ("aarch64-unknown-linux-musl", 183)] {
        let encode = |input: &[u8], name: &str| {
            fs::write(root.join("helper"), input).unwrap();
            Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
                .current_dir(root)
                .args(["computer", target, "helper", name])
                .output()
                .unwrap()
        };
        let reject = |data: &[u8]| {
            let result = encode(data, "bad.tbnd");
            assert_eq!(result.status.code(), Some(1));
            assert!(result.stdout.is_empty());
            assert!(!root.join("bad.tbnd").exists());
        };
        for pie in [true, false] {
            let data = linux_header(arch, pie);
            assert!(
                encode(&data, &format!("{arch}-{pie}.tbnd"))
                    .status
                    .success()
            );
            for n in [19, 63, 119, 175, 383] {
                reject(&data[..n]);
            }
            let mut interpreter = data;
            // Keep PT_DYNAMIC intact. Only PT_INTERP should disqualify this image.
            let pos = 64 + usize::from(data[56]) * 56;
            interpreter[56] += 1;
            interpreter[pos] = 3;
            interpreter[pos + 8..pos + 16].copy_from_slice(&280u64.to_le_bytes());
            let loader = b"/lib/ld-linux.so.2\0";
            interpreter[pos + 32] = loader.len() as u8;
            interpreter[280..280 + loader.len()].copy_from_slice(loader);
            reject(&interpreter);
            for offset in [32, 72, 96] {
                let mut invalid = data;
                invalid[offset..offset + 8].fill(255);
                reject(&invalid);
            }
            let mut no_exec = data;
            no_exec[68] = 4;
            reject(&no_exec);
        }
        let mut duplicate = linux_header(arch, true);
        duplicate[56] = 3;
        duplicate.copy_within(120..176, 176);
        reject(&duplicate);
        let mut many = linux_header(arch, false).to_vec();
        many.resize(64 + 1025 * 56, 0);
        many[56..58].copy_from_slice(&1025u16.to_le_bytes());
        reject(&many);
        for (offset, value) in [
            (248, 1),  // DT_NEEDED without PT_INTERP
            (243, 0),  // shared object without DF_1_PIE
            (152, 16), // missing DT_NULL
            (152, 33), // partial dynamic entry
            (129, 1),  // table outside the file
        ] {
            let mut invalid = linux_header(arch, true);
            invalid[offset] = value;
            reject(&invalid);
        }
    }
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
        let mut header = [0u8; 384];
        match arch {
            62 | 183 => header = linux_header(arch, arch == 62),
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
        let actions = || {
            Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
                .current_dir(root)
                .args(["computer-actions", target, "input", "action.tbnd"])
                .output()
                .unwrap()
        };
        assert!(!actions().status.success());
        let windows = b"talos-computer/windows-actions/0.2.0".as_slice();
        let linux = b"talos-computer/linux-actions/0.2.0".as_slice();
        let macos = b"talos-computer/macos-actions/0.2.0".as_slice();
        for (labels, valid) in [
            (vec![windows, linux], false),
            (vec![windows, macos], false),
            (vec![linux, macos], false),
            (vec![windows, macos, linux], false),
            (vec![macos], target.ends_with("-apple-darwin")),
            (vec![windows], arch == 0),
            (vec![linux], matches!(arch, 62 | 183)),
        ] {
            let mut marked = header.to_vec();
            marked.extend(labels.concat());
            fs::write(root.join("input"), marked).unwrap();
            assert!(!encode(target, "bad.tbnd").status.success());
            assert_eq!(actions().status.success(), valid);
            let action = root.join("action.tbnd");
            if valid {
                let bytes = fs::read(&action).unwrap();
                let size = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
                let manifest = std::str::from_utf8(&bytes[16..16 + size]).unwrap();
                assert!(manifest.contains("version = \"0.2.0\""));
                assert!(manifest.contains("capability_version = \"1.0.0\""));
                assert!(!actions().status.success());
                fs::remove_file(action).unwrap();
            } else {
                assert!(!action.exists());
            }
        }
    }
}

#[test]
fn browser_package_is_a_separate_static_linux_profile() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    let encode = |cmd: &str, target: &str, input: &[u8], name: &str| {
        fs::write(root.join("helper"), input).unwrap();
        Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
            .current_dir(root)
            .args([cmd, target, "helper", name])
            .output()
            .unwrap()
    };
    let data = linux_header(62, true);
    let mut labelled = data.to_vec();
    labelled.extend_from_slice(b"talos-browser/qualification/replace");
    for (cmd, target, input) in [
        ("browser", "x86_64-unknown-linux-gnu", data.as_slice()),
        ("browser", "aarch64-unknown-linux-musl", data.as_slice()),
        ("browser", LINUX, &linux_header(183, false)),
        ("browser", LINUX, b"invalid"),
        ("browser", LINUX, &labelled),
        ("browser-qualification", LINUX, &data),
    ] {
        assert_eq!(
            encode(cmd, target, input, "bad.tbnd").status.code(),
            Some(1)
        );
        assert!(!root.join("bad.tbnd").exists());
    }

    let notices = include_bytes!("../../browser/THIRD-PARTY-NOTICES.txt");
    for (command, bytes) in [
        ("browser", data.as_slice()),
        ("browser-qualification", &labelled),
    ] {
        let name = format!("{command}.tbnd");
        assert!(encode(command, LINUX, bytes, &name).status.success());
        let raw = fs::read(root.join(&name)).unwrap();
        assert!(!encode(command, LINUX, bytes, &name).status.success());
        assert_eq!(fs::read(root.join(&name)).unwrap(), raw);
        let len = u32::from_le_bytes(raw[8..12].try_into().unwrap()) as usize;
        let manifest = std::str::from_utf8(&raw[16..16 + len]).unwrap();
        assert_eq!(manifest.matches("id = \"talos-browser\"").count(), 2);
        assert!(manifest.contains("capability = \"browser\"\ncapability_version = \"2.0.0\""));
        assert!(manifest.contains("entry = \"plugins/talos-browser/helper\""));
        for input in [bytes, notices.as_slice()] {
            assert!(manifest.contains(&format!("sha256:{}", hex::encode(Sha256::digest(input)))));
        }
    }
}
