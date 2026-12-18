//! Shared public repository primitives and the disposable ADR-117 rehearsal.

use super::{archive, read_guest};
use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};
use jiff::Timestamp;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::BTreeSet,
    error::Error,
    fs::{self, File},
    io::{Read, Write},
    path::Path,
};
use zeroize::Zeroizing;

type Result<T> = std::result::Result<T, Box<dyn Error>>;
pub(super) mod computer;
#[cfg(test)]
mod tests;

pub(super) const ROLES: [&str; 4] = ["root", "targets", "snapshot", "timestamp"];

pub(super) fn hash(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}

fn key() -> Result<SigningKey> {
    let mut seed = Zeroizing::new([0_u8; 32]);
    getrandom::fill(&mut *seed).map_err(|_| "OS entropy unavailable")?;
    Ok(SigningKey::from_bytes(&seed))
}

pub(super) fn public(key: &VerifyingKey) -> Value {
    json!({"keytype":"ed25519","scheme":"ed25519","keyval":{"public":hex::encode(key.as_bytes())}})
}

pub(super) fn key_id(key: &VerifyingKey) -> String {
    hash(&canonical(&public(key)))
}

// This producer constructs only printable ASCII strings and integers. Sort explicitly
// so feature unification with serde_json/preserve_order cannot change signed bytes.
pub(super) fn canonical(value: &Value) -> Vec<u8> {
    let mut sorted = value.clone();
    sorted.sort_all_objects();
    sorted.to_string().into_bytes()
}

pub(super) struct Artifact {
    pub(super) name: String,
    pub(super) bytes: Vec<u8>,
    pub(super) record: Value,
}

impl Artifact {
    pub(super) fn new(id: &str, version: &str, bytes: Vec<u8>) -> Self {
        Self::for_target(id, version, "portable", bytes)
    }

    fn for_target(id: &str, version: &str, target: &str, bytes: Vec<u8>) -> Self {
        Self {
            name: format!("{id}-{version}-{target}.tbnd"),
            record: json!({
                "length":bytes.len(),"hashes":{"sha256":hash(&bytes)},
                "custom":{"bundle_id":id,"schema_version":2,"target":target,"version":version}
            }),
            bytes,
        }
    }

    pub(super) fn filename(&self) -> String {
        format!("{}.{}", hash(&self.bytes), self.name)
    }
}

fn artifacts(language: &str, bundles: &Path, build: &Path) -> Result<[Artifact; 2]> {
    let version = super::bundle_version(language)?;
    let id = format!("talos-language-{language}");
    // Compare against the locked build, independently of the development directory.
    let guest = read_guest(&build.join(format!("talos_language_{language}.wasm")))?;
    identical(&bundles.join(language).join("provider.wasm"), &guest)?;
    let original = archive::encode(language, &guest, version)?;
    identical(
        &bundles.join(format!("{id}-{version}-portable.tbnd")),
        &original,
    )?;
    let (prefix, patch) = version.rsplit_once('.').ok_or("invalid package version")?;
    let upgrade = format!(
        "{prefix}.{}",
        patch
            .parse::<u64>()?
            .checked_add(1)
            .ok_or("patch overflow")?
    );
    Ok([
        Artifact::new(&id, version, original),
        Artifact::new(&id, &upgrade, archive::encode(language, &guest, &upgrade)?),
    ])
}

pub(super) fn read_unlinked(path: &Path, limit: usize) -> Result<Vec<u8>> {
    let entry = path.symlink_metadata()?;
    if !entry.is_file() {
        return Err("expected a regular input".into());
    }
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if entry.file_attributes() & 0x400 != 0 {
            return Err("unexpected reparse point".into());
        }
    }
    let file = File::open(path)?;
    let info = file.metadata()?;
    if !info.is_file() || !(1..=limit as u64).contains(&info.len()) {
        return Err("invalid input".into());
    }
    #[cfg(unix)]
    let links = std::os::unix::fs::MetadataExt::nlink(&info);
    #[cfg(windows)]
    let links = winapi_util::file::information(&file)?.number_of_links();
    #[cfg(not(any(unix, windows)))]
    let links = 0;
    if links != 1 {
        return Err("expected a single link to the input".into());
    }
    let mut bytes = Vec::with_capacity(info.len() as usize);
    file.take(info.len() + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 != info.len() {
        return Err("input size changed".into());
    }
    Ok(bytes)
}

pub(super) fn identical(path: &Path, expected: &[u8]) -> Result<()> {
    let info = path.symlink_metadata()?;
    if !info.is_file() || info.len() != expected.len() as u64 {
        return Err("unexpected file type or length".into());
    }
    let mut contents = Vec::new();
    File::open(path)?
        .take(info.len() + 1)
        .read_to_end(&mut contents)?;
    if contents != expected {
        return Err("candidate bytes differ from producer inputs".into());
    }
    Ok(())
}

struct Role {
    filename: String,
    body: Value,
    envelope: Vec<u8>,
    verifier: VerifyingKey,
}

impl Role {
    fn sign(name: &str, mut body: Value, key: &SigningKey, expires: Timestamp) -> Self {
        body["_type"] = json!(name);
        body["spec_version"] = json!("1.0.36");
        body["version"] = json!(1);
        body["expires"] = json!(expires.to_string());
        let verifier = key.verifying_key();
        let signature = key.sign(&canonical(&body));
        let envelope = canonical(&json!({
            "signatures":[{"keyid":key_id(&verifier),"sig":hex::encode(signature.to_bytes())}],
            "signed":body
        }));
        let prefix = if name == "timestamp" { "" } else { "1." };
        Self {
            filename: format!("{prefix}{name}.json"),
            body,
            envelope,
            verifier,
        }
    }

    fn link(&self) -> Value {
        json!({"version":1,"length":self.envelope.len(),"hashes":{"sha256":hash(&self.envelope)}})
    }

    fn verify(&self, now: Timestamp) -> Result<()> {
        let parsed: Value = serde_json::from_slice(&self.envelope)?;
        let sig = parsed["signatures"][0]["sig"]
            .as_str()
            .ok_or("missing signature")?;
        let signature = Signature::from_slice(&hex::decode(sig)?)?;
        let expected = json!({
            "signatures":[{"keyid":key_id(&self.verifier),"sig":hex::encode(signature.to_bytes())}],
            "signed":self.body
        });
        if self.envelope != canonical(&expected) {
            return Err("metadata differs from expected role".into());
        }
        if self.body["expires"]
            .as_str()
            .ok_or("missing expiry")?
            .parse::<Timestamp>()?
            <= now
        {
            return Err("expired signing candidate".into());
        }
        self.verifier
            .verify_strict(&canonical(&self.body), &signature)?;
        Ok(())
    }
}

fn roles(files: &[Artifact], expires: Timestamp) -> Result<[Role; 4]> {
    let keys = [key()?, key()?, key()?, key()?];
    let mut root = json!({"consistent_snapshot":true,"keys":{},"roles":{}});
    for (name, key) in ROLES.into_iter().zip(&keys) {
        let key = key.verifying_key();
        let id = key_id(&key);
        if !root["keys"][&id].is_null() || key.is_weak() {
            return Err("invalid signing key".into());
        }
        root["keys"][&id] = public(&key);
        root["roles"][name] = json!({"keyids":[id],"threshold":1});
    }
    let mut index = json!({"targets":{}});
    for item in files {
        if !index["targets"][&item.name].is_null() {
            return Err("duplicate signing target".into());
        }
        index["targets"][&item.name] = item.record.clone();
    }
    let root = Role::sign("root", root, &keys[0], expires);
    let targets = Role::sign("targets", index, &keys[1], expires);
    let snapshot = Role::sign(
        "snapshot",
        json!({"meta":{"targets.json":targets.link()}}),
        &keys[2],
        expires,
    );
    let timestamp = Role::sign(
        "timestamp",
        json!({"meta":{"snapshot.json":snapshot.link()}}),
        &keys[3],
        expires,
    );
    Ok([root, targets, snapshot, timestamp])
}

pub(super) fn write(path: &Path, bytes: &[u8]) -> Result<()> {
    let mut file = File::create_new(path)?;
    file.write_all(bytes)?;
    file.sync_all()?;
    Ok(())
}

fn inventory(dir: &Path, expected: impl IntoIterator<Item = String>) -> Result<()> {
    if !dir.symlink_metadata()?.is_dir() {
        return Err("expected a regular directory".into());
    }
    let mut names: BTreeSet<_> = expected.into_iter().map(std::ffi::OsString::from).collect();
    for entry in fs::read_dir(dir)? {
        if !names.remove(&entry?.file_name()) {
            return Err("unexpected file in directory".into());
        }
    }
    if !names.is_empty() {
        return Err("unexpected public repository contents".into());
    }
    Ok(())
}

fn export(dir: &Path, files: &[Artifact], roles: &[Role; 4]) -> Result<()> {
    let targets = dir.join("targets");
    let metadata = dir.join("metadata");
    fs::create_dir(&targets)?;
    fs::create_dir(&metadata)?;
    for item in files {
        let path = targets.join(item.filename());
        write(&path, &item.bytes)?;
        identical(&path, &item.bytes)?;
        if roles[1].body["targets"][&item.name] != item.record
            || item.record["length"] != item.bytes.len()
            || item.record["hashes"]["sha256"] != hash(&item.bytes)
        {
            return Err("missing or changed eligible target".into());
        }
    }
    if roles[1].body["targets"].as_object().map(|v| v.len()) != Some(files.len())
        || roles[2].body["meta"]["targets.json"] != roles[1].link()
        || roles[3].body["meta"]["snapshot.json"] != roles[2].link()
    {
        return Err("inconsistent signed repository".into());
    }
    for (name, role) in ROLES.into_iter().zip(roles) {
        let id = key_id(&role.verifier);
        if roles[0].body["roles"][name] != json!({"keyids":[id],"threshold":1})
            || roles[0].body["keys"][&id] != public(&role.verifier)
        {
            return Err("signer differs from root".into());
        }
        role.verify(Timestamp::now())?;
        let path = metadata.join(&role.filename);
        write(&path, &role.envelope)?;
        identical(&path, &role.envelope)?;
    }
    inventory(dir, ["metadata".into(), "targets".into()])?;
    inventory(&metadata, roles.iter().map(|role| role.filename.clone()))?;
    inventory(&targets, files.iter().map(Artifact::filename))
}

pub(super) fn require_new(output: &Path) -> Result<()> {
    match output.symlink_metadata() {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(()),
        Err(e) => Err(e.into()),
        Ok(_) => Err("candidate destination already exists".into()),
    }
}

pub(super) fn publish(language: &str, bundles: &Path, build: &Path, output: &Path) -> Result<()> {
    require_new(output)?;
    let files = artifacts(language, bundles, build)?;
    publish_files(language, &files, output)
}

fn publish_files(label: &str, files: &[Artifact], output: &Path) -> Result<()> {
    let expires = Timestamp::from_second(Timestamp::now().as_second() + 7 * 86400)?;
    let metadata = roles(files, expires)?;
    let parent = output
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let mut builder = tempfile::Builder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        builder.permissions(fs::Permissions::from_mode(0o700));
    }
    let stage = builder.prefix(".candidate-").tempdir_in(parent)?;
    export(stage.path(), files, &metadata)?;
    require_new(output)?;
    fs::rename(stage.path(), output)?;
    let _ = stage.keep();
    println!(
        "{label} disposable test root SHA-256 {} expires {expires}",
        hash(&metadata[0].envelope)
    );
    for item in files {
        println!("{} {} bytes", item.filename(), item.bytes.len());
    }
    Ok(())
}
