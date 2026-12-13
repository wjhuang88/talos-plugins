#!/usr/bin/env bash
set -euo pipefail

output=${1:?usage: scripts/build-language-guests.sh OUTPUT_DIRECTORY}
target_dir=${CARGO_TARGET_DIR:-target}
cargo_home=${CARGO_HOME:-"$HOME/.cargo"}
[[ "$cargo_home" == /* ]] || cargo_home="$PWD/$cargo_home"

# Give Cargo the lowest-priority extra flags so it still merges [build] settings.
# Global overrides are exclusive. Match Cargo's space splitting (no globbing).
build_guest() (
  local remap="--remap-path-prefix=${cargo_home%/}=cargo"
  local args=(build --locked --release --target wasm32-unknown-unknown -p "talos-language-$1")
  if [[ ${CARGO_ENCODED_RUSTFLAGS+x} || ${RUSTFLAGS+x} ]]; then
    if [[ ! ${CARGO_ENCODED_RUSTFLAGS+x} ]]; then
      set -f
      local IFS=' '
      local flags=( $RUSTFLAGS )
      IFS=$'\x1f'
      CARGO_ENCODED_RUSTFLAGS="${flags[*]-}"
    fi
    export CARGO_ENCODED_RUSTFLAGS="${CARGO_ENCODED_RUSTFLAGS:+$CARGO_ENCODED_RUSTFLAGS$'\x1f'}$remap"
  else
    remap=${remap//\\/\\\\}
    remap=${remap//\"/\\\"}
    local key=build.rustflags
    if [[ -n ${CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS:-} ]]; then
      key=target.wasm32-unknown-unknown.rustflags
    fi
    args+=(--config "$key=[\"$remap\"]")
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
