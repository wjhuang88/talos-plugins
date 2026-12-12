# Talos official plugins

This repository receives the official language guests, Browser and Computer executors, their backend tests, packaging and signed Bundle releases. Talos owns the permission boundary, installer, discovery, public contracts and independently released Bundle Test Kit.

The first planned release supports Rust and Python together in one Talos session. The repository is at migration intake. See the [migration register](docs/migration.md) for accepted components and pending gates. Contributors start with [AGENTS.md](AGENTS.md).

[Project documentation](docs/README.md) lists the accountable maintainer and the entry point for each record.

Original project work is licensed under [Apache-2.0](LICENSE). Imported components retain their applicable licenses and notices.

## Build the language guests

Use the pinned Rust toolchain, install its wasm32-unknown-unknown target, and provide a WASM-capable clang and llvm-ar. On macOS select Homebrew LLVM with CC_wasm32_unknown_unknown and AR_wasm32_unknown_unknown. From the repository root run:

```sh
rustup target add wasm32-unknown-unknown
cargo fmt --all -- --check
cargo test --locked --workspace
cargo clippy --locked --workspace --all-targets -- -D warnings
scripts/build-language-guests.sh target/bundles
```

The output directories contain the existing Rust and Python development bundles. The producer builds each grammar separately. See the [source transfer record](docs/tasks/language-extraction.md) for the host version and outstanding official-release acceptance.
