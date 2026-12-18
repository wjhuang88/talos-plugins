//! Validate public author inputs before deriving any output.
use super::{Plan, Publisher, Result};
use crate::{archive, candidate::Artifact, check_version};
use serde::{Serialize, de::DeserializeOwned};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, File},
    io::Read,
    path::Path,
};
use zstd_pure_rs::prelude::{
    ZSTD_FrameHeader, ZSTD_decompress, ZSTD_findFrameCompressedSize, ZSTD_getFrameHeader,
};

pub(super) const MIB: usize = 1024 * 1024;
pub(super) const HISTORY: usize = 4096;

pub(super) type Reader = fn(&Path, usize) -> Result<Vec<u8>>;

pub(super) fn regular(path: &Path, max: usize) -> Result<Vec<u8>> {
    if !path.symlink_metadata()?.is_file() {
        return Err("expected a regular input file".into());
    }
    let file = File::open(path)?;
    let info = file.metadata()?;
    if !info.is_file() || !(1..=max as u64).contains(&info.len()) {
        return Err("invalid input length or type".into());
    }
    let mut data = Vec::with_capacity(info.len() as usize);
    file.take(info.len() + 1).read_to_end(&mut data)?;
    if data.len() as u64 != info.len() {
        return Err("file changed while reading".into());
    }
    Ok(data)
}

pub(super) fn decode<T: DeserializeOwned + Serialize>(bytes: &[u8]) -> Result<T> {
    let parsed: T = serde_json::from_slice(bytes).map_err(|_| "invalid publisher document")?;
    // Round trip the closed document, including maps, to catch duplicate keys,
    // omitted nulls, alternate escapes and arrays masquerading as objects.
    if super::canonical(&serde_json::to_value(&parsed)?) != bytes {
        return Err("expected canonical publisher JSON".into());
    }
    Ok(parsed)
}

pub(super) fn hex32(value: &str) -> Result<[u8; 32]> {
    let mut bytes = [0; 32];
    hex::decode_to_slice(value, &mut bytes).map_err(|_| "expected 32 bytes of hex")?;
    if hex::encode(bytes) != value {
        return Err("expected lowercase hex".into());
    }
    Ok(bytes)
}

pub(super) fn directory(path: &Path) -> Result<()> {
    if !path.symlink_metadata()?.is_dir() {
        return Err("expected a directory without a link".into());
    }
    Ok(())
}

pub(super) fn names(path: &Path, max: usize) -> Result<BTreeSet<String>> {
    directory(path)?;
    let mut entries = BTreeSet::new();
    for entry in fs::read_dir(path)? {
        let entry = entry?;
        if entries.len() >= max
            || !entries.insert(
                entry
                    .file_name()
                    .into_string()
                    .map_err(|_| "invalid filename")?,
            )
        {
            return Err("unexpected files in directory".into());
        }
    }
    Ok(entries)
}

pub(super) fn versions(versions: &BTreeMap<String, String>, limit: usize) -> Result<()> {
    if versions.len() > limit {
        return Err("too many release identities".into());
    }
    for (version, sha) in versions {
        check_version(version)?;
        hex32(sha)?;
    }
    Ok(())
}

pub(super) fn artifacts(
    read: Reader,
    publisher: Publisher,
    plan: &Plan,
    dir: &Path,
    history: &super::Versions,
) -> Result<Vec<Artifact>> {
    versions(&plan.versions, 256)?;
    let mut entries = names(dir, plan.versions.len())?;
    let mut remaining = 256 * MIB;
    let mut files = Vec::new();
    for (version, sha) in &plan.versions {
        let id = &plan.bundle_id;
        let name = format!("{id}-{version}-portable.tbnd");
        if !entries.remove(&name) {
            return Err("missing eligible file".into());
        }
        let bytes = read(&dir.join(name), remaining.min(128 * MIB))?;
        remaining -= bytes.len();
        let file = Artifact::new(id, version, bytes);
        if file.record["hashes"]["sha256"] != *sha {
            return Err("file differs from reviewed digest".into());
        }
        // A retained release carries the notices of its own build. Only a byte-for-byte
        // match to the independently pinned history qualifies for that exception.
        let new_release = publisher == Publisher::Release && history.get(version) != Some(sha);
        check_tbnd(new_release, &file.bytes, id, &plan.language, version)?;
        files.push(file);
    }
    Ok(files)
}

// The Kit checks the decompressed content and the guest. Bind that reviewed
// digest to this producer's exact identity, declaration and frame boundaries.
fn check_tbnd(
    new_release: bool,
    bytes: &[u8],
    id: &str,
    language: &str,
    version: &str,
) -> Result<()> {
    if bytes.len() < 16 || &bytes[..8] != b"TBND\x01\0\0\0" {
        return Err("expected TBND v1".into());
    }
    let m = u32::from_le_bytes(bytes[8..12].try_into()?) as usize;
    let p = u32::from_le_bytes(bytes[12..16].try_into()?) as usize;
    if !(1..=MIB).contains(&m) || p < 5 || (16 + m).checked_add(p) != Some(bytes.len()) {
        return Err("invalid TBND lengths".into());
    }
    let manifest = std::str::from_utf8(&bytes[16..16 + m])?;
    let mut sizes = manifest.lines().filter_map(|l| l.strip_prefix("size = "));
    let mut hashes = manifest
        .lines()
        .filter_map(|l| l.strip_prefix("digest = \"sha256:"));
    let mut entry = |max| -> Result<(usize, String)> {
        let size = sizes
            .next()
            .ok_or("missing file length")?
            .parse::<usize>()?;
        let digest = hashes
            .next()
            .and_then(|s| s.strip_suffix('"'))
            .ok_or("missing digest")?;
        hex32(digest)?;
        if !(1..=max).contains(&size) {
            return Err("invalid entry length".into());
        }
        Ok((size, format!("sha256:{digest}")))
    };
    let files = [entry(16 * MIB)?, entry(64 * MIB)?, entry(64 * MIB)?];
    let total = files.iter().map(|item| item.0 as u64).sum::<u64>();
    let guest_size = files[0].0;
    if manifest != archive::author_manifest(id, language, version, files) {
        return Err("different author identity or unsupported manifest".into());
    }
    let frame = &bytes[16 + m..];
    let mut header = ZSTD_FrameHeader::default();
    if !frame.starts_with(b"\x28\xb5\x2f\xfd")
        || frame[4] & 0x1f != 0
        || ZSTD_getFrameHeader(&mut header, frame) != 0
        || header.windowSize > 8 * MIB as u64
        || header.frameContentSize != total
        || ZSTD_findFrameCompressedSize(frame) != frame.len()
    {
        return Err("invalid TBND frame".into());
    }
    if new_release {
        // Bound expansion before allocating. This producer sorts assets before the guest.
        let size = archive::LANGUAGE_ASSETS_LEN + guest_size;
        if total != size as u64 {
            return Err("incorrect release asset sizes".into());
        }
        let mut payload = vec![0; size];
        if ZSTD_decompress(&mut payload, frame) != size {
            return Err("invalid release payload".into());
        }
        let guest = &payload[archive::LANGUAGE_ASSETS_LEN..];
        crate::verify(guest)?;
        if archive::encode(language, guest, version)? != bytes {
            return Err("package differs from the canonical release build".into());
        }
    }
    Ok(())
}
