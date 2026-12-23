//! Native builds reach the signer only as data and independent receipts.
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::{Path, PathBuf},
    process::Command,
};

const SOURCE: &str = "0123456789012345678901234567890123456789";
const TARGETS: [&str; 5] = [
    "x86_64-unknown-linux-musl",
    "aarch64-unknown-linux-musl",
    "x86_64-pc-windows-msvc",
    "aarch64-apple-darwin",
    "x86_64-apple-darwin",
];

fn sha(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

fn unsigned(root: &Path, target: &str) -> PathBuf {
    root.join("inputs")
        .join(format!("computer-fixture-{target}"))
        .join(format!("talos-computer-fixture-0.1.0-{target}.tbnd"))
}

fn build() -> (tempfile::TempDir, String) {
    let dir = tempfile::tempdir().unwrap();
    let mut record = String::new();
    for target in TARGETS {
        let path = unsigned(dir.path(), target);
        fs::create_dir_all(path.parent().unwrap()).unwrap();
        // Deliberately inert. Native CI separately tests each locally built helper.
        fs::write(dir.path().join("fixture"), target).unwrap();
        let out = Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
            .current_dir(dir.path())
            .args(["computer-fixture", target, "fixture"])
            .arg(&path)
            .output()
            .unwrap();
        assert!(out.status.success());
        let bytes = fs::read(path).unwrap();
        record.push_str(&format!(
            "{SOURCE} 100 1 {target} {} {} {} {}\n",
            sha(target.as_bytes()),
            target.len(),
            sha(&bytes),
            bytes.len()
        ));
    }
    fs::write(dir.path().join("record"), &record).unwrap();
    (dir, record)
}

fn sign(root: &Path, output: &str, ok: bool) -> String {
    let res = Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
        .current_dir(root)
        .args([
            "sign-computer-fixtures",
            SOURCE,
            "100",
            "1",
            "record",
            "inputs",
            output,
        ])
        .output()
        .unwrap();
    assert_eq!(res.status.code(), Some(if ok { 0 } else { 1 }), "{res:?}");
    if !ok {
        assert!(res.stdout.is_empty());
        assert!(!String::from_utf8_lossy(&res.stderr).contains("panic"));
        if output == "rejected" {
            assert!(!root.join(output).exists());
        }
    }
    String::from_utf8(res.stdout).unwrap()
}

#[test]
fn fresh_roots_cover_both_versions_of_every_tested_input() {
    let (dir, _) = build();
    let root = dir.path();
    let mut pins = Vec::new();
    for output in ["first", "second"] {
        let log = sign(root, output, true);
        let repo = root.join(output);
        let metadata = repo.join("metadata");
        let targets = repo.join("targets");
        assert_eq!(fs::read_dir(&repo).unwrap().count(), 2);
        assert_eq!(fs::read_dir(&metadata).unwrap().count(), 4);
        assert_eq!(fs::read_dir(&targets).unwrap().count(), 2 * TARGETS.len());
        let pin = sha(&fs::read(metadata.join("1.root.json")).unwrap());
        assert!(log.contains(&pin));
        pins.push(pin);
        let index: Value =
            serde_json::from_slice(&fs::read(metadata.join("1.targets.json")).unwrap()).unwrap();
        let entries = index["signed"]["targets"].as_object().unwrap();
        assert_eq!(entries.len(), 2 * TARGETS.len());
        for target in TARGETS {
            let mut original = fs::read(unsigned(root, target)).unwrap();
            for v in ["0.1.0", "0.1.1"] {
                let name = format!("talos-computer-fixture-{v}-{target}.tbnd");
                let item = &entries[&name];
                assert_eq!(
                    item["custom"],
                    serde_json::json!({"bundle_id":"talos-computer-fixture","schema_version":2,"target":target,"version":v})
                );
                let hash = sha(&original);
                assert_eq!(item["hashes"]["sha256"], hash);
                assert_eq!(item["length"], original.len());
                assert_eq!(
                    fs::read(targets.join(format!("{hash}.{name}"))).unwrap(),
                    original
                );
                // The synthetic upgrade changes just the manifest version.
                if v == "0.1.0" {
                    let pos = original.windows(5).position(|v| v == b"0.1.0").unwrap();
                    original[pos + 4] = b'1';
                }
            }
        }
    }
    assert_ne!(pins[0], pins[1]);
    sign(root, "first", false);
    assert_eq!(
        sha(&fs::read(root.join("first/metadata/1.root.json")).unwrap()),
        pins[0]
    );
    fs::create_dir(root.join("empty")).unwrap();
    sign(root, "empty", false);
    assert_eq!(fs::read_dir(root.join("empty")).unwrap().count(), 0);
}

#[test]
fn rejects_substituted_builds_and_malformed_or_incomplete_records() {
    let (dir, record) = build();
    let root = dir.path();
    let first = record.lines().next().unwrap();
    let rows: Vec<_> = record.lines().collect();
    // Same OS, different CPU. Never swap the two Linux receipts.
    let mut crossed = rows.clone();
    crossed.swap(0, 1);
    let mut fresh_attempt = rows.clone();
    let last = rows[TARGETS.len() - 1].replace(" 100 1 ", " 100 2 ");
    fresh_attempt[TARGETS.len() - 1] = &last;
    for bad in [
        format!("{}\n", crossed.join("\n")),
        format!("{}\n", fresh_attempt.join("\n")),
        format!("{}\n", rows[..3].join("\n")),
        record.replace(rows[TARGETS.len() - 1], rows[0]),
        record.replacen(SOURCE, &"a".repeat(40), 1),
        record.replacen(" 100 1 ", " 101 1 ", 1),
        record.replacen(" 100 1 ", " 100 2 ", 1),
        record.replace(TARGETS[1], TARGETS[0]),
        record.replace(TARGETS[0], "x86_64-unknown-linux-gnu"),
        record.replace(&sha(TARGETS[0].as_bytes()), &"0".repeat(64)),
        record.replace(&format!(" {} ", TARGETS[0].len()), " 67108865 "),
        record.replacen(first, "", 1),
        format!("{record}{first}\n"),
        record.trim_end().to_owned(),
        "a".repeat(2049),
    ] {
        fs::write(root.join("record"), bad).unwrap();
        sign(root, "rejected", false);
    }
}

#[test]
fn rejects_even_rehashed_changes_to_identity_version_and_payload() {
    let (dir, record) = build();
    let root = dir.path();
    let path = unsigned(root, TARGETS[0]);
    let original = fs::read(&path).unwrap();
    for marker in [
        b"0.1.0".as_slice(),
        b"test.computer",
        b"schema_version",
        b"assets/license",
        b"helper",
        TARGETS[0].as_bytes(),
        b"TBND",
        b"\x28\xb5\x2f\xfd",
    ] {
        let mut changed = original.clone();
        let pos = changed
            .windows(marker.len())
            .position(|w| w == marker)
            .unwrap();
        changed[pos] ^= 1;
        fs::write(&path, &changed).unwrap();
        fs::write(
            root.join("record"),
            record.replace(&sha(&original), &sha(&changed)),
        )
        .unwrap();
        sign(root, "rejected", false);
    }
    fs::write(root.join("record"), record).unwrap();
    fs::write(&path, b"changed").unwrap();
    sign(root, "rejected", false);
    fs::File::create(&path)
        .unwrap()
        .set_len(128 * 1024 * 1024 + 1)
        .unwrap();
    sign(root, "rejected", false);
    fs::remove_file(&path).unwrap();
    sign(root, "rejected", false);
    fs::create_dir(&path).unwrap();
    sign(root, "rejected", false);
}

#[test]
fn rejects_extra_and_linked_inputs() {
    let (dir, _) = build();
    let root = dir.path();
    let first = unsigned(root, TARGETS[0]);
    for path in [root.join("inputs/extra"), first.with_extension("copy")] {
        fs::write(&path, "extra").unwrap();
        sign(root, "rejected", false);
        fs::remove_file(path).unwrap();
    }
    #[cfg(unix)]
    {
        let moved = root.join("moved");
        for path in [
            &first,
            &root.join("record"),
            first.parent().unwrap(),
            &root.join("inputs"),
        ] {
            fs::rename(path, &moved).unwrap();
            std::os::unix::fs::symlink(&moved, path).unwrap();
            sign(root, "rejected", false);
            fs::remove_file(path).unwrap();
            fs::rename(&moved, path).unwrap();
        }
    }
    for input in [first, root.join("record")] {
        let alias = root.join("second-link");
        fs::hard_link(input, &alias).unwrap();
        sign(root, "rejected", false);
        fs::remove_file(alias).unwrap();
    }
}
