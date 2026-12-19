//! Offline signature requests and exports under decisions 006 and 011.
use crate::{
    archive,
    candidate::{Artifact, ROLES, canonical, hash, identical, require_new, write},
};
use jiff::Timestamp;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use signatures::{Outcome, Policy};
use std::{
    collections::BTreeMap,
    error::Error,
    ffi::OsString,
    fs,
    path::{Path, PathBuf},
};

mod assets;
mod input;
mod signatures;
mod trial;

type Result<T> = std::result::Result<T, Box<dyn Error>>;
type Versions = BTreeMap<String, String>;

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Role {
    keys: Vec<String>,
    threshold: usize,
    expires: String,
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    bundle_id: String,
    language: String,
    previous: Option<String>,
    roles: BTreeMap<String, Role>,
    versions: Versions,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Publisher {
    Independent,
    Release,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Action {
    Request,
    Export,
    Stage,
    Restore,
    CheckPlans,
    CheckDownload,
}

impl Publisher {
    fn check(self, plan: &Plan) -> Result<()> {
        if self == Self::Independent {
            return archive::author_identity(&plan.bundle_id, &plan.language);
        }
        if !matches!(
            (plan.bundle_id.as_str(), plan.language.as_str()),
            ("talos-language-rust", "rust") | ("talos-language-python", "python")
        ) {
            return Err("expected the matching Rust or Python release identity".into());
        }
        if plan.previous.is_none() && plan.versions.is_empty() {
            return Err("initial release requires a target".into());
        }
        for name in ROLES {
            let role = plan.roles.get(name).ok_or("missing release role")?;
            let required = match name {
                "root" | "targets" => (2, 3),
                _ => (1, 1),
            };
            if (role.threshold, role.keys.len()) != required {
                return Err("unexpected release signature policy".into());
            }
        }
        Ok(())
    }
}

impl Plan {
    fn fresh(&self) -> Result<()> {
        let now = Timestamp::now();
        for role in self.roles.values() {
            if role.expires.len() != 20 {
                return Err("expected a UTC expiration in whole seconds".into());
            }
            let expiration = role
                .expires
                .parse::<Timestamp>()
                .map_err(|_| "invalid expiration")?;
            if expiration.to_string() != role.expires || expiration <= now {
                return Err("expected a future UTC expiration in whole seconds".into());
            }
        }
        Ok(())
    }
}

// The independently retained digest authenticates the publisher record.
// Never derive the trusted digest from the previous public repository.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct State {
    schema_version: u8,
    plan: Plan,
    version: u64,
    releases: Versions,
    roots: Vec<String>,
}

#[derive(Default)]
struct Publication {
    previous: Option<Policy>,
    version: u64,
    releases: Versions,
    roots: Vec<Vec<u8>>,
    metadata: Vec<(String, Vec<u8>)>,
}

impl Publication {
    fn resume(
        publisher: Publisher,
        plan: &Plan,
        args: &[OsString],
        read: input::Reader,
    ) -> Result<Self> {
        let (dir, pin) = match (plan.previous.as_deref(), args) {
            (None, []) => return Ok(Self::default()),
            (Some(sha), [path, digest]) if digest.to_str() == Some(sha) => (Path::new(path), sha),
            _ => {
                return Err(
                    "expected matching previous directory and independent state digest".into(),
                );
            }
        };
        input::hex32(pin)?;
        input::directory(dir)?;
        let bytes = read(&dir.join("state.json"), input::MIB)?;
        if hash(&bytes) != pin {
            return Err("publisher state digest mismatch".into());
        }
        let state: State = input::decode(&bytes)?;
        if state.schema_version != 1
            || state.plan.bundle_id != plan.bundle_id
            || state.plan.language != plan.language
            || !(1..=33).contains(&state.roots.len())
            || state.version < state.roots.len() as u64
        {
            return Err("inconsistent previous publication".into());
        }
        input::versions(&state.releases, input::HISTORY)?;
        input::versions(&state.plan.versions, 256)?;
        if state
            .plan
            .versions
            .iter()
            .any(|(v, d)| state.releases.get(v) != Some(d))
        {
            return Err("inconsistent version history".into());
        }
        publisher.check(&state.plan)?;
        let previous = Policy::new(&state.plan)?;
        let repository = dir.join("repository");
        let meta = repository.join("metadata");
        input::directory(&repository)?;
        input::directory(&meta)?;
        let mut roots = Vec::new();
        for (index, digest) in state.roots.iter().enumerate() {
            let version = index + 1;
            let root = read(&meta.join(format!("{version}.root.json")), input::MIB)?;
            if hash(&root) != *digest {
                return Err("previous root digest mismatch".into());
            }
            if version == state.roots.len()
                && input::decode::<Value>(&root)?["signed"] != previous.root(version as u64)
            {
                return Err("previous root and policy disagree".into());
            }
            roots.push(root);
        }
        Ok(Self {
            previous: Some(previous),
            version: state.version,
            releases: state.releases,
            roots,
            metadata: Vec::new(),
        })
    }

    fn advance(&mut self, plan: &Plan) -> Result<()> {
        self.version = self
            .version
            .checked_add(1)
            .ok_or("metadata version limit reached")?;
        for (version, sha) in &plan.versions {
            if self
                .releases
                .insert(version.clone(), sha.clone())
                .is_some_and(|prior| prior != *sha)
            {
                return Err("release identity already assigned to different bytes".into());
            }
        }
        if self.releases.len() > input::HISTORY {
            return Err("release history limit reached".into());
        }
        Ok(())
    }

    fn bodies(
        &mut self,
        plan: &Plan,
        files: &[Artifact],
        dir: &Path,
        read: input::Reader,
    ) -> Result<Option<(Vec<u8>, Value)>> {
        let policy = Policy::new(plan)?;
        let mut signatures = signatures::read(dir, read)?;
        let mut link = Value::Null;
        for name in ROLES {
            let mut body = json!({
                "_type":name, "spec_version":"1.0.36",
                "expires":plan.roles[name].expires, "version":self.version
            });
            let mut old = None;
            match name {
                "root" => {
                    old = self.previous.as_ref();
                    if old.is_some_and(|p| p.root(1) == policy.root(1)) {
                        if signatures.contains_key(name) {
                            return Err("unexpected signatures for unchanged root".into());
                        }
                        continue;
                    }
                    if self.roots.len() >= 33 {
                        return Err("root rotation limit reached".into());
                    }
                    body = policy.root(self.roots.len() as u64 + 1);
                }
                "targets" => {
                    body["targets"] = json!({});
                    for file in files {
                        body["targets"][&file.name] = file.record.clone();
                    }
                }
                "snapshot" => body["meta"] = json!({"targets.json":link}),
                "timestamp" => body["meta"] = json!({"snapshot.json":link}),
                _ => return Err("unsupported role".into()),
            }
            let supplied = signatures.remove(name).unwrap_or_default();
            match policy.complete(name, &body, &supplied, old)? {
                Outcome::Request { bytes, summary } => {
                    if !signatures.is_empty() {
                        return Err("premature signature for a later role".into());
                    }
                    return Ok(Some((bytes, summary)));
                }
                Outcome::Envelope(bytes) if name == "root" => self.roots.push(bytes),
                Outcome::Envelope(bytes) => {
                    link = json!({"version":self.version,"length":bytes.len(),"hashes":{"sha256":hash(&bytes)}});
                    let filename = if name == "timestamp" {
                        "timestamp.json".to_owned()
                    } else {
                        format!("{}.{name}.json", self.version)
                    };
                    self.metadata.push((filename, bytes));
                }
            }
        }
        Ok(None)
    }

    fn export(self, plan: Plan, files: &[Artifact], stage: &Path, flat: bool) -> Result<Value> {
        let state = State {
            schema_version: 1,
            plan,
            version: self.version,
            releases: self.releases,
            roots: self.roots.iter().map(|r| hash(r)).collect(),
        };
        let bytes = canonical(&serde_json::to_value(&state)?);
        if bytes.len() > input::MIB {
            return Err("publisher state too large".into());
        }
        let repository = stage.join("repository");
        let metadata = repository.join("metadata");
        let targets = repository.join("targets");
        for dir in [&repository, &metadata, &targets] {
            fs::create_dir(dir)?;
        }
        write_checked(&stage.join("state.json"), &bytes)?;
        for file in files {
            write_checked(&targets.join(file.filename()), &file.bytes)?;
        }
        for (index, root) in self.roots.iter().enumerate() {
            write_checked(&metadata.join(format!("{}.root.json", index + 1)), root)?;
        }
        // The signed metadata is in dependency order. Publish timestamp last.
        for (name, body) in &self.metadata {
            write_checked(&metadata.join(name), body)?;
        }
        let check = |path: &Path, names: Vec<String>| -> Result<()> {
            if input::names(path, names.len())? != names.into_iter().collect() {
                return Err("incomplete export".into());
            }
            Ok(())
        };
        check(stage, vec!["repository".into(), "state.json".into()])?;
        check(&repository, vec!["metadata".into(), "targets".into()])?;
        check(&targets, files.iter().map(Artifact::filename).collect())?;
        check(
            &metadata,
            (1..=self.roots.len())
                .map(|v| format!("{v}.root.json"))
                .chain(self.metadata.iter().map(|(n, _)| n.clone()))
                .collect(),
        )?;
        let mut report = json!({"state_sha256":hash(&bytes),"root_sha256":state.roots[0],"version":self.version,
            "root_version":self.roots.len(),"bundle_id":state.plan.bundle_id,
            "expires":state.plan.roles.iter().map(|(name,role)|(name,&role.expires)).collect::<BTreeMap<_,_>>() });
        if flat {
            let public = self
                .roots
                .iter()
                .enumerate()
                .map(|(i, b)| (format!("{}.root.json", i + 1), b.as_slice()))
                .chain(self.metadata.iter().map(|(n, b)| (n.clone(), b.as_slice())))
                .chain(
                    files
                        .iter()
                        .map(|file| (file.filename(), file.bytes.as_slice())),
                );
            report["assets_sha256"] = assets::stage(stage, &state.plan.bundle_id, public)?.into();
        }
        state.plan.fresh()?;
        Ok(report)
    }
}

fn write_checked(path: &Path, bytes: &[u8]) -> Result<()> {
    write(path, bytes)?;
    identical(path, bytes)
}

fn output_parent(output: &Path, inputs: &[&Path]) -> Result<PathBuf> {
    require_new(output)?;
    let parent = output
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    input::directory(parent)?;
    let parent = parent.canonicalize()?;
    for input in inputs {
        if parent.starts_with(input.canonicalize()?) {
            return Err("choose a destination outside input directories".into());
        }
    }
    Ok(parent)
}

fn private_stage(parent: &Path) -> Result<tempfile::TempDir> {
    // Use a sibling so the final rename stays on the same filesystem.
    let mut builder = tempfile::Builder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        builder.permissions(fs::Permissions::from_mode(0o700));
    }
    let stage = builder.prefix(".author-").tempdir_in(parent)?;
    Ok(stage)
}

pub(super) fn run(publisher: Publisher, action: Action, args: &[OsString]) -> Result<Value> {
    if action == Action::CheckPlans {
        return trial::check(args, Timestamp::now());
    }
    if action == Action::CheckDownload {
        return assets::check_download(args);
    }
    if action == Action::Restore {
        return assets::restore(args);
    }
    let export = action != Action::Request;
    let [plan, files, signatures, output, previous @ ..] = args else {
        return Err("expected PLAN FILES SIGNATURES NEW_OUTPUT [PREVIOUS STATE_SHA256]".into());
    };
    let (files, signatures, output) = (Path::new(files), Path::new(signatures), Path::new(output));
    let read: input::Reader = if action == Action::Stage {
        for path in [files, signatures] {
            assets::check_dirs(path)?;
        }
        for dir in [Path::new(plan).parent(), output.parent()]
            .into_iter()
            .flatten()
        {
            assets::check_dirs(dir)?;
        }
        if let Some(dir) = previous.first() {
            assets::check_dirs(&Path::new(dir).join("repository/metadata"))?;
        }
        crate::candidate::read_unlinked
    } else {
        input::regular
    };
    let data = read(Path::new(plan), input::MIB)?;
    let plan: Plan = input::decode(data.strip_suffix(b"\n").unwrap_or(&data))?;
    publisher.check(&plan)?;
    plan.fresh()?;
    let mut publication = Publication::resume(publisher, &plan, previous, read)?;
    let mut inputs = vec![files, signatures];
    if let Some(dir) = previous.first() {
        inputs.push(Path::new(dir));
    }
    let parent = output_parent(output, &inputs)?;
    let files = input::artifacts(read, publisher, &plan, files, &publication.releases)?;
    publication.advance(&plan)?;
    let request = publication.bodies(&plan, &files, signatures, read)?;
    let stage = private_stage(&parent)?;
    let (source, summary) = match (export, request) {
        (false, Some((body, mut report))) => {
            let path = stage.path().join("body");
            write_checked(&path, &body)?;
            plan.fresh()?;
            report["previous_state_sha256"] = json!(plan.previous);
            report["bundle_id"] = json!(plan.bundle_id);
            (path, report)
        }
        (true, None) => (
            stage.path().to_owned(),
            publication.export(plan, &files, stage.path(), action == Action::Stage)?,
        ),
        (true, Some(_)) => return Err("missing signatures, request the next role first".into()),
        (false, None) => return Err("all roles signed, export the repository".into()),
    };
    require_new(output)?;
    fs::rename(source, output)?;
    if export {
        let _ = stage.keep();
    }
    Ok(summary)
}
