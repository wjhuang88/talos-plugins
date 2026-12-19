//! Read-only verification of saved GitHub evidence under decision 015.
use super::{Inventory, Result, check_dirs, input, inspect, language_id, read_unlinked};
use serde::{Deserialize, de::IgnoredAny};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    ffi::OsString,
    path::Path,
};

const API: &str = "https://api.github.com/repos/wjhuang88/talos-plugins/releases";
const WEB: &str = "https://github.com/wjhuang88/talos-plugins/releases/download";

// GitHub includes other fields such as the uploader and mutable download counts.
// Require objects and let serde reject duplicate fields used for this comparison.
#[derive(Deserialize)]
struct Release {
    id: u64,
    url: String,
    assets_url: String,
    tag_name: String,
    draft: bool,
    published_at: Value,
    assets: Vec<Asset>,
    #[serde(flatten)]
    _other: BTreeMap<String, IgnoredAny>,
}

#[derive(Deserialize)]
struct Asset {
    id: u64,
    url: String,
    name: String,
    browser_download_url: String,
    state: String,
    size: u64,
    digest: String,
    #[serde(flatten)]
    _other: BTreeMap<String, IgnoredAny>,
}

fn object_id(value: &str) -> bool {
    value.len() == 40
        && !value.bytes().all(|b| b == b'0')
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn check_tag(bytes: &[u8], tag: &str, source: &str) -> Result<()> {
    let reference = format!("refs/tags/{tag}");
    let peeled = format!("{reference}^{{}}");
    let mut direct = None;
    let mut resolved = None;
    for line in std::str::from_utf8(bytes)?.lines() {
        let (oid, name) = line.split_once('\t').ok_or("invalid tag record")?;
        let slot = if name == reference {
            &mut direct
        } else if name == peeled {
            &mut resolved
        } else {
            return Err("unexpected tag reference".into());
        };
        if !object_id(oid) || slot.replace(oid).is_some() {
            return Err("invalid or repeated tag record".into());
        }
    }
    if direct.is_none() || direct == resolved || resolved.or(direct) != Some(source) {
        return Err("release tag differs from reviewed source".into());
    }
    Ok(())
}

fn compare_assets(
    assets: impl Iterator<Item = Asset>,
    files: &Inventory,
    tag: &str,
    draft: bool,
) -> Result<BTreeMap<String, (u64, String)>> {
    let mut ids = BTreeSet::new();
    let mut seen = BTreeMap::new();
    for a in assets {
        let file = files.get(&a.name).ok_or("unexpected GitHub asset")?;
        // Draft URLs can use a temporary slug. Only the exact tag is usable in Talos.
        let draft_url = draft
            && a.browser_download_url
                .strip_prefix(&format!("{WEB}/untagged-"))
                .and_then(|s| s.split_once('/'))
                .is_some_and(|(slug, name)| {
                    !slug.is_empty()
                        && slug.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
                        && name == a.name
                });
        if a.id == 0
            || !ids.insert(a.id)
            || a.url != format!("{API}/assets/{}", a.id)
            || a.state != "uploaded"
            || file["length"] != a.size
            || a.digest.strip_prefix("sha256:") != file["sha256"].as_str()
            || (!draft_url && a.browser_download_url != format!("{WEB}/{tag}/{}", a.name))
            || seen
                .insert(a.name, (a.id, a.browser_download_url))
                .is_some()
        {
            return Err("GitHub asset differs from download or repeats".into());
        }
    }
    if seen.len() != files.len() {
        return Err("incomplete GitHub inventory".into());
    }
    Ok(seen)
}

pub(in crate::author) fn check_download(args: &[OsString]) -> Result<Value> {
    let [
        language,
        version,
        release_id,
        phase,
        commit,
        root,
        pin,
        evidence,
        assets,
    ] = args
    else {
        return Err("expected rust|python SNAPSHOT RELEASE_ID draft|public COMMIT ROOT_SHA256 ASSETS_SHA256 EVIDENCE ASSETS".into());
    };
    let id = language_id(language)?;
    let version = version.to_str().ok_or("invalid snapshot version")?;
    crate::check_version(version)?;
    let tag = format!("bundle-{id}-v{version}");
    let release_id = release_id.to_str().ok_or("invalid release ID")?;
    let number = release_id.parse::<u64>()?;
    let source = commit.to_str().ok_or("invalid commit")?;
    if number == 0 || number.to_string() != release_id || !object_id(source) {
        return Err("invalid release ID or source commit".into());
    }
    let draft = match phase.to_str() {
        Some("draft") => true,
        Some("public") => false,
        _ => return Err("expected draft or public".into()),
    };
    let root = root.to_str().ok_or("invalid initial root digest")?;
    let pin = pin.to_str().ok_or("invalid inventory digest")?;
    input::hex32(root)?;
    input::hex32(pin)?;
    let evidence = Path::new(evidence);
    let assets = Path::new(assets);
    check_dirs(evidence)?;
    check_dirs(assets)?;
    let names = input::names(evidence, 3)?;
    if names
        .iter()
        .map(String::as_str)
        .ne(["assets.json", "release.json", "tag.txt"])
    {
        return Err("expected release.json, assets.json and tag.txt".into());
    }
    check_tag(
        &read_unlinked(&evidence.join("tag.txt"), 1024)?,
        &tag,
        source,
    )?;
    let release: Release = serde_json::from_slice(&read_unlinked(
        &evidence.join("release.json"),
        2 * input::MIB,
    )?)
    .map_err(|_| "invalid GitHub release document")?;
    let published = match release.published_at {
        Value::Null => false,
        Value::String(s) if s.parse::<jiff::Timestamp>().is_ok() => true,
        _ => return Err("invalid publication time".into()),
    };
    if release.id != number
        || release.url != format!("{API}/{number}")
        || release.assets_url != format!("{API}/{number}/assets")
        || release.tag_name != tag
        || release.draft != draft
        || published == draft
    {
        return Err("GitHub release identity or phase mismatch".into());
    }
    let pages: Vec<Vec<Asset>> = serde_json::from_slice(&read_unlinked(
        &evidence.join("assets.json"),
        2 * input::MIB,
    )?)
    .map_err(|_| "invalid GitHub asset pages")?;
    let checked = inspect(assets, id, pin, None)?;
    let files = &checked.files;
    if files.get("1.root.json").and_then(|f| f["sha256"].as_str()) != Some(root) {
        return Err("initial root differs from reviewed root".into());
    }
    if pages.len() != files.len().div_ceil(100)
        || pages
            .iter()
            .enumerate()
            .any(|(i, p)| p.len() != (files.len() - 100 * i).min(100))
        || compare_assets(release.assets.into_iter(), files, &tag, draft)?
            != compare_assets(pages.into_iter().flatten(), files, &tag, draft)?
    {
        return Err("release and paged assets disagree".into());
    }
    Ok(
        json!({"release_id":number,"tag":tag,"phase":phase.to_str(),"source_commit":source,
        "bundle_id":id,"root_sha256":root,"assets_sha256":pin,"version":checked.version,
        "targets":checked.targets,"files":files.len()}),
    )
}
