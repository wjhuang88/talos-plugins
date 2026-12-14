#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "usage: verify-language-bundles.sh EXECUTABLE VERSION SHA256 BUNDLE_ROOT [SIGNED_ROOT] [--language rust|python]" >&2
  exit 1
}
[[ $# -ge 4 && -n $4 && $4 != --* ]] || usage
kit=${1:?missing Test Kit executable}
version=${2:?missing expected version}
digest=${3:?missing expected SHA-256}
bundles=$4
shift 4
languages=(rust python)
check_args=("$bundles")
signed=
if (( $# )) && [[ $1 != --* ]]; then
  signed=${1:?missing signed repository root}
  check_args+=(--signed "$signed")
  shift
fi
if (( $# )); then
  [[ $# == 2 && $1 == --language && ( $2 == rust || $2 == python ) ]] || usage
  languages=("$2")
  check_args+=(--language "$2")
fi
[[ "$digest" =~ ^[0-9a-f]{64}$ ]] || { echo "invalid Test Kit SHA-256" >&2; exit 1; }

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -- "$kit" "$work/kit"
if command -v sha256sum >/dev/null; then
  actual=$(sha256sum < "$work/kit")
else
  actual=$(shasum -a 256 < "$work/kit")
fi
[[ "${actual%% *}" == "$digest" ]] || { echo "Test Kit SHA-256 mismatch" >&2; exit 1; }
chmod 700 "$work/kit"
reported=$("$work/kit" --version)
[[ "$reported" == "talos-plugin-testkit $version" ]] || { echo "Test Kit version mismatch" >&2; exit 1; }

script_dir=$(cd "$(dirname "$0")" && pwd)
python3 "$script_dir/check_language_set.py" "${check_args[@]}"
"$work/kit" verify "$script_dir/../examples/plain-text"
for language in "${languages[@]}"; do
  "$work/kit" verify "$bundles/$language"
  version=$(<"$script_dir/../languages/$language/BUNDLE_VERSION")
  "$work/kit" verify "$bundles/talos-language-$language-$version-portable.tbnd"
done
if [[ -n $signed ]]; then
  for language in "${languages[@]}"; do
    targets=("$signed/talos-language-$language/targets/"*.tbnd)
    [[ ${#targets[@]} == 2 ]] || { echo "expected two $language test targets" >&2; exit 1; }
    for file in "${targets[@]}"; do
      "$work/kit" verify "$file"
    done
  done
fi
