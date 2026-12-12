//! Official portable distribution of the two independently built guests (ADR-116).

use super::digest;
use std::error::Error;
use std::fs::File;
use std::io::{Cursor, Write};
use std::path::Path;
use zip::{CompressionMethod, DateTime, ZipWriter, write::SimpleFileOptions};

const LICENSE: &[u8] = include_bytes!("../../LICENSE");
const NOTICES: &[u8] = include_bytes!("../../THIRD-PARTY-NOTICES.txt");

pub(super) fn package(rust: &Path, python: &Path, output: &Path) -> Result<(), Box<dyn Error>> {
    let rust = super::read_guest(rust).map_err(|e| format!("rust: {e}"))?;
    let python = super::read_guest(python).map_err(|e| format!("python: {e}"))?;
    if rust == python {
        return Err("duplicate provider bytes".into());
    }
    let bytes = std::panic::catch_unwind(|| encode(&rust, &python, env!("CARGO_PKG_VERSION")))
        .map_err(|_| "ZIP packaging panicked")??;
    let digest = digest(&bytes);
    let mut file = File::create_new(output)?;
    file.write_all(&bytes)
        .and_then(|()| file.sync_all())
        .map_err(|error| format!("incomplete archive at {}: {error}", output.display()))?;
    println!("{} {} bytes {digest}", output.display(), bytes.len());
    Ok(())
}

pub(super) fn encode(rust: &[u8], python: &[u8], version: &str) -> zip::result::ZipResult<Vec<u8>> {
    let mut manifest = format!(
        r#"schema_version = 2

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
digest = "{}"
"#,
            digest(bytes)
        ));
        entries.push((entry, bytes));
    }
    for (entry, bytes) in [
        ("assets/license", LICENSE),
        ("assets/third-party-notices.txt", NOTICES),
    ] {
        manifest.push_str(&format!(
            "\n[[assets]]\nentry = \"{entry}\"\ndigest = \"{}\"\n",
            digest(bytes)
        ));
        entries.push((entry.to_owned(), bytes));
    }

    let mut writer = ZipWriter::new(Cursor::new(Vec::new()));
    let options = SimpleFileOptions::default()
        .last_modified_time(DateTime::default())
        .unix_permissions(0o644)
        .compression_method(CompressionMethod::Deflated)
        .compression_level(Some(6));
    writer.start_file("manifest.toml", options)?;
    writer.write_all(manifest.as_bytes())?;
    for (entry, bytes) in entries {
        writer.start_file(entry, options)?;
        writer.write_all(bytes)?;
    }
    Ok(writer.finish()?.into_inner())
}
