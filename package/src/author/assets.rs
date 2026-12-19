//! Map a verified language export to GitHub assets and back (decision 008).
use super::{
    Result, canonical, hash, input, output_parent, private_stage, require_new, write_checked,
};
use crate::candidate::read_unlinked;
use input::MIB;
use serde_json::{Value, json};
use std::{collections::BTreeMap, ffi::OsString, fs, path::Path};

mod download;
pub(super) use download::check_download;

type Inventory = BTreeMap<String, Value>;

fn digest(id: &str, files: &Inventory) -> String {
    hash(&canonical(
        &json!({"schema_version":1, "bundle_id":id, "files":files}),
    ))
}

fn entry(bytes: &[u8]) -> Value {
    json!({"length":bytes.len(), "sha256":hash(bytes)})
}

// Copy only the bytes already checked by the signer. Never traverse a private export for upload.
pub(super) fn stage<'a>(
    dir: &Path,
    id: &str,
    public: impl Iterator<Item = (String, &'a [u8])>,
) -> Result<String> {
    let flat = dir.join("assets");
    fs::create_dir(&flat)?;
    let mut files = Inventory::new();
    for (name, bytes) in public {
        write_checked(&flat.join(&name), bytes)?;
        files.insert(name, entry(bytes));
    }
    if input::names(&flat, files.len())?.iter().ne(files.keys()) {
        return Err("unexpected release assets".into());
    }
    Ok(digest(id, &files))
}

pub(super) fn check_dirs(path: &Path) -> Result<()> {
    // Inspect each prefix without a trailing separator, which can dereference a link.
    let mut prefix = std::path::PathBuf::new();
    for component in path.components() {
        prefix.push(component);
        if matches!(component, std::path::Component::Prefix(_)) {
            continue;
        }
        let dir = prefix.as_path();
        input::directory(dir)?;
        #[cfg(windows)]
        {
            use std::os::windows::fs::MetadataExt;
            if dir.symlink_metadata()?.file_attributes() & 0x400 != 0 {
                return Err("unexpected reparse point".into());
            }
        }
    }
    Ok(())
}

fn number(value: &str) -> Result<u64> {
    let n = value.parse::<u64>()?;
    if n == 0 || n.to_string() != value {
        return Err("invalid metadata version".into());
    }
    Ok(n)
}

// The independent inventory pin commits to the exact filenames and bytes, including
// the target set. Talos still checks the signatures, freshness and trusted history.
pub(super) fn restore(args: &[OsString]) -> Result<Value> {
    let [language, pin, assets, output] = args else {
        return Err("expected rust|python ASSETS_SHA256 ASSETS NEW_REPOSITORY".into());
    };
    let id = language_id(language)?;
    let pin = pin.to_str().ok_or("invalid assets digest")?;
    input::hex32(pin)?;
    let assets = Path::new(assets);
    let output = Path::new(output);
    check_dirs(assets)?;
    if let Some(dir) = output.parent() {
        check_dirs(dir)?;
    }
    let parent = output_parent(output, &[assets])?;
    let stage = private_stage(&parent)?;
    let checked = inspect(assets, id, pin, Some(stage.path()))?;
    require_new(output)?;
    fs::rename(stage.path(), output)?;
    let _ = stage.keep();
    Ok(
        json!({"assets_sha256":pin,"bundle_id":id,"version":checked.version,"targets":checked.targets}),
    )
}

fn language_id(language: &OsString) -> Result<&'static str> {
    match language.to_str() {
        Some("rust") => Ok("talos-language-rust"),
        Some("python") => Ok("talos-language-python"),
        _ => Err("expected rust or python".into()),
    }
}

struct Checked {
    version: u64,
    targets: usize,
    files: Inventory,
}

// Both commands must examine the same bytes. Only restoration has a private output directory.
fn inspect(assets: &Path, id: &str, pin: &str, destination: Option<&Path>) -> Result<Checked> {
    if let Some(dir) = destination {
        fs::create_dir(dir.join("metadata"))?;
        fs::create_dir(dir.join("targets"))?;
    }
    let names = input::names(assets, 33 + 3 + 256)?;
    let mut files = Inventory::new();
    let mut roots = 0;
    let mut remaining = 256 * MIB;
    let mut count = 0;
    let mut version = None;
    for name in &names {
        let source = assets.join(name);
        let bytes = if let Some(target) = name.strip_suffix("-portable.tbnd") {
            let (prefix, suffix) = target.split_once('.').ok_or("invalid target")?;
            let v = suffix
                .strip_prefix(id)
                .and_then(|s| s.strip_prefix('-'))
                .ok_or("unexpected language")?;
            crate::check_version(v)?;
            input::hex32(prefix)?;
            count += 1;
            if count > 256 {
                return Err("too many targets".into());
            }
            let bytes = read_unlinked(&source, remaining.min(128 * MIB))?;
            remaining -= bytes.len();
            if hash(&bytes) != prefix {
                return Err("target digest mismatch".into());
            }
            if let Some(dir) = destination {
                write_checked(&dir.join("targets").join(name), &bytes)?;
            }
            bytes
        } else {
            if let Some(s) = name.strip_suffix(".root.json") {
                if number(s)? > 33 {
                    return Err("root history too long".into());
                }
                roots += 1;
            } else if let Some(s) = name
                .strip_suffix(".targets.json")
                .or_else(|| name.strip_suffix(".snapshot.json"))
            {
                let n = number(s)?;
                if version.replace(n).is_some_and(|old| old != n) {
                    return Err("mixed metadata versions".into());
                }
            } else if name != "timestamp.json" {
                return Err("unexpected release asset".into());
            }
            let bytes = read_unlinked(&source, MIB)?;
            if let Some(dir) = destination {
                write_checked(&dir.join("metadata").join(name), &bytes)?;
            }
            bytes
        };
        files.insert(name.clone(), entry(&bytes));
    }
    let version = version.ok_or("missing metadata")?;
    if roots == 0
        || version < roots
        || !(1..=roots).all(|v| names.contains(&format!("{v}.root.json")))
        || !names.contains("timestamp.json")
        || !names.contains(&format!("{version}.snapshot.json"))
        || !names.contains(&format!("{version}.targets.json"))
        || digest(id, &files) != pin
    {
        return Err("release assets differ from reviewed inventory".into());
    }
    Ok(Checked {
        version,
        targets: count,
        files,
    })
}
