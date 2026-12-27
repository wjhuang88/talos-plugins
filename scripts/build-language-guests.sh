#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "usage: scripts/build-language-guests.sh OUTPUT_DIRECTORY [--language CANONICAL_ID]" >&2
  exit 1
}
[[ -n ${1:-} && $1 != --* ]] || usage
output=$1
shift
languages=(rust python)
if (( $# )); then
  [[ $# == 2 && $1 == --language && $2 =~ ^[a-z][a-z-]*$ && -f languages/$2/BUNDLE_VERSION ]] || usage
  languages=("$2")
fi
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
for language in "${languages[@]}"; do
  build_guest "$language"
  cargo run --locked -p talos-plugin-package -- \
    "$language" "$target_dir/wasm32-unknown-unknown/release/talos_language_${language//-/_}.wasm" "$output/$language"
  version=$(<"languages/$language/BUNDLE_VERSION")
  cargo run --locked -p talos-plugin-package -- archive "$language" \
    "$output/$language/provider.wasm" "$output/talos-language-$language-$version-portable.tbnd"
done
