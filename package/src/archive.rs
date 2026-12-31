//! One independently built guest or native helper per TBND.

use super::digest;
use std::error::Error;
use std::fs::File;
use std::io::Write;
use std::path::Path;
use zstd_pure_rs::prelude::{ERR_isError, ZSTD_compress, ZSTD_compressBound};

mod linux;

const LICENSE: &[u8] = include_bytes!("../../LICENSE");
const FIXTURE_NOTICES: &[u8] = include_bytes!("../COMPUTER-FIXTURE-NOTICES.txt");
pub(super) const FIXTURE_ASSETS_LEN: usize = LICENSE.len() + FIXTURE_NOTICES.len();
const NOTICES: &[u8] = include_bytes!("../../THIRD-PARTY-NOTICES.txt");
pub(super) const LANGUAGE_ASSETS_LEN: usize = LICENSE.len() + NOTICES.len();

fn valid_id(value: &str) -> bool {
    let bytes = value.as_bytes();
    bytes.len() <= 64
        && bytes.first().is_some_and(u8::is_ascii_alphanumeric)
        && bytes
            .iter()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b"-_".contains(b))
        && !matches!(value, "con" | "prn" | "aux" | "nul")
        && !matches!(
            bytes,
            [b'c', b'o', b'm', b'1'..=b'9'] | [b'l', b'p', b't', b'1'..=b'9']
        )
}

pub(super) fn author_identity(id: &str, language: &str) -> Result<(), Box<dyn Error>> {
    if !valid_id(id)
        || matches!(
            id,
            "com0" | "lpt0" | "talos-language-rust" | "talos-language-python" | "talos-languages"
        )
    {
        return Err("invalid or reserved author bundle ID".into());
    }
    // Decision 005 pins the host's LanguageId aliases. Unknown canonical IDs are valid.
    if !valid_id(language)
        || matches!(
            language,
            "sh" | "zsh"
                | "cs"
                | "cc"
                | "cxx"
                | "js"
                | "jsx"
                | "md"
                | "py"
                | "rs"
                | "ts"
                | "tsx"
                | "yml"
        )
    {
        return Err("expected a canonical language ID".into());
    }
    Ok(())
}

pub(super) fn author_archive(
    id: &str,
    language: &str,
    version: &str,
    module: &Path,
    license: &Path,
    notices: &Path,
    output: &Path,
) -> Result<(), Box<dyn Error>> {
    author_identity(id, language)?;
    super::check_version(version)?;
    write_archive(output, || {
        let guest = super::read_guest(module)?;
        let license = super::read_input(license, 64)?;
        let notices = super::read_input(notices, 64)?;
        encode_archive(id, language, &guest, version, &license, &notices)
    })
}

pub(super) fn package(
    language: &str,
    artifact: &Path,
    output: &Path,
) -> Result<(), Box<dyn Error>> {
    let version = super::package_version(language)?;
    write_archive(output, || {
        let guest = super::read_guest(artifact).map_err(|e| format!("{language}: {e}"))?;
        encode(language, &guest, version)
    })
}

/// Supported Computer targets in the order of the signer's independent build records.
pub(super) const COMPUTER_TARGETS: [&str; 5] = [
    "x86_64-unknown-linux-musl",
    "aarch64-unknown-linux-musl",
    "x86_64-pc-windows-msvc",
    "aarch64-apple-darwin",
    "x86_64-apple-darwin",
];

/// Package previously tested bytes. The Kit checks the executable header.
pub(super) fn computer_fixture(
    target: &str,
    input: &Path,
    output: &Path,
) -> Result<(), Box<dyn Error>> {
    write_archive(output, || {
        encode_fixture(target, &super::read_input(input, 64)?, "0.1.0")
    })
}

pub(super) fn encode_fixture(
    target: &str,
    bytes: &[u8],
    version: &str,
) -> Result<Vec<u8>, Box<dyn Error>> {
    if !COMPUTER_TARGETS.contains(&target) {
        return Err("unsupported Computer fixture target".into());
    }
    encode_native(
        target,
        bytes,
        version,
        "talos-computer-fixture",
        "test.computer",
        "1.0.0",
        FIXTURE_NOTICES,
    )
}

// Reject accidental cross-packaging early. The Kit independently checks the carrier.
fn native_notices(target: &str, bytes: &[u8]) -> Option<&'static [u8]> {
    let word = |offset: usize| {
        let four = bytes.get(offset..offset.checked_add(4)?)?;
        Some(u32::from_le_bytes(four.try_into().ok()?))
    };
    if !COMPUTER_TARGETS.contains(&target) {
        return None;
    }
    let intel = target.starts_with("x86_64-");
    let notices: &[u8] = if target.ends_with("-linux-musl") {
        linux::static_executable(bytes, if intel { 62 } else { 183 })?;
        include_bytes!("../COMPUTER-LINUX-NOTICES.txt")
    } else if target.ends_with("-apple-darwin") {
        let cpu = if intel { 0x01000007 } else { 0x0100000c };
        if word(0)? != 0xfeedfacf || word(4)? != cpu || word(12)? != 2 {
            return None;
        }
        include_bytes!("../COMPUTER-MACOS-NOTICES.txt")
    } else {
        let pe = word(60)? as usize;
        if !bytes.starts_with(b"MZ")
            || pe < 64
            || word(pe)? != 0x4550
            || word(pe + 4)? & 0xffff != 0x8664
            || word(pe + 24)? & 0xffff != 0x20b
        {
            return None;
        }
        include_bytes!("../COMPUTER-WINDOWS-NOTICES.txt")
    };
    Some(notices)
}

#[derive(PartialEq, Eq)]
pub(super) enum ComputerProfile {
    Legacy,
    Actions,
    Visual,
}

fn matches_profile(bytes: &[u8], target: &str, profile: &ComputerProfile) -> bool {
    let has = |label: &[u8]| bytes.windows(label.len()).any(|part| part == label);
    // A retired test label is not an unmarked legacy executable.
    if has(b"talos-computer/x11-visual/0.2.0") || has(b"talos-computer/macos-visual/0.2.0") {
        return false;
    }
    let markers = [
        has(b"talos-computer/windows-actions/0.2.0"),
        has(b"talos-computer/linux-actions/0.2.0"),
        has(b"talos-computer/macos-actions/0.2.0"),
        has(b"talos-computer/macos-actions-visual/0.2.0"),
        has(b"talos-computer/linux-visual/0.2.0"),
    ];
    match profile {
        ComputerProfile::Legacy => markers == [false; 5],
        ComputerProfile::Actions => {
            let known = [
                target == "x86_64-pc-windows-msvc",
                target.ends_with("-linux-musl"),
                target.ends_with("-apple-darwin"),
                false,
                false,
            ];
            known.contains(&true) && markers == known
        }
        ComputerProfile::Visual => {
            target.ends_with("-apple-darwin") && markers == [false, false, false, true, false]
                || target.ends_with("-linux-musl") && markers == [false, false, false, false, true]
        }
    }
}

#[test]
fn keep_visual_candidates_out_of_semantic_and_legacy_profiles() {
    use ComputerProfile::*;
    let mac = "aarch64-apple-darwin";
    let visual = b"talos-computer/macos-actions-visual/0.2.0";
    let actions = b"talos-computer/macos-actions/0.2.0";
    let mixed = [visual.as_slice(), actions.as_slice()].concat();
    for profile in [Legacy, Actions, Visual] {
        let linux = b"talos-computer/linux-visual/0.2.0";
        assert!(!matches_profile(
            b"talos-computer/x11-visual/0.2.0",
            "x86_64-unknown-linux-musl",
            &profile
        ));
        assert!(!matches_profile(
            b"talos-computer/macos-visual/0.2.0",
            mac,
            &profile
        ));
        assert_eq!(
            matches_profile(linux, "aarch64-unknown-linux-musl", &profile),
            profile == Visual
        );
        assert!(!matches_profile(linux, mac, &profile));
        assert_eq!(matches_profile(visual, mac, &profile), profile == Visual);
        assert_eq!(matches_profile(actions, mac, &profile), profile == Actions);
        assert_eq!(matches_profile(b"", mac, &profile), profile == Legacy);
        assert!(!matches_profile(&mixed, mac, &profile));
        assert!(!matches_profile(
            visual,
            "x86_64-unknown-linux-musl",
            &profile
        ));
    }
}

/// Package the selected native build. This does not confer execution rights.
pub(super) fn computer(
    target: &str,
    input: &Path,
    output: &Path,
    profile: ComputerProfile,
) -> Result<(), Box<dyn Error>> {
    write_archive(output, || {
        let bytes = super::read_input(input, 64)?;
        let notices = native_notices(target, &bytes)
            .ok_or("unsupported or mismatched native Computer target")?;
        if !matches_profile(&bytes, target, &profile) {
            return Err("Computer build profile mismatch".into());
        }
        let notices: &[u8] =
            if profile == ComputerProfile::Visual && target.ends_with("-linux-musl") {
                include_bytes!("../COMPUTER-LINUX-VISUAL-NOTICES.txt")
            } else {
                notices
            };
        encode_native(
            target,
            &bytes,
            if profile == ComputerProfile::Legacy {
                "0.1.0"
            } else {
                "0.2.0"
            },
            "talos-computer",
            "computer",
            "1.0.0",
            notices,
        )
    })
}

/// A separate command prevents accidentally using the labelled fault builds
/// as candidates. Only the build record can establish source and provenance.
pub(super) fn browser(
    target: &str,
    input: &Path,
    output: &Path,
    qualification: bool,
) -> Result<(), Box<dyn Error>> {
    write_archive(output, || {
        if target != "x86_64-unknown-linux-musl" {
            return Err("unsupported native Browser target".into());
        }
        let bytes = super::read_input(input, 64)?;
        linux::static_executable(&bytes, 62).ok_or("invalid Browser executable")?;
        let label = b"talos-browser/qualification/";
        if bytes.windows(label.len()).any(|item| item == label) != qualification {
            return Err("Browser qualification marker mismatch".into());
        }
        encode_native(
            target,
            &bytes,
            "0.1.0",
            "talos-browser",
            "browser",
            "2.0.0",
            include_bytes!("../../browser/THIRD-PARTY-NOTICES.txt"),
        )
    })
}

fn encode_native(
    target: &str,
    bytes: &[u8],
    version: &str,
    id: &str,
    capability: &str,
    capability_version: &str,
    notices: &[u8],
) -> Result<Vec<u8>, Box<dyn Error>> {
    let suffix = if target.ends_with("-msvc") {
        ".exe"
    } else {
        ""
    };
    let entry = format!("plugins/{id}/helper{suffix}");
    let mut manifest = format!(
        r#"schema_version = 4

[bundle]
id = "{id}"
version = "{version}"
host_protocol_min = 1
host_protocol_max = 1
target = "{target}"

[[components]]
id = "{id}"
capability = "{capability}"
capability_version = "{capability_version}"
carrier = "helper"
abi = 1
target = "{target}"
entry = "{entry}"
size = {}
digest = "{}"
"#,
        bytes.len(),
        digest(bytes)
    );
    append_assets(
        &mut manifest,
        (LICENSE.len(), digest(LICENSE)),
        (notices.len(), digest(notices)),
    );
    encode_tbnd(&manifest, entry, bytes, LICENSE, notices)
}

fn write_archive(
    output: &Path,
    build: impl FnOnce() -> Result<Vec<u8>, Box<dyn Error>> + std::panic::UnwindSafe,
) -> Result<(), Box<dyn Error>> {
    if output.extension().is_none_or(|s| s != "tbnd") {
        return Err("expected a new .tbnd file".into());
    }
    let bytes = std::panic::catch_unwind(build).map_err(|_| "TBND packaging panicked")??;
    let digest = digest(&bytes);
    let mut file = File::create_new(output)?;
    file.write_all(&bytes)
        .and_then(|()| file.sync_all())
        .map_err(|error| format!("incomplete archive at {}: {error}", output.display()))?;
    println!("{} {} bytes {digest}", output.display(), bytes.len());
    Ok(())
}

pub(super) fn encode(
    language: &str,
    bytes: &[u8],
    version: &str,
) -> Result<Vec<u8>, Box<dyn Error>> {
    let id = format!("talos-language-{language}");
    if let Some(local) = super::local_language::lookup(language) {
        let notices = local.notices.join("\n");
        return encode_archive(&id, language, bytes, version, LICENSE, notices.as_bytes());
    }
    encode_archive(&id, language, bytes, version, LICENSE, NOTICES)
}

fn encode_archive(
    id: &str,
    language: &str,
    bytes: &[u8],
    version: &str,
    license: &[u8],
    notices: &[u8],
) -> Result<Vec<u8>, Box<dyn Error>> {
    let info = |b: &[u8]| (b.len(), digest(b));
    let manifest = author_manifest(
        id,
        language,
        version,
        [info(bytes), info(license), info(notices)],
    );
    encode_tbnd(
        &manifest,
        format!("plugins/{id}/provider.wasm"),
        bytes,
        license,
        notices,
    )
}

fn encode_tbnd(
    manifest: &str,
    entry: String,
    bytes: &[u8],
    license: &[u8],
    notices: &[u8],
) -> Result<Vec<u8>, Box<dyn Error>> {
    let mut entries = [
        (entry, bytes),
        ("assets/license".to_owned(), license),
        ("assets/third-party-notices.txt".to_owned(), notices),
    ];

    // Paths are fixed ASCII. Payload order is independent of declaration order.
    entries.sort_unstable_by(|a, b| a.0.cmp(&b.0));
    if manifest.len() > 1024 * 1024
        || entries
            .iter()
            .any(|(_, bytes)| bytes.len() > 64 * 1024 * 1024)
    {
        return Err("TBND entry too large".into());
    }
    let total = entries.iter().map(|(_, bytes)| bytes.len()).sum::<usize>();
    if total + manifest.len() > 256 * 1024 * 1024 {
        return Err("TBND contents too large".into());
    }
    let mut data = Vec::with_capacity(total);
    for (_, bytes) in entries {
        data.extend_from_slice(bytes);
    }

    let start = 16 + manifest.len();
    let mut file = Vec::with_capacity(start + ZSTD_compressBound(total));
    file.extend_from_slice(b"TBND");
    file.extend_from_slice(&1u32.to_le_bytes());
    file.extend_from_slice(&u32::try_from(manifest.len())?.to_le_bytes());
    file.extend_from_slice(&[0; 4]);
    file.extend_from_slice(manifest.as_bytes());
    file.resize(start + ZSTD_compressBound(total), 0);
    let length = ZSTD_compress(&mut file[start..], &data, 9);
    if ERR_isError(length) || length == 0 || length > file.len() - start {
        return Err("TBND compression failed".into());
    }
    if start + length > 128 * 1024 * 1024 {
        return Err("TBND file too large".into());
    }
    file.truncate(start + length);
    file[12..16].copy_from_slice(&u32::try_from(length)?.to_le_bytes());
    Ok(file)
}

// A signing request accepts the exact manifest emitted by this producer.
pub(super) fn author_manifest(
    id: &str,
    language: &str,
    version: &str,
    [guest, license, notices]: [(usize, String); 3],
) -> String {
    let entry = format!("plugins/{id}/provider.wasm");
    let mut manifest = format!(
        r#"schema_version = 3

[bundle]
id = "{id}"
version = "{version}"
host_protocol_min = 1
host_protocol_max = 1

[[components]]
id = "{id}"
capability = "language.{language}"
capability_version = "1.0.0"
carrier = "wasm"
abi = 2
target = "portable"
entry = "{entry}"
size = {}
digest = "{}"
"#,
        guest.0, guest.1
    );
    append_assets(&mut manifest, license, notices);
    manifest
}

fn append_assets(manifest: &mut String, license: (usize, String), notices: (usize, String)) {
    for (entry, (size, hash)) in [
        ("assets/license", license),
        ("assets/third-party-notices.txt", notices),
    ] {
        manifest.push_str(&format!(
            "\n[[assets]]\nentry = \"{entry}\"\nsize = {}\ndigest = \"{}\"\n",
            size, hash
        ));
    }
}
