#!/usr/bin/env bash
set -euo pipefail

output=${1:?usage: scripts/build-language-guests.sh OUTPUT_DIRECTORY}
target_dir=${CARGO_TARGET_DIR:-target}
mkdir -p -- "$output"
for language in rust python; do
  cargo build --locked --release --target wasm32-unknown-unknown -p "talos-language-$language"
  cargo run --locked -p talos-plugin-package -- \
    "$language" "$target_dir/wasm32-unknown-unknown/release/talos_language_$language.wasm" "$output/$language"
  version=$(<"languages/$language/BUNDLE_VERSION")
  cargo run --locked -p talos-plugin-package -- archive "$language" \
    "$output/$language/provider.wasm" "$output/talos-language-$language-$version-portable.tbnd"
done
