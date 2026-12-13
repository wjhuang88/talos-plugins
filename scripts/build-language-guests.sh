#!/usr/bin/env bash
set -euo pipefail

output=${1:?usage: scripts/build-language-guests.sh OUTPUT_DIRECTORY}
target_dir=${CARGO_TARGET_DIR:-target}
cargo_home=${CARGO_HOME:-"$HOME/.cargo"}
[[ "$cargo_home" == /* ]] || cargo_home="$PWD/$cargo_home"

# Cargo gives global environment flags precedence over target configuration.
# Append one argument without splitting a Cargo home containing spaces.
build_guest() (
  local remap="--remap-path-prefix=${cargo_home%/}=cargo"
  local args=(build --locked --release --target wasm32-unknown-unknown -p "talos-language-$1")
  if [[ ${CARGO_ENCODED_RUSTFLAGS+x} || ${RUSTFLAGS+x} ]]; then
    if [[ ! ${CARGO_ENCODED_RUSTFLAGS+x} ]]; then
      read -r -a flags <<< "$RUSTFLAGS"
      local IFS=$'\x1f'
      CARGO_ENCODED_RUSTFLAGS="${flags[*]-}"
    fi
    export CARGO_ENCODED_RUSTFLAGS="${CARGO_ENCODED_RUSTFLAGS:+$CARGO_ENCODED_RUSTFLAGS$'\x1f'}$remap"
  else
    remap=${remap//\\/\\\\}
    remap=${remap//\"/\\\"}
    args+=(--config "target.wasm32-unknown-unknown.rustflags=[\"$remap\"]")
  fi
  cargo "${args[@]}"
)

mkdir -p -- "$output"
for language in rust python; do
  build_guest "$language"
  cargo run --locked -p talos-plugin-package -- \
    "$language" "$target_dir/wasm32-unknown-unknown/release/talos_language_$language.wasm" "$output/$language"
  version=$(<"languages/$language/BUNDLE_VERSION")
  cargo run --locked -p talos-plugin-package -- archive "$language" \
    "$output/$language/provider.wasm" "$output/talos-language-$language-$version-portable.tbnd"
done
