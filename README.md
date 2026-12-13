# Talos official plugins

This repository receives the official language guests, Browser and Computer executors, their backend tests, packaging and signed Bundle releases. Talos owns the permission boundary, installer, discovery, public contracts and independently released Bundle Test Kit.

This repository builds the Rust and Python language guests independently and packages them together in one portable `.tbnd` file. The first planned release supports both languages in one Talos session. See the [migration register](docs/migration.md) for accepted components and pending gates. Contributors start with [AGENTS.md](AGENTS.md).

[Project documentation](docs/README.md) lists the accountable maintainer and the entry point for each record.

Original project work is licensed under [Apache-2.0](LICENSE). Imported components retain their applicable licenses and notices.

## Try a minimal language Bundle

Copy [examples/plain-text](examples/plain-text) to an empty directory. With the verified standalone Test Kit on PATH, run these commands from the copied directory.

```sh
talos-plugin-testkit validate .
talos-plugin-testkit verify .
```

The schema 1 manifest binds the digest of the WebAssembly text file. This ABI 2 example reserves a small input region and returns the JSON string `"PlainText"` for the probe. Both commands print the bundle name, version and digest on success. After editing the guest, refresh the manifest digest with `sha256sum provider.wat` or `shasum -a 256 provider.wat`. The Rust and Python guests below demonstrate actual syntax analysis.

## Build the language guests

Use the pinned Rust toolchain, install its wasm32-unknown-unknown target, and provide a WASM-capable clang and llvm-ar. On macOS select Homebrew LLVM with CC_wasm32_unknown_unknown and AR_wasm32_unknown_unknown. The independent checks use Python 3.14 with `compression.zstd`. Run the following commands at the repository root.

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --all -- --check
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets -- -D warnings
scripts/build-language-guests.sh target/bundles
python3 scripts/test_language_archive.py target/bundles
```

Choose a fresh output directory for each build. The producer builds each grammar separately and retains the two schema 1 directories for development. The same WASM bytes, [license](LICENSE) and [third-party notices](THIRD-PARTY-NOTICES.txt) go into `target/bundles/talos-languages-portable.tbnd`. This is a [TBND v1 file](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md). Use the same file on every compatible platform. A future bundle with native executables needs a separate file per qualified target.

The first 16 bytes contain the magic `TBND` and three little-endian 32-bit integers for envelope version 1, manifest length and compressed length. A UTF-8 TOML schema 3 manifest records each entry's path, uncompressed size and SHA-256. One Zstandard frame contains the four original files in ascending ASCII path order. The packager uses a Rust level 9 encoder and accepts regular WASM inputs up to 16 MiB each. Only the packager links the compressor. The previous ZIP format has been retired. Rebuild from source in a new directory.

The Python check decodes the frame independently and compares each entry with its input, reproduces the archive from the same inputs, exercises rejection cases and checks the guest dependency inventory. Review the full applicable license texts whenever dependencies or grammars change. To package existing outputs, pass Rust first and Python second. Use the producer checks to confirm their identities.

```sh
cargo run --locked -p talos-plugin-package -- archive \
  target/bundles/rust/provider.wasm target/bundles/python/provider.wasm \
  target/languages-copy.tbnd
python3 scripts/check_language_set.py target/bundles --archive target/languages-copy.tbnd
```

The printed SHA-256 identifies a local candidate. See the [source transfer record](docs/tasks/language-extraction.md) for outstanding publisher and installed-host checks.

## Check the packaged language guests

For the stage 1 development workflow, put the standalone `talos-plugin-testkit` executable on your PATH. The [Talos Test Kit implementation](https://github.com/wjhuang88/talos/pull/1282) provides the source and locked build instructions. Run these commands from the plugin repository after building the bundles above.

```sh
for language in rust python; do
  talos-plugin-testkit validate "target/bundles/$language" || exit 1
  talos-plugin-testkit verify "target/bundles/$language" || exit 1
done
```

Keep each unpacked directory stable while checking it. The first command checks the manifest and provider digest. The second runs a bounded language probe through the Talos WASM runtime. Each command exits nonzero on failure. Record the executable revision and the reported artifact digests in the receiving task when collecting conformance evidence.

Use a Test Kit whose qualification record specifies `bundle_schemas` as `{"directory": 1, "tbnd": 1, "manifest": 3}`. Earlier candidates cannot check the file.

```sh
talos-plugin-testkit validate target/bundles/talos-languages-portable.tbnd
talos-plugin-testkit verify target/bundles/talos-languages-portable.tbnd
```

To check a downloaded executable against a version and SHA-256 obtained from a trusted release, use the following Bash command on Linux or macOS. The script checks a private copy of the executable before running it, then verifies the example, both unpacked bundles and the portable TBND file. A published Kit with TBND support is still pending.

```sh
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" target/bundles
```

To qualify a published Test Kit in GitHub Actions, run **Language bundles** manually on the plugin revision under review. Enter the Talos release version without the leading `v` and the trusted SHA-256 of the Linux x86_64 musl executable. The workflow downloads that release asset, verifies all packaged inputs and records the pin in the run summary before uploading the directories and TBND file. Push and pull-request builds continue to check the producer independently.

## Generate a signed test repository

After the language build and checks above, choose a new output path under a private local directory. Use the normal development profile for the packager.

```sh
cargo run --locked -p talos-plugin-package -- sign-candidate target/bundles target/signed
python3 scripts/check_language_set.py target/bundles --signed target/signed
```

The command reconstructs the checked TBND file from both providers and the repository license and notices. It requires an exact match. It also builds a second TBND file with the next patch version in the manifest for the upgrade and rollback exercise. This rehearsal signs 0.2.0 and a test-only 0.2.1 under target custom schema 2. Target names are `<sha256>.talos-languages-<version>-portable.tbnd`. The four signing keys are generated in memory and discarded. The command prints the public root fingerprint, expiration and both archive names. It refuses an existing output. Keep the whole directory together.

The [CI handoff](docs/language-ci.md#signed-test-repository) explains how to compare all six files. These signatures expire after seven days. Each new run needs a new isolated host test directory and its own root fingerprint. Treat this output only as an interoperability test. Never use it to bootstrap official trust or publish a release.
