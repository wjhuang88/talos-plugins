# Talos official plugins

The [current migration](https://github.com/wjhuang88/talos/issues/1189) uses a single portable `.tbnd` on demand from GitHub Releases. Direct 0.3.0 files are available for [Rust](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-rust-v0.3.0/c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210.talos-language-rust-0.3.0-portable.tbnd) and [Python](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-python-v0.3.0/fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645.talos-language-python-0.3.0-portable.tbnd). A direct file download does not verify publisher identity. Follow the [handoff record](docs/tasks/language-extraction.md#current-language-handoff) for host support. [Trust and keys](https://github.com/wjhuang88/talos/issues/1447) and [platform selection](docs/tasks/distribution-followup.md) are deferred.

This repository maintains the official language guests, Computer helper, Browser executor, backend tests, packaging and GitHub Release assets. Talos owns the permission boundary, installer, discovery, public contracts and independently released Bundle Test Kit.

On a [Talos build containing 56b45f39](https://github.com/wjhuang88/talos/blob/56b45f39cbb36f14336d3860eb6c740c4685838a/docs/reference/LANGUAGE-DOWNLOAD.md#add-a-github-release), use `talos bundle add rust` or `talos bundle add python`. Each command fetches only the selected 0.3.0 file. Start a new CLI or TUI session to use the language offline. The isolated guest receives matching source on first use. Run `talos bundle list` to inspect local packages or `talos bundle remove rust` to remove just the Rust download for future sessions. The current CLI path needs no external interpreter, signing setup or plugin checkout.

Developers can [build a single guest](#build-and-check-one-language) or [test the Computer simulator](#build-the-computer-helper) in this checkout alone.

On Linux x86_64, [build a local Browser bundle](browser/README.md#build-a-local-native-package)
and [try an isolated session](browser/README.md#try-the-isolated-browser-session)
with the [tested Talos CLI](docs/tasks/browser-extraction.md#b6-installed-acceptance).
You can inspect three frames, approve one click and read back its effect
in a disposable Chromium instance. The helper serves only fixed local
pages. Chromium uses a fresh profile. There is no public Browser download.

### Earlier signed CLI

With the existing Talos v0.12.0-preview.2 signed client, install the [Rust](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-rust-v0.3.0) or [Python](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-python-v0.3.0) **0.3.0 developer preview** on demand. Each signed portable `.tbnd` contains one language. Read the [release record](docs/releases/language-0.3.0.md) for expiry, verification and recovery. Use a separate private store, authenticate each initial root independently and [review the exact download](https://github.com/wjhuang88/talos/blob/7d0d89e83c765afe62403779b4faf64fb7d596bc/docs/reference/LANGUAGE-DOWNLOAD.md#use-github-releases). The host has no built-in publisher entry. Installation leaves the plugin inactive.

The [five-platform check](docs/tasks/language-extraction.md#public-installation-on-2026-12-21) records the published CLI and the behavior of both previews together. For development, [check both versions of one signed CI artifact with the standalone Kit](docs/language-ci.md#check-one-download-with-the-standalone-kit). Those CI roots are disposable. See the [migration register](docs/migration.md) for accepted components and pending gates. Contributors start with [AGENTS.md](AGENTS.md).

[Project documentation](docs/README.md) lists the accountable maintainer and the entry point for each record.

Original project work is licensed under [Apache-2.0](LICENSE). Imported components retain their applicable licenses and notices.

## Build the Computer helper

Computer packages follow the [five Talos release targets](computer/README.md#package-the-fixture). Use [Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5) for [Linux musl downloads](https://github.com/wjhuang88/talos/pull/1498) and local packages for [macOS](https://github.com/wjhuang88/talos/pull/1507) and [Windows x64](computer/README.md#use-the-windows-preview-in-chat). Talos v0.12.0-preview.4 predates Computer sessions.

Run `talos diagnostics computer` to check the CLI target. In `talos --tui`, enter [`/computer enable`](computer/README.md#request-the-linux-preview-in-chat) to request the matching [Linux 0.1.0 developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-linux-musl). Review the URL, size and [SHA-256](docs/releases/computer-0.1.0-linux-musl.md#qualified-packages) before approving the download. Talos can reuse the verified file offline. Selecting an application and approving each operation are separate steps. The [earlier GNU preview](docs/releases/computer-0.1.0.md) remains available for compatible source builds.

For the standalone CLI, [verify a downloaded file](docs/releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24) or [build a local AT-SPI TBND](computer/README.md#use-a-local-linux-session). Supply its digest and the application PID. The host retains uncertain writes for manual recovery. Developers can [embed the Rust backend](computer/README.md#embed-the-backend-in-rust) or [qualify a disposable desktop](computer/README.md#qualify-a-disposable-desktop).

The [macOS 0.1.0 developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-macos) includes Apple Silicon and Intel Mac. [Verify the matching file](docs/releases/computer-0.1.0-macos.md#download-and-verify), then use [`/computer enable SHA256 /absolute/path/to/file.tbnd`](computer/README.md#use-the-macos-preview-in-chat). Apple Silicon has [device observations across several development builds](docs/releases/computer-0.1.0-macos.md#scope-of-approval). [Intel Mac has secondary support](computer/README.md#intel-mac-secondary-support). Interactive Accessibility behavior on Intel remains unverified.

For the [Windows x64 0.1.0 developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-windows), [verify the TBND](docs/releases/computer-0.1.0-windows.md#download-and-verify) and [select it by digest and absolute path](computer/README.md#use-the-windows-preview-in-chat). The [WinForms tests](docs/releases/computer-0.1.0-windows.md#windows-source-acceptance) cover the source fix. The published file passed installed-host checks without desktop access.

From a fresh checkout, run the fixture in its own Rust workspace. It uses a simulated desktop and needs no Talos checkout or desktop permission.

```sh
cd computer
cargo test --locked --no-default-features
cargo run --locked --quiet < v1/request.json
```

Expect `{"completed":{}}`. The [helper guide](computer/README.md) covers native checks and the separate host SDK test. The [receiving task](docs/tasks/computer-extraction.md) tracks platform qualification and the remaining steps before users can install a signed helper.

[Build Windows UIA and macOS AX candidates](computer/README.md#windows-and-macos-candidates) for no-device checks and local host integration under [Talos #1492](https://github.com/wjhuang88/talos/issues/1492). [#10](https://github.com/wjhuang88/talos-plugins/issues/10) tracks the remaining device checks.

### Package the simulated Computer helper

Run this Linux x86_64 musl example from the repository root with Rust 1.99.0. Use only your own local build. Check for `{"completed":{}}` before packaging.

```sh
target=x86_64-unknown-linux-musl
rustup target add "$target"
cargo build --manifest-path computer/Cargo.toml --locked --release --no-default-features --target "$target"
helper="computer/target/$target/release/talos-computer-helper"
"$helper" < computer/v1/request.json
cargo run --locked -p talos-plugin-package -- computer-fixture "$target" "$helper" fixture.tbnd
talos-plugin-testkit inspect-native --target "$target" fixture.tbnd
```

The last step needs a separately verified Kit supporting [native inspection](https://github.com/wjhuang88/talos/blob/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/docs/decisions/136-native-tbnd-inspection.md). Use the [Linux Kit record](.github/testkit-release.json) only on Linux x86_64. Check the corresponding release record for other targets. Expect `static-only publisher=unverified talos-computer-fixture`. Packaging copies bytes into a new file. It cannot establish their origin, architecture or behavior. Check the [five target names and CI procedure](computer/README.md#package-the-fixture) before comparing a download. Never run a helper from the archive.

[Record local replies](computer/README.md#record-computer-replies) to compare a stale target with a lost or late reply using a separately verified protocol candidate.

### Sign the five test packages together

Use the [five separate runner records and unsigned packages](computer/README.md#sign-a-test-repository) from one successful Computer workflow attempt. From a private directory in a clean checkout at the tested commit with locked dependencies cached, run

```sh
cargo run --offline --locked -p talos-plugin-package -- sign-computer-fixtures \
  "$source_sha" "$run_id" "$attempt" fixture-record.txt fixture-inputs signed
```

The command checks the original bytes and makes a synthetic 0.1.1 for each 0.1.0. The new `signed` directory contains four public metadata files and ten hash-prefixed targets. Save the printed root SHA-256 separately. Each test root expires after seven days. If a check fails or a root expires, recheck the inputs and start in a fresh directory. Never run the downloaded helpers. Use Talos for verification and inactive installation.

### Check inactive installation on a matching runner

Use Python 3.14 and a [pinned Talos preview download](.github/computer-hosts.json). Each [Computer workflow](.github/workflows/computer.yml) checks the same signed test repository with the matching released CLI on Linux musl x86_64 and arm64, Windows x86_64 and both Mac architectures.

For a local replay, use the producer revision, run number and attempt that supplied the five records above. Copy the root digest from the signing log. For example, on Linux x86_64 with the musl download, run these commands from the checkout root.

```bash
export SOURCE="$source_sha" GITHUB_RUN_ID="$run_id" GITHUB_RUN_ATTEMPT="$attempt"
export ROOT_PIN="$signing_root_sha256"
target=x86_64-unknown-linux-musl
export BUILD_RECORD="$(awk -v t="$target" '$4 == t' fixture-record.txt)"
python3 -B scripts/check_computer_host.py "$target" signed --archive-dir "$talos_downloads"
```

Set `talos_downloads` to the directory containing the original CLI archive. Omit `--archive-dir` to fetch it from GitHub Releases with curl. The script checks the archive and executable digests, then uses a temporary profile to test rejection of a wrong root and a modified file, inactive installation of 0.1.0, upgrade to 0.1.1 and rollback to 0.1.0. Compare the three printed package digests with the signing log. The check never launches a helper. See [the receiving owner](docs/tasks/computer-extraction.md#check-the-published-hosts) for the real device requirements.

## Try a minimal language Bundle

Copy [examples/plain-text](examples/plain-text) to an empty directory. With the verified standalone Test Kit on PATH, run these commands from the copied directory.

```sh
talos-plugin-testkit validate .
talos-plugin-testkit verify .
```

The schema 1 manifest binds the digest of the WebAssembly text file. This ABI 2 example reserves a small input region and returns the JSON string `"PlainText"` for the probe. Both commands print the bundle name, version and digest on success. After editing the guest, refresh the manifest digest with `sha256sum provider.wat` or `shasum -a 256 provider.wat`. The Rust and Python guests below demonstrate actual syntax analysis.

## Package your own language

Build the tool once with the pinned Rust toolchain using `cargo build --locked -p talos-plugin-package`. Use the resulting `target/debug/talos-plugin-package` executable in your own directory. The [plain-text walkthrough](examples/plain-text/README.md) builds an example from source and checks it outside this checkout.

```sh
talos-plugin-package author-archive example-solo example 1.0.0 \
  provider.wasm LICENSE NOTICES example-solo-1.0.0.tbnd
talos-plugin-testkit verify example-solo-1.0.0.tbnd
```

Provide your Bundle ID, canonical language, version, binary module, license, notices and a **new** output path, in that order. Use a directory you control and keep inputs stable. The packager preserves the two attribution files byte for byte. It prints the length and SHA-256 after writing and syncing the file. Discard any incomplete output after an error. Use a fresh path to retry.

- Use 1 to 64 lowercase ASCII letters, digits, underscores or hyphens for each ID. Start with a letter or digit. Avoid Windows device names. The Bundle IDs `com0`, `lpt0`, `talos-language-rust`, `talos-language-python` and `talos-languages` are reserved by this tool. Use `rust` or `python` in place of `rs` or `py`. A new language such as `example` is allowed.
- Use three decimal version fields, each from 0 to 4294967295, with no leading zeroes. Use regular nonempty files. The module must be ABI 2 binary WASM up to 16 MiB. License and notices may each use up to 64 MiB. The final portable TBND must fit in 128 MiB.
- This file is **unsigned**. The packager does not execute the guest. Run a separately verified Kit with TBND support before signing and test real language behavior independently. The Kit checks the guest contract. It grants no publisher trust or installation permission.

Follow the [offline signing guide](docs/author-signing.md) to generate exact role bodies with `author-request`, collect detached Ed25519 signatures outside the packager and verify the complete repository with `author-export`. Keep `state.json` private and deliver the initial root fingerprint to operators independently. The official `sign-candidate` command uses disposable keys for the two project languages. See the [offline results with the published Kit and CLI](docs/tasks/independent-authors.md#published-kit-acceptance-on-2026-12-18) for tested versions, digests and recovery checks.

## Build the language guests

Use the pinned Rust toolchain, a WASM-capable clang and llvm-ar, and Python 3.14 with `compression.zstd`. On macOS, install Homebrew LLVM and select its tools for the WASM target as in [macOS CI](docs/language-ci.md#macos-producer). Leave the native Rust build on its default compiler.

```sh
llvm=$(brew --prefix llvm)
export CC_wasm32_unknown_unknown="$llvm/bin/clang"
export AR_wasm32_unknown_unknown="$llvm/bin/llvm-ar"
"$CC_wasm32_unknown_unknown" --print-targets | grep wasm32
```

On Linux or macOS, run the following commands at the repository root.

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --all -- --check
cargo test --locked -p talos-language-guest --features rust
cargo test --locked -p talos-language-guest --features python
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets -- -D warnings
scripts/build-language-guests.sh target/bundles
python3 scripts/test_language_archive.py target/bundles
```

Run the two guest tests separately. Cargo enables both grammars in a workspace test. Each individual run checks [language requests](languages/guest/tests/requests.rs) with just the requested grammar. The archive checks also verify that each WASM dependency tree selects its own grammar and excludes the other.

The workspace tests also call the [Rust](languages/rust/src/lib.rs) and [Python](languages/python/src/lib.rs) highlighters passed to the WASM exports. To check one callback with its own grammar, run `cargo test --locked -p talos-language-rust` or `cargo test --locked -p talos-language-python`. Each must identify the complete function name after a comment. These tests run natively. Use the [Test Kit](#check-the-packaged-language-guests) for the packaged ABI probe and Talos for real WASM highlighting and symbol requests.

Choose a fresh output directory. The script remaps the Cargo home to `cargo` in WASM builds. Run the archive checks in the same environment before sharing either package. The packager and archive checks reject an embedded path to that local Cargo registry. Different toolchains, flags and native tools can still change the bytes. Use the digest of the actual file.

For custom flags use an array in `[build] rustflags`, `CARGO_BUILD_RUSTFLAGS`, `CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS`, `RUSTFLAGS` or `CARGO_ENCODED_RUSTFLAGS`. Cargo cannot merge a string setting with the remapping array. Target flags in a config file can override the mapping. On a merge error or a local registry path error, move those options to the corresponding environment variable for the build and retry in a new output directory. Preserve all intended flags when using a global override.

Use the files from one build together. Each package contains one portable WASM guest, the [license](LICENSE) and [third-party notices](THIRD-PARTY-NOTICES.txt). Keep the two schema 1 directories for development. Set the package versions independently in [Rust](languages/rust/BUNDLE_VERSION) and [Python](languages/python/BUNDLE_VERSION). The packager and shared guest library keep their own Cargo versions.

| Language | Bundle and component ID | Portable file in `target/bundles` |
|---|---|---|
| Rust | `talos-language-rust` | `talos-language-rust-0.3.2-portable.tbnd` |
| Python | `talos-language-python` | `talos-language-python-0.3.2-portable.tbnd` |

Use the same [TBND v1 file](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md) on every compatible host. Native executables need a separate file per qualified target. The first 16 bytes contain the magic `TBND` and three little-endian 32-bit integers for the envelope version, manifest length and compressed length. The UTF-8 TOML manifest uses schema 3. One Zstandard frame contains the three entries in ASCII path order. Only the packager links the Rust level 9 compressor. A regular WASM input may contain up to 16 MiB. Rebuild old ZIP candidates from source.

The independent decoder checks each entry and digest against the development files. The regression suite also checks deterministic reproduction, rejection cases and the locked dependency inventory for notices. Review applicable license texts whenever dependencies change. To reproduce just the Rust file from existing inputs, run

```sh
cargo run --locked -p talos-plugin-package -- archive rust \
  target/bundles/rust/provider.wasm target/rust-copy.tbnd
python3 scripts/check_language_set.py target/bundles --language rust --archive target/rust-copy.tbnd
```

The printed SHA-256 identifies a local candidate. See the [source transfer record](docs/tasks/language-extraction.md) for host checks and the separate publisher backlog.

## Build and check one language

Use the toolchain above and a new output directory. Set `language` to `rust` or `python`. The build writes one development directory and one portable file. The decoder compares the file with the guest, license and notices.

```sh
language=rust
out="target/only-$language"
scripts/build-language-guests.sh "$out" --language "$language"
python3 scripts/check_language_set.py "$out" --language "$language"
```

To check the guest with a [pinned Test Kit](#check-the-packaged-language-guests), add the same selection at the end of the command. For a disposable signing rehearsal, create a private parent and pass it before `--language`. Stop on any failure. Use the actual Cargo output path if you changed `CARGO_TARGET_DIR`.

```sh
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" "$out" --language "$language"
signed="target/test-$language"
mkdir -m 700 "$signed"
cargo run --locked -p talos-plugin-package -- sign-candidate "$language" \
  "$out" target/wasm32-unknown-unknown/release "$signed/talos-language-$language"
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" \
  "$out" "$signed" --language "$language"
```

The selected checks need no files from the other language's build. They also work in a directory containing both packages. To check both together, omit `--language` and use the full build above. The archive regression suite and CI upload inventory require both. Follow the [signed test procedure](docs/language-ci.md#signed-test-repository) for host verification. The test keys establish no production trust.

## Check the packaged language guests

For the stage 1 development workflow, put the standalone `talos-plugin-testkit` executable on your PATH. The [Talos Test Kit implementation](https://github.com/wjhuang88/talos/pull/1282) provides the source and locked build instructions. Run these commands from the plugin repository after building the bundles above.

```sh
for language in rust python; do
  talos-plugin-testkit validate "target/bundles/$language" || exit 1
  talos-plugin-testkit verify "target/bundles/$language" || exit 1
done
```

Keep each unpacked directory stable while checking it. The first command checks the manifest and provider digest. The second runs a bounded language probe through the Talos WASM runtime. Each command exits nonzero on failure. Record the executable revision and the reported artifact digests in the receiving task when collecting conformance evidence.

Use a Test Kit whose [qualification record](docs/language-ci.md#published-kit-record) specifies `bundle_schemas` as `{"directory": 1, "tbnd": 1, "manifest": 3, "native_manifest": 4}`. The two language packages still use manifest schema 3. The native field describes a separate offline check in the same Kit.

```sh
talos-plugin-testkit validate target/bundles/talos-language-rust-0.3.2-portable.tbnd
talos-plugin-testkit verify target/bundles/talos-language-rust-0.3.2-portable.tbnd
talos-plugin-testkit verify target/bundles/talos-language-python-0.3.2-portable.tbnd
```

To check a downloaded executable against a version and SHA-256 obtained from a trusted release, use the following Bash command on Linux or macOS. The script checks a private copy of the executable before running it, then verifies the example, both unpacked bundles and each portable TBND file. Choose the executable and matching JSON for your platform from [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2).

Keep the inputs unchanged during verification. The script compares each successful `verify` report with the checked producer inputs. Expect one line per directory with the ID, version and provider SHA-256. For each TBND file, the first line covers its ID, version and complete file SHA-256. The second covers the component ID, language, ABI and provider SHA-256. A missing, extra or mismatched line stops the check, including for signed originals and upgrades.

The wrapper allows 30 seconds per Kit invocation, including the version check. It stops at the first unexpected byte or timeout and terminates the current Kit process if it is still running. A timeout identifies the affected input or `--version`. Keep the same verified executable and inputs when investigating a failure.

```sh
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" target/bundles
```

To qualify a published Test Kit in GitHub Actions, run **Language bundles** manually on the plugin revision under review. Enter the Talos release version without the leading `v` and the trusted SHA-256 of the Linux x86_64 musl executable. Before execution, the workflow checks the [binary and its JSON record](docs/language-ci.md#published-kit-record) and requires the recorded source commit to match the annotated Talos release tag. It verifies the development inputs and all four TBND files in the two signed repositories before upload. Compare the summary with the reviewed release record. For repeated checks, review the exact Linux JSON file and commit it as [.github/testkit-release.json](.github/testkit-release.json). Full Linux builds then verify the pinned release before upload. The current pin selects the Linux x86_64 musl Kit from `v0.12.0-preview.2`. [Pinning instructions](docs/language-ci.md#published-kit-record) cover upgrades and failures.

## Generate a signed test repository

After the language build and checks above, choose a new output path under a private local directory. Use the normal development profile for the packager.

```sh
mkdir -m 700 target/signed
for language in rust python; do
  cargo run --locked -p talos-plugin-package -- sign-candidate "$language" \
    target/bundles target/wasm32-unknown-unknown/release "target/signed/talos-language-$language" || exit 1
done
python3 scripts/check_language_set.py target/bundles --signed target/signed
```

Each invocation checks the development module against its exact Cargo build, reconstructs the corresponding TBND and compares all bytes before signing. A single invocation needs only its own language inputs. Use the actual build directory if you set `CARGO_TARGET_DIR`. Each test repository has its own four disposable keys, one initial root and two eligible files. The current rehearsal uses 0.3.2 and synthetic 0.3.3. Keep these test repositories separate from the [two-version preview procedure](docs/tasks/github-releases.md#two-version-language-previews). The target names in each test repository are `<sha256>.talos-language-<language>-<version>-portable.tbnd`. Never reuse a destination, a previous combined root or another language's approval.

To include both original files and both synthetic upgrades in the Kit check, pass the parent of the two signed repositories as the fifth argument. The four-argument form checks development inputs only.

```sh
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" target/bundles target/signed
```

The Kit checks the TBND contents and the guest contract. Follow the [CI handoff](docs/language-ci.md#signed-test-repository) to check one download. The independent decoder checks inventory and payloads. The signer verifies each signature before export. Use Talos to authenticate downloaded metadata against a separately recorded root. Keep the private test store isolated. Keys are discarded and signatures expire in seven days. No release or official trust is established.

## Renew an offline language repository

Use [the trial plan check](docs/releases/README.md#compare-the-public-signing-plans) to compare Rust and Python before signing. `release-check-plans` rejects shared public keys and reports when each language needs renewal. The two signing workflows remain independent.

For the Rust and Python release rehearsal, use [the release signing procedure](docs/releases/README.md#prepare-a-renewable-language-candidate). `release-request` prepares each role body. `release-export` verifies the external signatures and preserves the history needed for renewal, rotation and withdrawal. The independent author commands continue to reserve these two IDs. Keep the original root fingerprint and publisher state digest outside the public directory.

Use [`release-stage` and `release-restore`](docs/releases/README.md#stage-and-restore-renewable-assets) for renewable GitHub assets. Stage one language, retain its inventory digest independently and restore from the flat files before Kit and host verification. The commands work offline with the Rust packager. Only files inside `assets/` belong in a draft.

Release operators first [verify the repository protections](docs/releases/README.md#verify-repository-protections) with `python3 -B scripts/check_release_protection.py`. The command only reads GitHub settings. Release approval and the signed inputs require separate review.

Release operators can [transfer one approved snapshot](docs/releases/README.md#transfer-one-signed-language-snapshot) to an existing empty GitHub draft and check the downloaded files. The script records each upload and sends the signed timestamp last. Use the read-only modes to check a completed draft and the immutable public release separately.

Release operators can [review a completed draft](docs/releases/README.md#review-one-prepared-draft) against its downloaded files and main build. The [manual job](.github/workflows/publish-language.yml) publishes only an approved developer preview from protected main. It requires the maintainer and a separate environment review. CI exercises the job with a simulated service. [Preview keys](docs/decisions/019-developer-preview.md) stay with the developer. Use a separate Talos store and independently verify the initial root.

Use [`release-check-download`](docs/releases/README.md#check-a-downloaded-github-snapshot) to compare one downloaded snapshot with a reviewed tag, source commit, release ID, initial root and inventory. Capture the draft and public evidence separately. Restore the files for the Kit and Talos after each check.

## Rehearse GitHub Release assets

After generating both test repositories, create one build record and choose a new directory per tag. For the current 0.3.2 inputs, 0.3.3 is a synthetic upgrade. Run this in a private checkout with no concurrent writers.

```sh
python3 -B scripts/record_language_files.py
python3 -B scripts/stage_github_release.py rust target/language-files.txt target \
  target/bundle-talos-language-rust-v0.3.3
python3 -B scripts/stage_github_release.py python target/language-files.txt target \
  target/bundle-talos-language-python-v0.3.3
```

Each directory contains four metadata files and two hash-prefixed TBND files. [Check one directory with the Kit](docs/language-ci.md#check-one-download-with-the-standalone-kit) using `--github-assets` and the matching build record. These are disposable rehearsal assets. Never publish them. The command works offline, creates no Git tag and uses no release credentials. Python 3.14 is a build requirement only. See [how to verify a round trip](docs/language-ci.md#offline-release-rehearsal) and the [publication requirements](docs/releases/README.md).
