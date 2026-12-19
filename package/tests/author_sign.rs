//! Black-box operation with ephemeral keys kept outside the packaging process.
use ed25519_dalek::{Signer, SigningKey};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};

#[path = "author_sign/download.rs"]
mod download;

const TOOL: &str = env!("CARGO_BIN_EXE_talos-plugin-package");
const ROLES: [&str; 4] = ["root", "targets", "snapshot", "timestamp"];
const NAME: &str = "example-solo-1.0.0-portable.tbnd";
const REQUEST: &str = "author-request";
const EXPORT: &str = "author-export";

fn sha(bytes: &[u8]) -> String {
    hex::encode(Sha256::digest(bytes))
}
fn fresh() -> SigningKey {
    let mut seed = [0; 32];
    getrandom::fill(&mut seed).expect("test entropy");
    SigningKey::from_bytes(&seed)
}
fn public(k: &SigningKey) -> String {
    hex::encode(k.verifying_key().to_bytes())
}
fn id(k: &SigningKey) -> String {
    sha(
        json!({"keytype":"ed25519","keyval":{"public":public(k)},"scheme":"ed25519"})
            .to_string()
            .as_bytes(),
    )
}
fn read(path: &Path) -> Value {
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}
fn success(out: Output) -> Value {
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    serde_json::from_slice(&out.stdout).unwrap()
}
struct Project {
    dir: tempfile::TempDir,
    keys: Vec<SigningKey>,
    plan: Value,
    previous: Option<(String, String)>,
}
impl Project {
    fn new() -> Self {
        let dir = tempfile::tempdir().unwrap();
        let p = dir.path();
        for name in ["files", "sigs"] {
            fs::create_dir(p.join(name)).unwrap();
        }
        fs::write(
            p.join("guest"),
            wat::parse_str(include_str!("../../examples/plain-text/provider.wat")).unwrap(),
        )
        .unwrap();
        fs::write(p.join("license"), b"license").unwrap();
        fs::write(p.join("notice"), b"attribution").unwrap();
        let status = Command::new(TOOL)
            .current_dir(p)
            .args([
                "author-archive",
                "example-solo",
                "example",
                "1.0.0",
                "guest",
                "license",
                "notice",
                &format!("files/{NAME}"),
            ])
            .output()
            .unwrap();
        assert!(status.status.success());
        let keys: Vec<_> = (0..4).map(|_| fresh()).collect();
        let mut roles = json!({});
        for (name, k) in ROLES.iter().zip(&keys) {
            roles[name] =
                json!({"keys":[public(k)],"threshold":1,"expires":"2098-01-01T00:00:00Z"});
        }
        let plan = json!({"bundle_id":"example-solo","language":"example","previous":null,"roles":roles,"versions":{"1.0.0":sha(&fs::read(p.join("files").join(NAME)).unwrap())}});
        Self {
            dir,
            keys,
            plan,
            previous: None,
        }
    }
    fn path(&self, s: &str) -> std::path::PathBuf {
        self.dir.path().join(s)
    }
    fn invoke(&self, kind: &str, to: &str) -> Output {
        fs::write(self.path("plan.json"), self.plan.to_string()).unwrap();
        self.invoke_saved(kind, to)
    }
    fn invoke_saved(&self, kind: &str, to: &str) -> Output {
        let mut cmd = Command::new(TOOL);
        cmd.current_dir(self.dir.path())
            .args([kind, "plan.json", "files", "sigs", to]);
        if let Some((p, digest)) = &self.previous {
            cmd.args([p, digest]);
        }
        cmd.output().unwrap()
    }
    fn denied(&self, kind: &str) {
        let out = self.invoke(kind, "reject");
        assert_eq!(out.status.code(), Some(1), "{:?}", out);
        assert!(!out.stderr.is_empty() && out.stdout.is_empty() && !self.path("reject").exists());
        assert!(!String::from_utf8_lossy(&out.stderr).contains("panicked"));
    }
    fn request(&self, role: &str) -> Vec<u8> {
        let summary = success(self.invoke(REQUEST, "body"));
        let b = fs::read(self.path("body")).unwrap();
        fs::remove_file(self.path("body")).unwrap();
        assert_eq!(summary["role"], role);
        assert_eq!(summary["sha256"], sha(&b));
        let parsed: Value = serde_json::from_slice(&b).unwrap();
        assert_eq!(parsed["_type"], role);
        assert_eq!(b, parsed.to_string().as_bytes());
        assert_eq!(parsed["expires"], self.plan["roles"][role]["expires"]);
        b
    }
    fn sign(&self, r: &str, key: &SigningKey, data: &[u8]) {
        fs::write(
            self.path(&format!("sigs/{r}.{}.sig", id(key))),
            key.sign(data).to_bytes(),
        )
        .unwrap();
    }
    fn sign_roles(&self, from: usize) {
        for (i, r) in ROLES.iter().enumerate().skip(from) {
            let body = self.request(r);
            self.sign(r, &self.keys[i], &body);
        }
    }
    fn advance(&mut self, dir: &str) {
        let report = success(self.invoke(EXPORT, dir));
        let sha = sha(&fs::read(self.path(dir).join("state.json")).unwrap());
        assert_eq!(report["state_sha256"], sha);
        assert_eq!(
            report["root_sha256"],
            crate::sha(&fs::read(self.path(dir).join("repository/metadata/1.root.json")).unwrap())
        );
        self.previous = Some((dir.to_owned(), sha.clone()));
        self.plan["previous"] = json!(sha);
        for e in fs::read_dir(self.path("sigs")).unwrap() {
            fs::remove_file(e.unwrap().path()).unwrap();
        }
    }
}
#[test]
fn reproducible_export_with_no_signing_credentials() {
    let mut p = Project::new();
    let root = p.request("root");
    assert_eq!(root, p.request("root"));
    p.denied(EXPORT);
    p.sign_roles(0);
    let first = success(p.invoke(EXPORT, "out"));
    assert_eq!(success(p.invoke(EXPORT, "again")), first);
    assert!(!p.invoke(EXPORT, "out").status.success());
    let m = p.path("out/repository/metadata");
    assert_eq!(fs::read_dir(&m).unwrap().count(), 4);
    assert_eq!(fs::read_dir(p.path("out/repository")).unwrap().count(), 2);
    for (idx, role) in ROLES.iter().enumerate() {
        let file = if *role == "timestamp" {
            "timestamp.json".into()
        } else {
            format!("1.{role}.json")
        };
        let doc = read(&m.join(&file));
        assert_eq!(doc["signed"]["version"], 1);
        assert_eq!(doc["signatures"][0]["keyid"], id(&p.keys[idx]));
        let key = p.keys[idx].verifying_key();
        let sig = ed25519_dalek::Signature::from_slice(
            &hex::decode(doc["signatures"][0]["sig"].as_str().unwrap()).unwrap(),
        )
        .unwrap();
        key.verify_strict(doc["signed"].to_string().as_bytes(), &sig)
            .unwrap();
        if idx > 1 {
            let child = ROLES[idx - 1];
            let bytes = fs::read(m.join(format!("1.{child}.json"))).unwrap();
            assert_eq!(
                doc["signed"]["meta"][format!("{child}.json")],
                json!({"version":1,"length":bytes.len(),"hashes":{"sha256":sha(&bytes)}})
            );
        }
    }
    let a = fs::read(p.path("files").join(NAME)).unwrap();
    assert_eq!(
        a,
        fs::read(
            p.path("out/repository/targets")
                .join(format!("{}.{NAME}", sha(&a)))
        )
        .unwrap()
    );
    p.advance("initial");
    p.sign_roles(1);
    p.advance("renew");
    assert_eq!(
        fs::read(m.join("1.root.json")).unwrap(),
        fs::read(p.path("renew/repository/metadata/1.root.json")).unwrap()
    );
    assert_eq!(
        read(&p.path("renew/repository/metadata/timestamp.json"))["signed"]["version"],
        2
    );
}
#[test]
fn rotation_requires_old_and_new_thresholds_and_preserves_withdrawn_bytes() {
    let mut p = Project::new();
    p.sign_roles(0);
    p.advance("a");
    let old = std::mem::replace(&mut p.keys[0], fresh());
    let extra = fresh();
    p.plan["roles"]["root"]["keys"] = json!([public(&p.keys[0]), public(&extra)]);
    p.plan["roles"]["root"]["threshold"] = json!(2);
    let b = p.request("root");
    p.sign("root", &p.keys[0], &b);
    assert_eq!(p.request("root"), b);
    p.sign("root", &extra, &b);
    assert_eq!(p.request("root"), b);
    p.sign("root", &old, &b);
    p.sign_roles(1);
    p.advance("b");
    let rotated = read(&p.path("b/repository/metadata/2.root.json"));
    assert_eq!(rotated["signatures"].as_array().unwrap().len(), 3);
    let old_digest = p.plan["versions"].take();
    p.plan["versions"] = json!({});
    fs::rename(p.path("files").join(NAME), p.path("preserved")).unwrap();
    p.sign_roles(1);
    p.advance("withdrawn");
    assert_eq!(
        fs::read_dir(p.path("withdrawn/repository/targets"))
            .unwrap()
            .count(),
        0
    );
    let mut changed = fs::read(p.path("preserved")).unwrap();
    *changed.last_mut().unwrap() ^= 1;
    fs::write(p.path("files").join(NAME), &changed).unwrap();
    p.plan["versions"] = json!({"1.0.0":sha(&changed)});
    p.denied(REQUEST);
    fs::copy(p.path("preserved"), p.path("files").join(NAME)).unwrap();
    p.plan["versions"] = old_digest;
    p.sign_roles(1);
    p.advance("restore");
    assert!(
        p.path("restore/repository/metadata/4.targets.json")
            .is_file()
    );
}
#[test]
fn export_rechecks_signatures_files_and_predecessor() {
    let mut p = Project::new();
    p.sign_roles(0);
    let f = p.path("files").join(NAME);
    let bytes = fs::read(&f).unwrap();
    fs::write(&f, b"changed").unwrap();
    p.denied(EXPORT);
    fs::write(&f, bytes).unwrap();
    let sig = p.path(&format!("sigs/targets.{}.sig", id(&p.keys[1])));
    let original = fs::read(&sig).unwrap();
    fs::write(&sig, [0; 64]).unwrap();
    p.denied(EXPORT);
    fs::write(&sig, &original).unwrap();
    p.plan["roles"]["targets"]["expires"] = json!("2099-01-01T00:00:00Z");
    p.denied(EXPORT);
    p.plan["roles"]["targets"]["expires"] = json!("2098-01-01T00:00:00Z");
    p.advance("one");
    let state = p.path("one/state.json");
    let trusted = fs::read(&state).unwrap();
    fs::write(&state, b"{}").unwrap();
    p.denied(REQUEST);
    fs::write(&state, trusted).unwrap();
    fs::write(p.path("one/repository/metadata/1.root.json"), b"changed").unwrap();
    p.denied(REQUEST);
}

#[test]
fn rejects_ambiguous_plans_unsupported_keys_and_expirations() {
    let mut p = Project::new();
    let initial = p.plan.clone();
    for (field, value) in [
        ("/bundle_id", json!("talos-language-rust")),
        ("/bundle_id", json!("../other")),
        ("/language", json!("rust")),
        ("/previous", json!(sha(b"unknown state"))),
        ("/roles/root/keys/0", json!("00".repeat(32))),
        ("/roles/root/keys/0", json!(public(&p.keys[2]))),
        (
            "/roles/root/keys",
            json!([public(&p.keys[0]), public(&p.keys[0])]),
        ),
        (
            "/roles/targets/keys",
            json!((0..9).map(|_| public(&fresh())).collect::<Vec<_>>()),
        ),
        ("/roles/root/threshold", json!(0)),
        ("/roles/targets/threshold", json!(2)),
        ("/roles/snapshot/expires", json!("2000-01-01T00:00:00Z")),
        (
            "/roles/timestamp/expires",
            json!("2098-01-01T00:00:00+00:00"),
        ),
        ("/versions/1.0.0", json!("AB".repeat(32))),
        ("/versions", json!({"1.00.0":sha(b"file")})),
    ] {
        *p.plan.pointer_mut(field).unwrap() = value;
        p.denied(REQUEST);
        p.plan = initial.clone();
    }
    let raw = initial.to_string();
    for invalid in [
        raw.replace("\"versions\":{", "\"versions\":{\"1.0.0\":\"duplicate\","),
        raw.replace("\"previous\":null,", ""),
        raw.replace("\"previous\":null,", "\"previous\":null,\"previous\":null,"),
        raw.replace(
            "\"previous\":null,",
            "\"extra\":\"private-text\",\"previous\":null,",
        ),
        raw.replace("\"roles\":{", "\"roles\":{\"unknown\":{},"),
        " ".repeat(1024 * 1024 + 1),
    ] {
        fs::write(p.path("plan.json"), invalid).unwrap();
        let out = p.invoke_saved(REQUEST, "reject");
        assert_eq!(out.status.code(), Some(1));
        assert!(!p.path("reject").exists());
        assert!(!String::from_utf8_lossy(&out.stderr).contains("private-text"));
    }
}

#[test]
fn rejects_foreign_wrong_role_and_premature_signatures_and_changed_children() {
    let mut p = Project::new();
    let root = p.request("root");
    for (role, key) in [
        ("root", fresh()),
        ("root", p.keys[1].clone()),
        ("targets", p.keys[1].clone()),
    ] {
        p.sign(role, &key, &root);
        p.denied(REQUEST);
        p.denied(EXPORT);
        fs::remove_file(p.path(&format!("sigs/{role}.{}.sig", id(&key)))).unwrap();
    }
    let extra = fresh();
    p.plan["roles"]["targets"]["keys"] = json!([public(&p.keys[1]), public(&extra)]);
    p.sign("root", &p.keys[0], &p.request("root"));
    let body = p.request("targets");
    p.sign_roles(1);
    // A second valid signature changes the child envelope under a signed snapshot.
    p.sign("targets", &extra, &body);
    p.denied(EXPORT);
    p.denied(REQUEST);
    fs::remove_file(p.path(&format!("sigs/targets.{}.sig", id(&extra)))).unwrap();
    fs::write(p.path("sigs/unrelated"), b"unrelated").unwrap();
    p.denied(EXPORT);
    fs::remove_file(p.path("sigs/unrelated")).unwrap();
    p.denied(REQUEST);
    p.advance("good");
    let state = p.path("good/state.json");
    let saved = fs::read(&state).unwrap();
    p.plan["previous"] = json!(sha(b"stale digest"));
    p.denied(REQUEST);
    p.previous = Some(("good".into(), sha(b"stale digest")));
    p.denied(REQUEST);
    assert_eq!(fs::read(&state).unwrap(), saved);
}

#[test]
fn exact_input_inventory_and_supported_tbnd_profile_are_required() {
    let mut p = Project::new();
    let f = p.path("files").join(NAME);
    let valid = fs::read(&f).unwrap();
    let start = 16 + u32::from_le_bytes(valid[8..12].try_into().unwrap()) as usize;
    let mut twice = valid.clone();
    twice.extend_from_slice(&valid[start..]);
    twice[12..16].copy_from_slice(&((valid.len() - start) as u32 * 2).to_le_bytes());
    let mut bad = vec![vec![0; 15], valid[..start].to_vec(), twice];
    for idx in [0, 4, 8, 12, 16, start, start + 4] {
        let mut copy = valid.clone();
        copy[idx] ^= 1;
        bad.push(copy);
    }
    for bytes in bad {
        fs::write(&f, &bytes).unwrap();
        p.plan["versions"]["1.0.0"] = json!(sha(&bytes));
        p.denied(REQUEST);
    }
    fs::write(&f, &valid).unwrap();
    p.plan["versions"]["1.0.0"] = json!(sha(&valid));
    fs::write(p.path("files/extra"), b"hidden").unwrap();
    p.denied(REQUEST);
    fs::remove_file(p.path("files/extra")).unwrap();
    for dest in ["sigs/body", "files/body", "guest", "absent/body"] {
        assert_eq!(p.invoke(REQUEST, dest).status.code(), Some(1));
    }
    p.sign_roles(0);
    fs::create_dir(p.path("reject")).unwrap();
    assert_eq!(p.invoke(EXPORT, "reject").status.code(), Some(1));
    assert_eq!(fs::read_dir(p.path("reject")).unwrap().count(), 0);
    fs::write(p.path("reject/marker"), b"preserve").unwrap();
    assert_eq!(p.invoke(EXPORT, "reject").status.code(), Some(1));
    assert_eq!(fs::read(p.path("reject/marker")).unwrap(), b"preserve");
    assert_eq!(fs::read(&f).unwrap(), valid);
    p.advance("accepted");
    assert_eq!(
        p.invoke(REQUEST, "accepted/repository/body").status.code(),
        Some(1)
    );
}

#[cfg(unix)]
#[test]
fn rejects_linked_inputs_and_destinations() {
    use std::os::unix::fs::symlink;
    let p = Project::new();
    let f = p.path("files").join(NAME);
    fs::rename(&f, p.path("original")).unwrap();
    symlink(p.path("original"), &f).unwrap();
    p.denied(REQUEST);
    fs::remove_file(&f).unwrap();
    fs::rename(p.path("original"), &f).unwrap();
    symlink("missing", p.path("dest")).unwrap();
    assert_eq!(p.invoke(REQUEST, "dest").status.code(), Some(1));
    p.sign_roles(0);
    let sig = p.path(&format!("sigs/root.{}.sig", id(&p.keys[0])));
    fs::rename(&sig, p.path("original")).unwrap();
    symlink(p.path("original"), &sig).unwrap();
    p.denied(EXPORT);
    fs::rename(p.path("files"), p.path("backing")).unwrap();
    symlink("backing", p.path("files")).unwrap();
    fs::remove_file(&sig).unwrap();
    fs::rename(p.path("original"), &sig).unwrap();
    p.denied(EXPORT);
}

#[test]
fn public_key_encodings_must_match_the_host_profile() {
    use ed25519_dalek::VerifyingKey;
    let mut p = Project::new();
    // Exercise public encodings that decode as points yet are outside the
    // host's canonical prime-order profile. No key material is imported.
    let mut noncanonical = None;
    let mut mixed_order = None;
    for offset in 0..19 {
        let mut alias = [0xff; 32];
        alias[31] = 0x7f;
        alias[0] = 0xed + offset;
        if let Ok(key) = VerifyingKey::from_bytes(&alias)
            && !key.is_weak()
            && key.to_edwards().compress().to_bytes() != alias
        {
            noncanonical = Some(alias);
        }
        let mut point = [0; 32];
        point[0] = offset;
        if let Ok(key) = VerifyingKey::from_bytes(&point)
            && !key.is_weak()
            && !key.to_edwards().is_torsion_free()
        {
            mixed_order = Some(point);
        }
    }
    for key in [
        noncanonical.expect("noncanonical encoding"),
        mixed_order.expect("mixed order"),
    ] {
        p.plan["roles"]["root"]["keys"][0] = json!(hex::encode(key));
        p.denied(REQUEST);
    }
}

#[test]
fn reserved_store_ids_cannot_request_or_publish_even_an_empty_repository() {
    let mut p = Project::new();
    fs::remove_file(p.path("files").join(NAME)).unwrap();
    p.plan["versions"] = json!({});
    // An empty target set makes all four role bodies independent of the ID.
    p.sign_roles(0);
    success(p.invoke(EXPORT, "control"));
    let sigs = p.path("sigs");
    let withheld = p.path("withheld");
    for reserved in [
        "com0",
        "lpt0",
        "com9",
        "lpt9",
        "talos-language-rust",
        "talos-language-python",
        "talos-languages",
    ] {
        p.plan["bundle_id"] = json!(reserved);
        p.denied(EXPORT);
        fs::rename(&sigs, &withheld).unwrap();
        fs::create_dir(&sigs).unwrap();
        p.denied(REQUEST);
        fs::remove_dir(&sigs).unwrap();
        fs::rename(&withheld, &sigs).unwrap();
    }
}

const RELEASE_REQUEST: &str = "release-request";
const RELEASE_EXPORT: &str = "release-export";

impl Project {
    fn language_candidate(language: &str) -> Self {
        let mut p = Self::new();
        p.keys.extend((0..4).map(|_| fresh()));
        for (role, start) in [("root", 4), ("targets", 6)] {
            p.plan["roles"][role]["threshold"] = json!(2);
            for key in &p.keys[start..start + 2] {
                p.plan["roles"][role]["keys"]
                    .as_array_mut()
                    .unwrap()
                    .push(json!(public(key)));
            }
        }
        let id = format!("talos-language-{language}");
        p.plan["bundle_id"] = json!(id);
        p.plan["language"] = json!(language);
        fs::remove_file(p.path("files").join(NAME)).unwrap();
        let status = Command::new(TOOL)
            .current_dir(p.dir.path())
            .args(["archive", language, "guest", "guest.tbnd"])
            .output()
            .unwrap();
        assert!(status.status.success(), "{status:?}");
        let bytes = fs::read(p.path("guest.tbnd")).unwrap();
        let version = match language {
            "rust" => include_str!("../../languages/rust/BUNDLE_VERSION"),
            "python" => include_str!("../../languages/python/BUNDLE_VERSION"),
            _ => unreachable!(),
        }
        .trim();
        p.plan["versions"] = json!({version:sha(&bytes)});
        fs::rename(
            p.path("guest.tbnd"),
            p.path("files")
                .join(format!("{id}-{version}-portable.tbnd")),
        )
        .unwrap();
        p
    }

    fn release_body(&self, expected: &str) -> Vec<u8> {
        let report = success(self.invoke(RELEASE_REQUEST, "request"));
        assert_eq!(report["role"], expected);
        let path = self.path("request");
        let data = fs::read(&path).unwrap();
        fs::remove_file(path).unwrap();
        assert_eq!(report["sha256"], sha(&data));
        data
    }

    fn sign_release(&self, root: bool) {
        for (i, role) in ROLES.iter().enumerate().skip(usize::from(!root)) {
            let data = self.release_body(role);
            self.sign(role, &self.keys[i], &data);
            if i < 2 {
                self.denied(RELEASE_EXPORT);
                assert_eq!(self.release_body(role), data);
                self.sign(role, &self.keys[4 + i * 2], &data);
            }
        }
    }
}

#[test]
fn release_signatures_are_separate_and_renewable() {
    for lang in ["rust", "python"] {
        let mut p = Project::language_candidate(lang);
        p.denied(REQUEST);
        p.denied(EXPORT);
        p.sign_release(true);
        let initial = success(p.invoke(RELEASE_EXPORT, "first"));
        p.denied(EXPORT);
        assert_eq!(success(p.invoke(RELEASE_EXPORT, "repeat")), initial);
        p.previous = Some((
            "first".into(),
            initial["state_sha256"].as_str().unwrap().into(),
        ));
        p.plan["previous"] = initial["state_sha256"].clone();
        for item in fs::read_dir(p.path("sigs")).unwrap() {
            fs::remove_file(item.unwrap().path()).unwrap();
        }
        let trusted = p.plan["previous"].clone();
        p.plan["previous"] = json!("0".repeat(64));
        p.denied(RELEASE_REQUEST);
        p.plan["previous"] = trusted;
        // An unchanged root starts renewal at targets.
        let renewal: Value = serde_json::from_slice(&p.release_body("targets")).unwrap();
        assert_eq!(renewal["version"], 2);
        p.plan["versions"] = json!({});
        // A withdrawal must include no eligible files, even from the prior export.
        p.denied(RELEASE_REQUEST);
        fs::rename(p.path("files"), p.path("originals")).unwrap();
        fs::create_dir(p.path("files")).unwrap();
        p.sign_release(false);
        let withdrawn = success(p.invoke(RELEASE_EXPORT, "withdrawn"));
        assert_eq!(initial["root_sha256"], withdrawn["root_sha256"]);
        assert_eq!(withdrawn["version"], 2);
        assert_eq!(
            read(&p.path("withdrawn/repository/metadata/2.targets.json"))["signed"]["targets"],
            json!({})
        );
        assert_eq!(
            fs::read_dir(p.path("withdrawn/repository/targets"))
                .unwrap()
                .count(),
            0
        );
        assert_eq!(
            fs::read_dir(p.path("first/repository/targets"))
                .unwrap()
                .count(),
            1
        );
    }
}

#[test]
fn release_rejects_crossed_identities_and_inadequate_role_policy() {
    Project::new().denied(RELEASE_REQUEST);
    let mut p = Project::language_candidate("rust");
    let valid = p.plan.clone();
    for role in ["root", "targets"] {
        p.plan["roles"][role]["threshold"] = json!(1);
        p.denied(RELEASE_REQUEST);
        p.plan = valid.clone();
    }
    for role in ROLES {
        p.plan["roles"][role]["keys"]
            .as_array_mut()
            .unwrap()
            .push(json!(public(&fresh())));
        p.denied(RELEASE_REQUEST);
        p.plan = valid.clone();
    }
    p.plan["language"] = json!("python");
    p.denied(RELEASE_REQUEST);
    p.plan = valid;
    p.plan["roles"]["snapshot"]["keys"] = p.plan["roles"]["timestamp"]["keys"].clone();
    p.denied(RELEASE_REQUEST);
}

#[test]
fn release_rechecks_content_even_when_the_plan_digest_matches() {
    let mut p = Project::language_candidate("python");
    let file = fs::read_dir(p.path("files"))
        .unwrap()
        .next()
        .unwrap()
        .unwrap()
        .path();
    let mut bytes = fs::read(&file).unwrap();
    let version = include_str!("../../languages/python/BUNDLE_VERSION").trim();
    let key = b"assets/third-party-notices.txt";
    let start = bytes.windows(key.len()).position(|x| x == key).unwrap();
    let pos = start
        + bytes[start..]
            .windows(7)
            .position(|x| x == b"sha256:")
            .unwrap()
        + 7;
    let saved = bytes[pos];
    bytes[pos] = if saved == b'a' { b'b' } else { b'a' };
    fs::write(&file, &bytes).unwrap();
    p.plan["versions"][version] = json!(sha(&bytes));
    p.denied(RELEASE_REQUEST);
    bytes[pos] = saved;
    *bytes.last_mut().unwrap() ^= 1;
    fs::write(file, &bytes).unwrap();
    p.plan["versions"][version] = json!(sha(&bytes));
    p.denied(RELEASE_REQUEST);
}

const RELEASE_STAGE: &str = "release-stage";

impl Project {
    fn restore(&self, language: &str, pin: &str, source: &str, output: &str) -> Output {
        Command::new(TOOL)
            .current_dir(self.dir.path())
            .args(["release-restore", language, pin, source, output])
            .output()
            .unwrap()
    }

    fn reject_restore(&self, language: &str, pin: &str, source: &str) {
        let result = self.restore(language, pin, source, "rejected");
        assert_eq!(result.status.code(), Some(1), "{result:?}");
        assert!(!result.stderr.is_empty() && result.stdout.is_empty());
        assert!(!self.path("rejected").exists());
        assert!(!String::from_utf8_lossy(&result.stderr).contains("panicked"));
    }
}

fn entries(path: &Path) -> std::collections::BTreeMap<String, Vec<u8>> {
    fs::read_dir(path)
        .unwrap()
        .map(|entry| {
            let entry = entry.unwrap();
            (
                entry.file_name().into_string().unwrap(),
                fs::read(entry.path()).unwrap(),
            )
        })
        .collect()
}

#[test]
fn github_assets_round_trip_and_preserve_empty_withdrawal() {
    Project::new().denied(RELEASE_STAGE);
    for language in ["rust", "python"] {
        let mut p = Project::language_candidate(language);
        p.denied(RELEASE_STAGE);
        p.sign_release(true);
        let normal = success(p.invoke(RELEASE_EXPORT, "plain"));
        let stage = success(p.invoke(RELEASE_STAGE, "first"));
        assert_eq!(normal["state_sha256"], stage["state_sha256"]);
        assert!(!p.path("plain/assets").exists());
        assert_eq!(
            fs::read(p.path("plain/state.json")).unwrap(),
            fs::read(p.path("first/state.json")).unwrap()
        );
        let pin = stage["assets_sha256"].as_str().unwrap();
        download::accepted(&p, "first", &stage, 1);
        let flat = entries(&p.path("first/assets"));
        assert_eq!(flat.len(), 5);
        let mut manifest = json!({"bundle_id":p.plan["bundle_id"],"files":{},"schema_version":1});
        for (name, bytes) in &flat {
            manifest["files"][name] = json!({"length":bytes.len(),"sha256":sha(bytes)});
        }
        assert_eq!(pin, sha(manifest.to_string().as_bytes()));
        let receipt = success(p.restore(language, pin, "first/assets", "copy"));
        assert_eq!(receipt["assets_sha256"], pin);
        let mut all = std::collections::BTreeMap::new();
        for sub in ["metadata", "targets"] {
            let original = entries(&p.path("plain/repository").join(sub));
            assert_eq!(original, entries(&p.path("copy").join(sub)));
            all.extend(original);
        }
        assert_eq!(flat, all);
        assert!(!p.path("copy/state.json").exists());

        p.previous = Some((
            "first".into(),
            stage["state_sha256"].as_str().unwrap().into(),
        ));
        p.plan["previous"] = stage["state_sha256"].clone();
        p.plan["roles"]["root"]["expires"] = json!("2099-01-01T00:00:00Z");
        p.plan["versions"] = json!({});
        for dir in ["sigs", "files"] {
            for f in fs::read_dir(p.path(dir)).unwrap() {
                fs::remove_file(f.unwrap().path()).unwrap();
            }
        }
        p.sign_release(true);
        let withdrawal = success(p.invoke(RELEASE_STAGE, "withdrawal"));
        download::accepted(&p, "withdrawal", &withdrawal, 0);
        let next = withdrawal["assets_sha256"].as_str().unwrap();
        assert_ne!(next, pin);
        p.reject_restore(language, pin, "withdrawal/assets");
        success(p.restore(language, next, "withdrawal/assets", "withdrawn"));
        let metadata = entries(&p.path("withdrawn/metadata"));
        assert_eq!(metadata.len(), 5);
        assert_eq!(metadata["1.root.json"], flat["1.root.json"]);
        assert!(metadata.contains_key("2.root.json"));
        assert_eq!(metadata, entries(&p.path("withdrawal/assets")));
        assert!(entries(&p.path("withdrawn/targets")).is_empty());
        assert_eq!(flat, entries(&p.path("first/assets")));
    }
}

#[test]
fn github_staging_refuses_linked_signing_inputs() {
    let p = Project::language_candidate("rust");
    p.sign_release(true);
    for input in [
        p.path("plan.json"),
        fs::read_dir(p.path("files"))
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path(),
        fs::read_dir(p.path("sigs"))
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path(),
    ] {
        fs::hard_link(input, p.path("alias")).unwrap();
        p.denied(RELEASE_STAGE);
        fs::remove_file(p.path("alias")).unwrap();
    }
    success(p.invoke(RELEASE_STAGE, "ok"));
}

#[test]
fn github_assets_reject_mixed_changed_and_linked_downloads() {
    let p = Project::language_candidate("rust");
    p.sign_release(true);
    let report = success(p.invoke(RELEASE_STAGE, "export"));
    let pin = report["assets_sha256"].as_str().unwrap();
    let src = "export/assets";
    let files = p.path(src);
    let stamp = files.join("timestamp.json");
    let original = fs::read(&stamp).unwrap();
    p.reject_restore("python", pin, src);
    p.reject_restore("rust", &"0".repeat(64), src);
    p.reject_restore("rust", pin, "export");
    p.reject_restore("rust", pin, "export/repository");
    for output in ["export", "export/assets/nested"] {
        assert_eq!(p.restore("rust", pin, src, output).status.code(), Some(1));
    }
    assert!(!files.join("nested").exists());
    fs::copy(p.path("export/state.json"), files.join("state.json")).unwrap();
    p.reject_restore("rust", pin, src);
    fs::remove_file(files.join("state.json")).unwrap();
    fs::hard_link(&stamp, p.path("alias")).unwrap();
    p.reject_restore("rust", pin, src);
    fs::remove_file(p.path("alias")).unwrap();
    fs::remove_file(&stamp).unwrap();
    p.reject_restore("rust", pin, src);
    let other = Project::language_candidate("rust");
    other.sign_release(true);
    success(other.invoke(RELEASE_STAGE, "other"));
    let different = fs::read(other.path("other/assets/timestamp.json")).unwrap();
    assert_ne!(different, original);
    fs::write(&stamp, different).unwrap();
    p.reject_restore("rust", pin, src);
    fs::write(&stamp, &original).unwrap();
    fs::File::options()
        .write(true)
        .open(&stamp)
        .unwrap()
        .set_len(1024 * 1024 + 1)
        .unwrap();
    p.reject_restore("rust", pin, src);
    fs::write(&stamp, &original).unwrap();
    #[cfg(unix)]
    {
        use std::os::unix::fs::symlink;
        symlink("export", p.path("link")).unwrap();
        p.reject_restore("rust", pin, "link/assets");
        symlink("export/assets", p.path("linked-input")).unwrap();
        p.reject_restore("rust", pin, "linked-input/");
        assert_eq!(
            p.restore("rust", pin, src, "link/elsewhere").status.code(),
            Some(1)
        );
        assert!(!p.path("export/elsewhere").exists());
        assert_eq!(
            p.invoke(RELEASE_STAGE, "link/new-export").status.code(),
            Some(1)
        );
        assert!(!p.path("export/new-export").exists());
        fs::rename(&stamp, p.path("saved")).unwrap();
        symlink("../../saved", &stamp).unwrap();
        p.reject_restore("rust", pin, src);
        fs::remove_file(&stamp).unwrap();
        fs::rename(p.path("saved"), &stamp).unwrap();
    }
    success(p.restore("rust", pin, src, "restored"));
    assert_eq!(
        fs::read(p.path("restored/metadata/timestamp.json")).unwrap(),
        original
    );
}

fn review_plan(language: &str, age_days: i64) -> (Value, String) {
    let mut plan = Project::language_candidate(language).plan;
    let origin = jiff::Timestamp::now().as_second() - 86400 * age_days;
    let utc = |days: i64| {
        jiff::Timestamp::from_second(origin + days * 86400)
            .unwrap()
            .to_string()
    };
    for role in ROLES {
        plan["roles"][role]["expires"] = json!(utc(if role == "root" { 365 } else { 30 }));
    }
    (plan, utc(0))
}

#[test]
fn trial_checks_both_public_plans_without_sharing_their_renewal_dates() {
    let work = tempfile::tempdir().unwrap();
    let rust_path = work.path().join("rust.json");
    let python_path = work.path().join("python.json");
    let (rust, rust_utc) = review_plan("rust", 15);
    let (python, python_utc) = review_plan("python", 1);
    let bytes = format!("{rust}\n");
    fs::write(&rust_path, &bytes).unwrap();
    let check = |plan: &Value| {
        fs::write(&python_path, plan.to_string()).unwrap();
        Command::new(TOOL)
            .current_dir(work.path())
            .args([
                "release-check-plans",
                "rust.json",
                &rust_utc,
                "python.json",
                &python_utc,
            ])
            .output()
            .unwrap()
    };
    let report = success(check(&python));
    assert_eq!(report["rust"]["plan_sha256"], sha(bytes.as_bytes()));
    assert_eq!(
        report["python"]["plan_sha256"],
        sha(python.to_string().as_bytes())
    );
    assert_eq!(report["rust"]["renewal_due"], true);
    assert_eq!(report["python"]["renewal_due"], false);
    assert_eq!(
        report["python"]["effective_expiry"],
        python["roles"]["timestamp"]["expires"]
    );
    assert_eq!(report["rust"]["bundle_id"], "talos-language-rust");
    assert_eq!(report["python"]["bundle_id"], "talos-language-python");
    for role in ROLES {
        let mut crossed = python.clone();
        crossed["roles"][role]["keys"][0] = rust["roles"]["targets"]["keys"][2].clone();
        let output = check(&crossed);
        assert_eq!(output.status.code(), Some(1));
        assert!(output.stdout.is_empty());
        assert!(String::from_utf8_lossy(&output.stderr).contains("shared"));
    }
    assert_eq!(fs::read_to_string(&rust_path).unwrap(), bytes);
    assert_eq!(fs::read_dir(work.path()).unwrap().count(), 2);
}

#[test]
fn trial_refuses_bad_dates_links_and_inconsistent_plan_inputs_without_partial_output() {
    let work = tempfile::tempdir().unwrap();
    let r = work.path().join("rust");
    let p = work.path().join("python");
    let (rust, rt) = review_plan("rust", 1);
    let (python, pt) = review_plan("python", 2);
    fs::write(&r, rust.to_string()).unwrap();
    let check = |path: &Path, time: &str| {
        Command::new(TOOL)
            .current_dir(work.path())
            .arg("release-check-plans")
            .arg("rust")
            .arg(&rt)
            .arg(path.strip_prefix(work.path()).unwrap())
            .arg(time)
            .output()
            .unwrap()
    };
    let reject = |path: &Path, time: &str| {
        let out = check(path, time);
        assert_eq!(out.status.code(), Some(1));
        assert!(out.stdout.is_empty());
        let error = String::from_utf8_lossy(&out.stderr);
        assert!(
            !error.is_empty() && !error.contains("private-marker") && !error.contains("panicked")
        );
    };
    for role in ROLES {
        let mut altered = python.clone();
        altered["roles"][role]["expires"] = rust["roles"][role]["expires"].clone();
        fs::write(&p, altered.to_string()).unwrap();
        reject(&p, &pt);
    }
    for (field, invalid) in [
        ("previous", json!("private-marker")),
        ("language", json!("rust")),
        ("versions", json!({})),
        ("versions", json!({"0.0.1":"private-marker"})),
        ("versions", json!({"private-marker":"a".repeat(64)})),
    ] {
        let mut altered = python.clone();
        altered[field] = invalid;
        fs::write(&p, altered.to_string()).unwrap();
        reject(&p, &pt);
    }
    fs::write(
        &p,
        python.to_string().replacen('{', "{\"previous\":null,", 1),
    )
    .unwrap();
    reject(&p, &pt);
    fs::write(&p, python.to_string()).unwrap();
    reject(&p, "private-marker");
    reject(&p, &pt.replace('Z', "+00:00"));
    let linked = work.path().join("hardlink");
    fs::hard_link(&p, &linked).unwrap();
    reject(&linked, &pt);
    fs::remove_file(&linked).unwrap();
    #[cfg(unix)]
    {
        std::os::unix::fs::symlink(&p, &linked).unwrap();
        reject(&linked, &pt);
    }
    let mut withdrawal = python.clone();
    withdrawal["versions"] = json!({});
    withdrawal["previous"] = json!("b".repeat(64));
    fs::write(&p, withdrawal.to_string()).unwrap();
    let report = success(check(&p, &pt));
    assert_eq!(
        report["python"]["plan_sha256"],
        sha(withdrawal.to_string().as_bytes())
    );
}
