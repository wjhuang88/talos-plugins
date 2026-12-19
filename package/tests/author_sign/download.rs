//! Compare both GitHub views of a renewable export with independent release pins.
use super::*;

const COMMIT: &str = "0123456789abcdef0123456789abcdef01234567";
const API: &str = "https://api.github.com/repos/wjhuang88/talos-plugins/releases";
const WEB: &str = "https://github.com/wjhuang88/talos-plugins/releases/download";

struct Download<'a> {
    project: &'a Project,
    args: Vec<String>,
    release: Value,
    pages: Value,
    tag: String,
}

impl<'a> Download<'a> {
    fn new(p: &'a Project, phase: &str, dir: &str, report: &Value) -> Self {
        let language = p.plan["language"].as_str().unwrap();
        let tag = format!("bundle-talos-language-{language}-v1.7.4");
        let path = format!("{dir}/assets");
        let files = entries(&p.path(&path));
        let assets: Vec<_> = files
            .iter()
            .enumerate()
            .map(|(i, (name, bytes))| {
                let id = i + 101;
                json!({"id":id, "url":format!("{API}/assets/{id}"), "name":name,
                "browser_download_url":format!("{WEB}/{tag}/{name}"),
                "state":"uploaded","size":bytes.len(),"digest":format!("sha256:{}", sha(bytes))})
            })
            .collect();
        let draft = phase == "draft";
        let release = json!({"url":format!("{API}/42"), "id":42, "tag_name":tag,
            "assets_url":format!("{API}/42/assets"), "assets":assets, "draft":draft,
            "target_commitish":"main", "published_at":(!draft).then_some("2026-12-18T00:00:00Z")});
        let args = [
            language,
            "1.7.4",
            "42",
            phase,
            COMMIT,
            report["root_sha256"].as_str().unwrap(),
            report["assets_sha256"].as_str().unwrap(),
            "evidence",
            &path,
        ]
        .map(str::to_owned)
        .to_vec();
        Self {
            project: p,
            args,
            release,
            pages: json!([assets]),
            tag: format!("{COMMIT}\trefs/tags/{tag}\n"),
        }
    }

    fn run(&self) -> Output {
        let evidence = self.project.path("evidence");
        fs::create_dir_all(&evidence).unwrap();
        fs::write(evidence.join("tag.txt"), &self.tag).unwrap();
        fs::write(evidence.join("release.json"), self.release.to_string()).unwrap();
        fs::write(evidence.join("assets.json"), self.pages.to_string()).unwrap();
        self.invoke()
    }

    fn invoke(&self) -> Output {
        Command::new(TOOL)
            .arg("release-check-download")
            .args(&self.args)
            .current_dir(self.project.dir.path())
            .output()
            .unwrap()
    }

    fn reject(out: Output) {
        assert_eq!(out.status.code(), Some(1), "{out:?}");
        let msg = String::from_utf8_lossy(&out.stderr);
        assert!(
            out.stdout.is_empty()
                && !msg.is_empty()
                && !msg.contains("panicked")
                && !msg.contains("SENSITIVE"),
            "{out:?}"
        );
    }
}

pub(super) fn accepted(p: &Project, dir: &str, report: &Value, targets: usize) {
    for phase in ["draft", "public"] {
        let mut d = Download::new(p, phase, dir, report);
        if phase == "public" {
            let reference = d.tag.split_once('\t').unwrap().1.trim();
            d.tag = format!(
                "{}\t{reference}\n{COMMIT}\t{reference}^{{}}\n",
                "a".repeat(40)
            );
            d.pages[0].as_array_mut().unwrap().reverse();
        }
        let result = success(d.run());
        assert_eq!(
            result,
            json!({"tag":d.release["tag_name"],"release_id":42,"phase":phase,
            "source_commit":COMMIT,"bundle_id":p.plan["bundle_id"], "root_sha256":report["root_sha256"],
            "assets_sha256":report["assets_sha256"],"version":report["version"],"targets":targets,
            "files":d.release["assets"].as_array().unwrap().len()})
        );
    }
}

#[test]
fn reject_wrong_release_tag_phase_source_and_pins() {
    let p = Project::language_candidate("rust");
    p.sign_release(true);
    let stage = success(p.invoke(RELEASE_STAGE, "stage"));
    let mut draft = Download::new(&p, "draft", "stage", &stage);
    let file = draft.pages[0][0]["name"].as_str().unwrap();
    let temp = json!(format!("{WEB}/untagged-2468/{file}"));
    draft.pages[0][0]["browser_download_url"] = temp.clone();
    Download::reject(draft.run());
    draft.release["assets"][0]["browser_download_url"] = temp;
    success(draft.run());
    draft.args[3] = "public".into();
    draft.release["draft"] = json!(false);
    draft.release["published_at"] = json!("2026-12-18T00:00:00Z");
    Download::reject(draft.run());
    let mut d = Download::new(&p, "public", "stage", &stage);
    success(d.run());
    for (i, wrong) in [
        (0, "python"),
        (1, "1.7.3"),
        (1, "01.7.4"),
        (2, "43"),
        (2, "042"),
        (3, "draft"),
        (4, &"b".repeat(40)),
        (5, &"b".repeat(64)),
        (6, &"c".repeat(64)),
    ] {
        let saved = std::mem::replace(&mut d.args[i], wrong.to_owned());
        Download::reject(d.run());
        d.args[i] = saved;
    }
    let orig = d.tag.clone();
    for bad in [
        orig.replace("tags/", "heads/"),
        orig.replace("1.7.4", "1.7.3"),
        orig.repeat(2),
        format!(
            "{orig}{}\trefs/tags/bundle-talos-language-rust-v1.7.4^{{}}\n",
            "f".repeat(40)
        ),
        orig.replace(COMMIT, "SENSITIVE"),
        orig.replace("1.7.4", "1.7.4^{}"),
    ] {
        d.tag = bad;
        Download::reject(d.run());
    }
    d.tag = orig;
    for (field, value) in [
        ("tag_name", json!("SENSITIVE")),
        ("draft", json!(true)),
        ("id", json!(43)),
        ("published_at", json!(null)),
        ("url", json!("https://example.org")),
        ("assets_url", json!(format!("{API}/41/assets"))),
    ] {
        let prev = std::mem::replace(&mut d.release[field], value);
        Download::reject(d.run());
        d.release[field] = prev;
    }
    success(d.run());
}

#[test]
fn reject_mixed_pages_and_changed_downloads() {
    let p = Project::language_candidate("python");
    p.sign_release(true);
    let stage = success(p.invoke(RELEASE_STAGE, "stage"));
    let mut d = Download::new(&p, "public", "stage", &stage);
    success(d.run());
    let assets = d.release["assets"].clone();
    let original = d.pages.clone();
    for bad in [
        json!([]),
        json!([[]]),
        json!([assets, assets]),
        json!([&assets.as_array().unwrap()[1..]]),
        json!([[assets[0]], &assets.as_array().unwrap()[1..]]),
    ] {
        d.pages = bad;
        Download::reject(d.run());
    }
    d.pages = original;
    for (k, v) in [
        ("id", json!(102)),
        ("url", json!("SENSITIVE")),
        ("name", assets[1]["name"].clone()),
        ("size", json!(0)),
        ("state", json!("starter")),
        ("digest", json!(format!("sha256:{}", "b".repeat(64)))),
        (
            "browser_download_url",
            json!("https://example.org/SENSITIVE"),
        ),
    ] {
        d.pages[0][0][k] = v.clone();
        Download::reject(d.run());
        d.release["assets"][0][k] = v;
        Download::reject(d.run());
        d.release["assets"] = assets.clone();
        d.pages[0] = assets.clone();
    }
    success(d.run());
    let f = p.path("stage/assets/timestamp.json");
    let saved = fs::read(&f).unwrap();
    fs::write(&f, b"SENSITIVE").unwrap();
    Download::reject(d.invoke());
    fs::write(&f, saved).unwrap();
    let extra = p.path("stage/assets/other");
    fs::write(&extra, b"SENSITIVE").unwrap();
    Download::reject(d.invoke());
    fs::remove_file(&extra).unwrap();
    let raw = p.path("evidence/release.json");
    let json = fs::read_to_string(&raw).unwrap();
    fs::write(&raw, json.replacen('{', r#"{"id":"SENSITIVE","#, 1)).unwrap();
    Download::reject(d.invoke());
    success(d.run());
    fs::hard_link(&raw, p.path("duplicate")).unwrap();
    Download::reject(d.invoke());
}

#[test]
fn compare_multiple_pages_with_the_full_release_and_exact_inventory() {
    // Exercise pagination with small files. Host eligibility is a separate check.
    let p = Project::language_candidate("rust");
    let dir = p.path("snapshot/assets");
    fs::create_dir_all(&dir).unwrap();
    for name in [
        "1.root.json",
        "2.targets.json",
        "2.snapshot.json",
        "timestamp.json",
    ] {
        fs::write(dir.join(name), name).unwrap();
    }
    for i in 0..197 {
        let bytes = i.to_string();
        let prefix = sha(bytes.as_bytes());
        fs::write(
            dir.join(format!(
                "{prefix}.talos-language-rust-0.1.{i}-portable.tbnd"
            )),
            bytes,
        )
        .unwrap();
    }
    let mut inventory = json!({"schema_version":1,"bundle_id":"talos-language-rust","files":{}});
    for (name, bytes) in entries(&dir) {
        inventory["files"][name] = json!({"length":bytes.len(),"sha256":sha(&bytes)});
    }
    let report = json!({"assets_sha256":sha(inventory.to_string().as_bytes()),"root_sha256":sha(b"1.root.json")});
    let mut d = Download::new(&p, "public", "snapshot", &report);
    let assets = d.release["assets"].as_array().unwrap();
    let chunks = assets.chunks(100).collect::<Vec<_>>();
    d.pages = json!(chunks);
    assert_eq!(success(d.run())["files"], 201);
    d.pages[2][0] = d.pages[1][0].clone();
    Download::reject(d.run());
    d.pages = json!(chunks);
    d.pages[1][42]["id"] = json!(8093);
    d.pages[1][42]["url"] = json!(format!("{API}/assets/8093"));
    Download::reject(d.run());
    d.pages = json!(chunks);
    d.pages.as_array_mut().unwrap().pop();
    Download::reject(d.run());
    d.pages = json!(chunks);
    d.pages[0][0]["browser_download_url"] = json!(format!("{WEB}/untagged-123/draft"));
    Download::reject(d.run());
}

#[test]
fn reject_malformed_or_linked_evidence_and_keep_the_download_intact() {
    let p = Project::language_candidate("python");
    p.sign_release(true);
    let report = success(p.invoke(RELEASE_STAGE, "stage"));
    let d = Download::new(&p, "draft", "stage", &report);
    let before = entries(&p.path("stage/assets"));
    success(d.run());
    let tag = p.path("evidence/tag.txt");
    let path = p.path("evidence/assets.json");
    fs::write(&tag, vec![b'0'; 1025]).unwrap();
    Download::reject(d.invoke());
    success(d.run());
    fs::write(&path, vec![b' '; 2 * 1024 * 1024 + 1]).unwrap();
    Download::reject(d.invoke());
    fs::write(&path, d.pages.to_string().replacen('{', r#"{"size":3,"#, 1)).unwrap();
    Download::reject(d.invoke());
    fs::write(&path, b"[[[]]]").unwrap();
    Download::reject(d.invoke());
    fs::remove_file(&path).unwrap();
    Download::reject(d.invoke());
    success(d.run());
    #[cfg(unix)]
    {
        let dir = p.path("evidence");
        fs::rename(&dir, p.path("moved")).unwrap();
        std::os::unix::fs::symlink("moved", &dir).unwrap();
        Download::reject(d.invoke());
        fs::remove_file(&dir).unwrap();
        fs::rename(p.path("moved"), &dir).unwrap();
        fs::rename(&tag, p.path("saved")).unwrap();
        std::os::unix::fs::symlink("../saved", &tag).unwrap();
        Download::reject(d.invoke());
    }
    assert_eq!(entries(&p.path("stage/assets")), before);
}
