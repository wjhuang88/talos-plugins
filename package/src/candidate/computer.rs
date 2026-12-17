//! Rehearse a single native repository from the three tested, unsigned packages.
use super::{Artifact, Result, hash, inventory, publish_files, require_new};
use crate::{archive, read_input};
use std::path::Path;
use zstd_pure_rs::prelude::{
    ZSTD_FrameHeader, ZSTD_decompress, ZSTD_findFrameCompressedSize, ZSTD_getFrameHeader,
};

const TARGETS: [&str; 3] = [
    "x86_64-unknown-linux-gnu",
    "x86_64-pc-windows-msvc",
    "aarch64-apple-darwin",
];
const ID: &str = "talos-computer-fixture";
const MIB: usize = 1024 * 1024;

fn read(path: &Path, limit: usize) -> Result<Vec<u8>> {
    let info = path.symlink_metadata()?;
    #[cfg(unix)]
    if std::os::unix::fs::MetadataExt::nlink(&info) != 1 {
        return Err("linked fixture input".into());
    }
    if info.len() > limit as u64 {
        return Err("oversized fixture input".into());
    }
    let bytes = read_input(path, limit.div_ceil(MIB) as u64)?;
    if bytes.len() as u64 != info.len() {
        return Err("fixture input size changed".into());
    }
    Ok(bytes)
}

// The encoder always writes both fixed assets before the helper. Limit the frame
// before decoding, then compare a complete re-encoding including those assets.
fn decode_payload(bytes: &[u8], length: usize) -> Result<Vec<u8>> {
    if bytes.len() < 16 || &bytes[..8] != b"TBND\x01\0\0\0" || !(1..=64 * MIB).contains(&length) {
        return Err("invalid Computer fixture".into());
    }
    let manifest = u32::from_le_bytes(bytes[8..12].try_into()?) as usize;
    let compressed = u32::from_le_bytes(bytes[12..16].try_into()?) as usize;
    if !(1..=MIB).contains(&manifest)
        || compressed < 5
        || (16 + manifest).checked_add(compressed) != Some(bytes.len())
    {
        return Err("invalid fixture lengths".into());
    }
    let frame = &bytes[16 + manifest..];
    let total = archive::FIXTURE_ASSETS_LEN + length;
    let mut header = ZSTD_FrameHeader::default();
    if !frame.starts_with(b"\x28\xb5\x2f\xfd")
        || frame[4] & 0x1f != 0
        || ZSTD_getFrameHeader(&mut header, frame) != 0
        || header.windowSize > 8 * MIB as u64
        || header.frameContentSize != total as u64
        || ZSTD_findFrameCompressedSize(frame) != frame.len()
    {
        return Err("invalid fixture frame".into());
    }
    let mut payload = vec![0; total];
    if ZSTD_decompress(&mut payload, frame) != total {
        return Err("invalid fixture payload".into());
    }
    Ok(payload)
}

fn positive(value: &str) -> bool {
    value
        .parse::<u64>()
        .is_ok_and(|n| n > 0 && n.to_string() == value)
}

pub(crate) fn publish(
    source: &str,
    run: &str,
    attempt: &str,
    record: &Path,
    inputs: &Path,
    output: &Path,
) -> Result<()> {
    require_new(output)?;
    if source.len() != 40
        || !source.bytes().all(|b| matches!(b, b'0'..=b'9'|b'a'..=b'f'))
        || !positive(run)
        || !positive(attempt)
    {
        return Err("expected a commit SHA, workflow run and attempt".into());
    }
    let rows = read(record, 1024)?;
    let mut lines = std::str::from_utf8(&rows)?.split('\n');
    let folder = |target: &str| format!("computer-fixture-{target}");
    inventory(inputs, TARGETS.map(folder))?;
    let mut files = Vec::with_capacity(6);
    for target in TARGETS {
        let dir = inputs.join(folder(target));
        let name = format!("{ID}-0.1.0-{target}.tbnd");
        inventory(&dir, [name.clone()])?;
        let row = lines.next().ok_or("missing native build record")?;
        let fields: Vec<_> = row.split(' ').collect();
        let [
            commit,
            run_id,
            run_attempt,
            triple,
            tested,
            size,
            digest,
            count,
        ] = fields.as_slice()
        else {
            return Err("invalid native build record".into());
        };
        if [*commit, *run_id, *run_attempt, *triple] != [source, run, attempt, target]
            || !positive(size)
        {
            return Err("different fixture build or target".into());
        }
        let bytes = read(&dir.join(name), 128 * MIB)?;
        if bytes.len().to_string() != *count || hash(&bytes) != *digest {
            return Err("unsigned package differs from native test".into());
        }
        let payload = decode_payload(&bytes, size.parse()?)?;
        let executable = &payload[archive::FIXTURE_ASSETS_LEN..];
        if hash(executable) != *tested
            || archive::encode_fixture(target, executable, "0.1.0")? != bytes
        {
            return Err("unexpected fixture contents".into());
        }
        let upgrade = archive::encode_fixture(target, executable, "0.1.1")?;
        files.push(Artifact::for_target(ID, "0.1.0", target, bytes));
        files.push(Artifact::for_target(ID, "0.1.1", target, upgrade));
    }
    if lines.next() != Some("") || lines.next().is_some() {
        return Err("expected exactly three terminated build records".into());
    }
    publish_files(ID, &files, output)
}
