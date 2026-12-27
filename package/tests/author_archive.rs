use std::{fs, path::Path, process::Command};

fn pack(root: &Path, id: &str, language: &str, version: &str) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_talos-plugin-package"))
        .current_dir(root)
        .args([
            "author-archive",
            id,
            language,
            version,
            "provider.wasm",
            "my license",
            "notices",
            "result.tbnd",
        ])
        .output()
        .expect("run the packager")
}

fn inputs() -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    let wasm = wat::parse_str(include_str!("../../examples/plain-text/provider.wat")).unwrap();
    fs::write(root.join("provider.wasm"), wasm).unwrap();
    fs::write(root.join("my license"), b"author license\r\n").unwrap();
    fs::write(root.join("notices"), b"author notices\n").unwrap();
    dir
}

#[test]
fn author_archive_is_reproducible_without_a_checkout_and_never_overwrites() {
    use sha2::{Digest, Sha256};
    let mut results = Vec::new();
    for _ in 0..2 {
        let dir = inputs();
        let root = dir.path();
        let run = || pack(root, "example-solo", "example", "1.2.3");
        let result = run();
        assert!(result.status.success(), "{:?}", result.stderr);
        let file = root.join("result.tbnd");
        let data = fs::read(&file).unwrap();
        assert_eq!(&data[..4], b"TBND");
        assert_eq!(
            String::from_utf8(result.stdout).unwrap(),
            format!(
                "result.tbnd {} bytes sha256:{}\n",
                data.len(),
                hex::encode(Sha256::digest(&data))
            )
        );
        results.push(data);
        fs::write(&file, b"keep").unwrap();
        let rejected = run();
        assert!(!rejected.status.success());
        assert!(rejected.stdout.is_empty());
        assert_eq!(fs::read(file).unwrap(), b"keep");
    }
    assert_eq!(results[0], results[1]);
}

#[test]
fn local_guest_names_do_not_change_the_published_reservations() {
    // ADR 005 keeps independent authors' histories usable. Matching a local
    // filename gives a third party no trust or release credentials.
    let dir = inputs();
    let output = pack(dir.path(), "talos-language-go", "go", "1.2.3");
    assert!(output.status.success(), "{:?}", output.stderr);
}

#[test]
fn invalid_identity_and_version_leave_no_output() {
    let dir = inputs();
    let root = dir.path();
    let reject = |id: &str, language: &str, version: &str| {
        let output = pack(root, id, language, version);
        assert_eq!(output.status.code(), Some(1), "{id} {language} {version}");
        assert!(output.stdout.is_empty());
        assert!(!root.join("result.tbnd").exists());
    };
    for bad in [
        "",
        "_name",
        "-x",
        "a.b",
        "A",
        "a/b",
        "a\nx",
        "a\"",
        " ",
        "nul",
        "aux",
        "con",
        "prn",
        "com1",
        "lpt9",
        &"z".repeat(65),
    ] {
        reject(bad, "example", "0.0.1");
        reject("example-solo", bad, "0.0.1");
    }
    for id in [
        "com0",
        "lpt0",
        "talos-languages",
        "talos-language-rust",
        "talos-language-python",
    ] {
        reject(id, "rust", "1.0.0");
    }
    for language in [
        "py", "rs", "js", "ts", "tsx", "jsx", "sh", "zsh", "cc", "cxx", "cs", "yml", "md",
    ] {
        reject("example-solo", language, "1.0.0");
    }
    for version in [
        "1.0",
        "01.0.0",
        "+1.0.0",
        "1.2.3.4",
        "1.0.0\n",
        "1.0.4294967296",
    ] {
        reject("example-solo", "example", version);
    }
    assert!(
        pack(root, &"a".repeat(64), "x_1", "0.0.4294967295")
            .status
            .success()
    );
}

#[test]
fn bad_files_do_not_change_the_inputs_or_create_an_archive() {
    for (name, limit) in [("provider.wasm", 16), ("my license", 64), ("notices", 64)] {
        let dir = inputs();
        let root = dir.path();
        let file = root.join(name);
        let reject = || {
            let output = pack(root, "example-solo", "example", "1.0.0");
            assert_eq!(output.status.code(), Some(1));
            assert!(output.stdout.is_empty());
            assert!(!root.join("result.tbnd").exists());
        };
        let source = root.join("original");
        fs::rename(&file, &source).unwrap();
        let bytes = fs::read(&source).unwrap();
        reject();
        fs::File::create(&file).unwrap();
        reject();
        assert_eq!(fs::metadata(&file).unwrap().len(), 0);
        let size = limit * 1024 * 1024 + 1;
        fs::File::create(&file).unwrap().set_len(size).unwrap();
        reject();
        assert_eq!(fs::metadata(&file).unwrap().len(), size);
        if name == "provider.wasm" {
            let incompatible = wat::parse_str("(module)").unwrap();
            fs::write(&file, &incompatible).unwrap();
            reject();
            assert_eq!(fs::read(&file).unwrap(), incompatible);
        }
        fs::remove_file(&file).unwrap();
        #[cfg(unix)]
        {
            std::os::unix::fs::symlink(&source, &file).unwrap();
            reject();
            assert!(file.is_symlink());
            fs::remove_file(&file).unwrap();
        }
        fs::create_dir(&file).unwrap();
        reject();
        assert!(file.is_dir());
        assert_eq!(fs::read(&source).unwrap(), bytes);
    }
}
