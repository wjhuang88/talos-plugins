# Talos official plugins

This repository receives the official language guests, Browser and Computer executors, their backend tests, packaging and signed Bundle releases. Talos owns the permission boundary, installer, discovery, public contracts and independently released Bundle Test Kit.

This repository builds and tests the Rust and Python development bundles independently. The first planned release supports both languages in one Talos session. See the [migration register](docs/migration.md) for accepted components and pending gates. Contributors start with [AGENTS.md](AGENTS.md).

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

Use the pinned Rust toolchain, install its wasm32-unknown-unknown target, and provide a WASM-capable clang and llvm-ar. On macOS select Homebrew LLVM with CC_wasm32_unknown_unknown and AR_wasm32_unknown_unknown. From the repository root run:

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --all -- --check
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets -- -D warnings
scripts/build-language-guests.sh target/bundles
```

The output directories contain the existing Rust and Python development bundles. The producer builds each grammar separately. CI and the verification script require Python 3.11+ to check both manifests against the workspace version, language and provider bytes, rejecting duplicate guests. See the [source transfer record](docs/tasks/language-extraction.md) for the host version and outstanding official-release acceptance.

## Check the packaged language guests

For the stage 1 development workflow, put the standalone `talos-plugin-testkit` executable on your PATH. The [Talos Test Kit implementation](https://github.com/wjhuang88/talos/pull/1282) provides the source and locked build instructions. Run these commands from the plugin repository after building the bundles above.

```sh
for language in rust python; do
  talos-plugin-testkit validate "target/bundles/$language" || exit 1
  talos-plugin-testkit verify "target/bundles/$language" || exit 1
done
```

Keep each unpacked directory stable while checking it. The first command checks the manifest and provider digest. The second runs a bounded language probe through the Talos WASM runtime. Each command exits nonzero on failure. Record the executable revision and the reported artifact digests in the receiving task when collecting conformance evidence.

To check a downloaded executable against a version and SHA-256 obtained from a trusted release, use the following Bash command on Linux or macOS. The script checks a private copy of the executable before running it, then verifies both unpacked bundles.

```sh
scripts/verify-language-bundles.sh "$KIT_PATH" "$KIT_VERSION" "$KIT_SHA256" target/bundles
```

To qualify a published Test Kit in GitHub Actions, run **Language bundles** manually on the plugin revision under review. Enter the Talos release version without the leading `v` and the trusted SHA-256 of the Linux x86_64 musl executable. The workflow downloads that release asset, checks both packaged guests and records the pin in the run summary before uploading the development bundles. Push and pull-request builds continue to check the producer independently.
