# Package the plain-text guest

Start in a clean plugin checkout with the pinned Rust toolchain and a verified standalone Test Kit on PATH. The Kit needs TBND v1 and manifest schema 3 support. Choose the executable for your platform from [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) and [verify the release record](../../docs/language-ci.md#published-kit-record). The example uses the workspace's locked `wat` development dependency to compile the text module. It needs no Talos source, model configuration, signing keys or running service.

```sh
set -eu
work=$(mktemp -d)
cargo build --locked -p talos-plugin-package
cargo run --locked -p talos-plugin-package --example plain_text_wasm -- "$work/provider.wasm"
cp target/debug/talos-plugin-package LICENSE "$work/"
cd "$work"
printf '%s\n' 'Talos plain-text example. No third-party guest code.' > NOTICES
./talos-plugin-package author-archive example-solo example 1.0.0 \
  provider.wasm LICENSE NOTICES example-solo-1.0.0.tbnd
talos-plugin-testkit validate example-solo-1.0.0.tbnd
talos-plugin-testkit test example-solo-1.0.0.tbnd
talos-plugin-testkit verify example-solo-1.0.0.tbnd
```

Check that each report names `example-solo` at version `1.0.0` and agrees with the printed file digest. The guest returns `PlainText` for the probe. Its source directory is a separate schema 1 example with ID `example-plain-text`.

For your own guest, use your original ABI 2 binary and supply the correct license and third-party notices for that exact build. Keep your output in a directory you control. Verify the [input rules](../../README.md#package-your-own-language). The resulting file contains no publisher signature. To rehearse signing, stay in the temporary working directory and follow the [offline author procedure](../../docs/author-signing.md#prepare-the-inputs). Use your own test public keys and the digest printed above. Verify the initial pin against the exported `repository/metadata/1.root.json`. Retain the entire private export and the independently recorded state digest for the next update.
