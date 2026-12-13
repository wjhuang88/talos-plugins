#!/usr/bin/env bash
set -euo pipefail

output=${1:?usage: scripts/build-language-guests.sh OUTPUT_DIRECTORY}
target_dir=${CARGO_TARGET_DIR:-target}
mkdir -p -- "$output"
for language in rust python; do
  cargo build --locked --release --target wasm32-unknown-unknown -p "talos-language-$language"
  cargo run --locked -p talos-plugin-package -- \
    "$language" "$target_dir/wasm32-unknown-unknown/release/talos_language_$language.wasm" "$output/$language"
done
cargo run --locked -p talos-plugin-package -- archive \
  "$output/rust/provider.wasm" "$output/python/provider.wasm" "$output/talos-languages-portable.tbnd"
