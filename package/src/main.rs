//! Offline packaging of language guests and native helpers.

use sha2::{Digest, Sha256};
use std::{error::Error, fs, io::Read, path::Path};
use wasmparser::{ExternalKind, Operator, Parser, Payload, ValType, Validator};

mod archive;
mod author;
mod candidate;
mod local_language;

// Signing and release tools retain the original two-language inventory.
fn bundle_version(language: &str) -> Result<&'static str, Box<dyn Error>> {
    let version = match language {
        "rust" => include_str!("../../languages/rust/BUNDLE_VERSION"),
        "python" => include_str!("../../languages/python/BUNDLE_VERSION"),
        _ => return Err("expected rust or python".into()),
    }
    .trim();
    check_version(version)?;
    Ok(version)
}

fn package_version(language: &str) -> Result<&'static str, Box<dyn Error>> {
    if matches!(language, "rust" | "python") {
        return bundle_version(language);
    }
    let local = local_language::lookup(language).ok_or("unknown language package")?;
    check_version(local.version)?;
    Ok(local.version)
}

fn check_version(version: &str) -> Result<(), Box<dyn Error>> {
    let mut parts = version.split('.');
    for _ in 0..3 {
        let part = parts.next().ok_or("incomplete bundle version")?;
        if part.parse::<u32>()?.to_string() != part {
            return Err("invalid bundle version".into());
        }
    }
    if parts.next().is_some() {
        return Err("invalid bundle version".into());
    }
    Ok(())
}

fn verify(bytes: &[u8]) -> Result<(), Box<dyn Error>> {
    Validator::new().validate_all(bytes)?;
    let mut version_index = None;
    let mut functions = Vec::new();
    let mut exports = Vec::new();
    let mut types = Vec::new();
    let mut function_types = Vec::new();
    for payload in Parser::new(0).parse_all(bytes) {
        match payload? {
            Payload::Version { encoding, .. } if encoding != wasmparser::Encoding::Module => {
                return Err("language guest must be a core WASM module".into());
            }
            Payload::MemorySection(section) => {
                if section.count() != 1 {
                    return Err("language guest requires exactly one memory".into());
                }
                for memory in section {
                    let memory = memory?;
                    if memory.memory64 || memory.shared || memory.initial > 1024 {
                        return Err("language guest memory exceeds ABI/resource contract".into());
                    }
                }
            }
            Payload::TypeSection(section) => {
                for ty in section.into_iter_err_on_gc_types() {
                    types.push(ty?);
                }
            }
            Payload::FunctionSection(section) => {
                for ty in section {
                    function_types.push(ty? as usize);
                }
            }
            Payload::ImportSection(section) if section.count() != 0 => {
                return Err("language guests must have no imports".into());
            }
            Payload::StartSection { .. } => {
                return Err("language guests must have no start function".into());
            }
            Payload::ExportSection(section) => {
                for export in section {
                    let export = export?;
                    exports.push((export.name.to_owned(), export.kind, export.index));
                    if export.name == "talos_language_abi_version"
                        && export.kind == ExternalKind::Func
                    {
                        version_index = Some(export.index as usize);
                    }
                }
            }
            Payload::CodeSectionEntry(body) => {
                let mut ops = body.get_operators_reader()?;
                let constant_version = matches!(ops.read()?, Operator::I32Const { value: 2 })
                    && matches!(ops.read()?, Operator::End)
                    && ops.eof();
                functions.push(constant_version);
            }
            _ => {}
        }
    }
    if !version_index
        .and_then(|index| functions.get(index))
        .copied()
        .unwrap_or(false)
    {
        return Err("version export must return constant ABI version 2".into());
    }
    for (name, kind) in [
        ("memory", ExternalKind::Memory),
        ("talos_language_alloc", ExternalKind::Func),
        ("talos_language_run", ExternalKind::Func),
    ] {
        if !exports
            .iter()
            .any(|(export, export_kind, _)| export == name && *export_kind == kind)
        {
            return Err(format!("missing required export: {name}").into());
        }
    }
    for (name, parameters, results) in [
        ("talos_language_abi_version", &[][..], &[ValType::I32][..]),
        (
            "talos_language_alloc",
            &[ValType::I32][..],
            &[ValType::I32][..],
        ),
        (
            "talos_language_run",
            &[ValType::I32, ValType::I32][..],
            &[ValType::I64][..],
        ),
    ] {
        let signature = exports
            .iter()
            .find(|(export, _, _)| export == name)
            .and_then(|(_, _, index)| function_types.get(*index as usize))
            .and_then(|index| types.get(*index));
        if !signature.is_some_and(|ty| ty.params() == parameters && ty.results() == results) {
            return Err(format!("incorrect ABI signature: {name}").into());
        }
    }
    Ok(())
}

fn read_input(path: &Path, limit_mib: u64) -> Result<Vec<u8>, Box<dyn Error>> {
    if !path.symlink_metadata()?.is_file() {
        return Err(format!("expected a regular file at {}", path.display()).into());
    }
    let limit = limit_mib * 1024 * 1024;
    let input = fs::File::open(path)?;
    let metadata = input.metadata()?;
    if !metadata.is_file() || !(1..=limit).contains(&metadata.len()) {
        return Err(format!(
            "expected a nonempty file up to {limit_mib} MiB at {}",
            path.display()
        )
        .into());
    }
    let mut bytes = Vec::new();
    input.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 != metadata.len() {
        return Err(format!("input length changed while reading {}", path.display()).into());
    }
    Ok(bytes)
}

fn read_guest(artifact: &Path) -> Result<Vec<u8>, Box<dyn Error>> {
    let bytes = read_input(artifact, 16)?;
    // Target-specific Cargo settings may take precedence over path remapping.
    if let Some(home) = std::env::var_os("CARGO_HOME") {
        let registry = std::path::absolute(home)?.join("registry").join("src");
        let prefix = registry.as_os_str().as_encoded_bytes();
        if bytes.windows(prefix.len()).any(|window| window == prefix) {
            return Err(
                "embedded local Cargo registry path, check target rustflags and rebuild".into(),
            );
        }
    }
    std::panic::catch_unwind(|| verify(&bytes).map_err(|err| err.to_string()))
        .map_err(|_| "WASM validation panicked")??;
    Ok(bytes)
}

fn digest(bytes: &[u8]) -> String {
    let mut digest = String::from("sha256:");
    for byte in Sha256::digest(bytes) {
        use std::fmt::Write;
        write!(digest, "{byte:02x}").expect("write to String");
    }
    digest
}

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if let [command, source, run, attempt, record, inputs, output] = args.as_slice()
        && command == "sign-computer-fixtures"
    {
        return std::panic::catch_unwind(|| {
            candidate::computer::publish(
                source.to_str().ok_or("invalid source")?,
                run.to_str().ok_or("invalid run")?,
                attempt.to_str().ok_or("invalid attempt")?,
                Path::new(record),
                Path::new(inputs),
                Path::new(output),
            )
        })
        .map_err(|_| "Computer fixture signing failed")?;
    }
    if let [command, target, helper, output] = args.as_slice()
        && (command == "browser" || command == "browser-qualification")
    {
        return archive::browser(
            target.to_str().ok_or("invalid Browser target")?,
            Path::new(helper),
            Path::new(output),
            command == "browser-qualification",
        );
    }
    if let [command, target, helper, output] = args.as_slice()
        && (command == "computer-fixture"
            || command == "computer"
            || command == "computer-actions"
            || command == "computer-visual")
    {
        let target = target.to_str().ok_or("invalid Computer target")?;
        if command == "computer-fixture" {
            return archive::computer_fixture(target, Path::new(helper), Path::new(output));
        }
        return archive::computer(
            target,
            Path::new(helper),
            Path::new(output),
            if command == "computer-visual" {
                archive::ComputerProfile::Visual
            } else if command == "computer-actions" {
                archive::ComputerProfile::Actions
            } else {
                archive::ComputerProfile::Legacy
            },
        );
    }
    use author::{Action, Publisher};
    let signing = match args.first().and_then(|command| command.to_str()) {
        Some("author-request") => Some((Publisher::Independent, Action::Request)),
        Some("author-export") => Some((Publisher::Independent, Action::Export)),
        Some("release-check-plans") => Some((Publisher::Release, Action::CheckPlans)),
        Some("release-request") => Some((Publisher::Release, Action::Request)),
        Some("release-export") => Some((Publisher::Release, Action::Export)),
        Some("release-stage") => Some((Publisher::Release, Action::Stage)),
        Some("release-check-download") => Some((Publisher::Release, Action::CheckDownload)),
        Some("release-restore") => Some((Publisher::Release, Action::Restore)),
        _ => None,
    };
    if let Some((publisher, action)) = signing {
        let report = std::panic::catch_unwind(|| author::run(publisher, action, &args[1..]))
            .map_err(|_| "offline repository preparation failed")??;
        println!("{report}");
        return Ok(());
    }
    if let [
        command,
        id,
        language,
        version,
        module,
        license,
        notices,
        output,
    ] = args.as_slice()
        && command == "author-archive"
    {
        return archive::author_archive(
            id.to_str().ok_or("invalid bundle ID")?,
            language.to_str().ok_or("invalid language")?,
            version.to_str().ok_or("invalid version")?,
            Path::new(module),
            Path::new(license),
            Path::new(notices),
            Path::new(output),
        );
    }
    if let [command, language, bundles, build, output] = args.as_slice()
        && command == "sign-candidate"
    {
        let language = language.to_str().ok_or("invalid language")?;
        return std::panic::catch_unwind(|| {
            candidate::publish(
                language,
                Path::new(bundles),
                Path::new(build),
                Path::new(output),
            )
        })
        .map_err(|_| "candidate signing failed")?;
    }
    if let [command, language, artifact, output] = args.as_slice()
        && command == "archive"
    {
        return archive::package(
            language.to_str().ok_or("invalid language")?,
            Path::new(artifact),
            Path::new(output),
        );
    }
    let [language, artifact, destination] = args.as_slice() else {
        return Err("usage: talos-plugin-package LANGUAGE ARTIFACT.wasm NEW_BUNDLE_DIRECTORY\n       talos-plugin-package browser|browser-qualification LINUX_TARGET HELPER NEW_FILE.tbnd\n       talos-plugin-package computer TARGET HELPER NEW_FILE.tbnd\n       talos-plugin-package computer-actions TARGET HELPER NEW_FILE.tbnd\n       talos-plugin-package computer-visual TARGET HELPER NEW_FILE.tbnd\n       talos-plugin-package computer-fixture TARGET HELPER NEW_FILE.tbnd\n       talos-plugin-package sign-computer-fixtures SOURCE RUN ATTEMPT RECORD INPUTS NEW_REPOSITORY\n       talos-plugin-package archive LANGUAGE ARTIFACT.wasm NEW_BUNDLE.tbnd\n       talos-plugin-package author-archive ID LANGUAGE VERSION MODULE.wasm LICENSE NOTICES NEW_FILE.tbnd\n       talos-plugin-package author-request PLAN FILES SIGNATURES NEW_BODY [PREVIOUS STATE_SHA256]\n       talos-plugin-package author-export PLAN FILES SIGNATURES NEW_DIRECTORY [PREVIOUS STATE_SHA256]\n       talos-plugin-package release-check-plans RUST_PLAN RUST_UTC PYTHON_PLAN PYTHON_UTC\n       talos-plugin-package release-request PLAN FILES SIGNATURES NEW_BODY [PREVIOUS STATE_SHA256]\n       talos-plugin-package release-export PLAN FILES SIGNATURES NEW_DIRECTORY [PREVIOUS STATE_SHA256]\n       talos-plugin-package release-stage PLAN FILES SIGNATURES NEW_DIRECTORY [PREVIOUS STATE_SHA256]\n       talos-plugin-package release-check-download rust|python SNAPSHOT RELEASE_ID draft|public COMMIT ROOT_SHA256 ASSETS_SHA256 EVIDENCE ASSETS\n       talos-plugin-package release-restore rust|python ASSETS_SHA256 ASSETS NEW_REPOSITORY\n       talos-plugin-package sign-candidate rust|python BUNDLES WASM_BUILD_DIR NEW_REPOSITORY".into());
    };
    let language = language.to_str().ok_or("invalid language")?;
    let version = package_version(language)?;
    let bytes = read_guest(Path::new(artifact))?;
    let digest = digest(&bytes);
    let manifest = format!(
        "schema_version = 1\n\n[bundle]\nname = \"talos-language-{language}\"\nversion = \"{}\"\ncarrier = \"wasm\"\nartifact = \"provider.wasm\"\ndigest = \"{digest}\"\ndescription = \"Source-only {language} Tree-sitter provider; requires language ABI v2 host\"\n\n[language_provider]\nlanguage = \"{language}\"\nartifact = \"provider.wasm\"\n",
        version
    );
    // Never overwrite an existing package, install destination, or user directory.
    // All artifact validation completes before creating the explicitly chosen output.
    let destination = Path::new(destination);
    fs::create_dir(destination)?;
    // The existing explicit --plugin / lifecycle loader consumes the legacy
    // activation filename. Derive it from the same identity, without inventing
    // an install-implies-activation path or changing the host's loader policy.
    let activation = format!(
        "[plugin]\nname = \"talos-language-{language}\"\nversion = \"{}\"\ncarrier = \"wasm\"\nartifact = \"provider.wasm\"\n\n[language_provider]\nlanguage = \"{language}\"\nartifact = \"provider.wasm\"\n",
        version
    );
    let written = (|| -> Result<(), std::io::Error> {
        fs::write(destination.join("provider.wasm"), bytes)?;
        fs::write(destination.join("manifest.toml"), manifest)?;
        fs::write(destination.join("talos-plugin.toml"), activation)?;
        Ok(())
    })();
    if let Err(error) = written {
        return Err(format!("package incomplete at {}: {error}; nothing installed or activated; inspect and remove this incomplete output before retrying", destination.display()).into());
    }
    println!(
        "packaged {language}: {} ({digest}); not installed or activated",
        destination.display()
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::verify;

    pub(super) const VALID: &str = r#"(module
        (memory (export "memory") 1)
        (func (export "talos_language_abi_version") (result i32) i32.const 2)
        (func (export "talos_language_alloc") (param i32) (result i32) i32.const 1024)
        (func (export "talos_language_run") (param i32 i32) (result i64) i64.const 0)
    )"#;

    #[test]
    fn accepts_only_core_version_two_no_import_no_start_abi() {
        verify(&wat::parse_str(VALID).expect("valid module")).expect("valid contract");
        for invalid in [
            VALID.replace("i32.const 2", "i32.const 1"),
            VALID.replace("i32.const 2", "i32.const 1 i32.const 1 i32.add"),
            VALID.replace("(param i32) (result i32)", "(result i32)"),
            VALID.replace("(param i32 i32) (result i64)", "(param i32) (result i64)"),
            VALID.replace("(module", "(module (func $start) (start $start)"),
            VALID.replace("(module", "(module (import \"host\" \"call\" (func))"),
            VALID.replace(
                "(memory (export \"memory\") 1)",
                "(memory (export \"memory\") i64 1)",
            ),
            VALID.replace(
                "(memory (export \"memory\") 1)",
                "(memory (export \"memory\") 1 1 shared)",
            ),
            VALID.replace(
                "(memory (export \"memory\") 1)",
                "(memory (export \"memory\") 1025)",
            ),
        ] {
            let bytes = wat::parse_str(&invalid).expect("negative WAT syntax");
            assert!(
                verify(&bytes).is_err(),
                "accepted invalid contract: {invalid}"
            );
        }
        assert!(verify(&wat::parse_str("(component)").expect("component")).is_err());
        assert!(verify(b"not WASM").is_err());
    }
}
