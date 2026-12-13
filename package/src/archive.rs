//! Official portable distribution of the two independently built guests (ADR-118).

use super::digest;
use std::error::Error;
use std::fs::File;
use std::io::Write;
use std::path::Path;
use zstd_pure_rs::prelude::{ERR_isError, ZSTD_compress, ZSTD_compressBound};

const LICENSE: &[u8] = include_bytes!("../../LICENSE");
const NOTICES: &[u8] = include_bytes!("../../THIRD-PARTY-NOTICES.txt");

pub(super) fn package(rust: &Path, python: &Path, output: &Path) -> Result<(), Box<dyn Error>> {
    if output.extension().is_none_or(|s| s != "tbnd") {
        return Err("expected a new .tbnd file".into());
    }
    let rust = super::read_guest(rust).map_err(|e| format!("rust: {e}"))?;
    let python = super::read_guest(python).map_err(|e| format!("python: {e}"))?;
    if rust == python {
        return Err("duplicate provider bytes".into());
    }
    let bytes = std::panic::catch_unwind(|| encode(&rust, &python, env!("CARGO_PKG_VERSION")))
        .map_err(|_| "TBND packaging panicked")??;
    let digest = digest(&bytes);
    let mut file = File::create_new(output)?;
    file.write_all(&bytes)
        .and_then(|()| file.sync_all())
        .map_err(|error| format!("incomplete archive at {}: {error}", output.display()))?;
    println!("{} {} bytes {digest}", output.display(), bytes.len());
    Ok(())
}

pub(super) fn encode(rust: &[u8], python: &[u8], version: &str) -> Result<Vec<u8>, Box<dyn Error>> {
    let mut manifest = format!(
        r#"schema_version = 3

[bundle]
id = "talos-languages"
version = "{version}"
host_protocol_min = 1
host_protocol_max = 1
"#
    );
    let mut entries = Vec::new();
    for (language, bytes) in [("rust", rust), ("python", python)] {
        let id = format!("talos-language-{language}");
        let entry = format!("plugins/{id}/provider.wasm");
        manifest.push_str(&format!(
            r#"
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
            bytes.len(),
            digest(bytes)
        ));
        entries.push((entry, bytes));
    }
    for (entry, bytes) in [
        ("assets/license", LICENSE),
        ("assets/third-party-notices.txt", NOTICES),
    ] {
        manifest.push_str(&format!(
            "\n[[assets]]\nentry = \"{entry}\"\nsize = {}\ndigest = \"{}\"\n",
            bytes.len(),
            digest(bytes)
        ));
        entries.push((entry.to_owned(), bytes));
    }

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
