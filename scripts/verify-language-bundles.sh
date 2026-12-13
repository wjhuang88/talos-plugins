#!/usr/bin/env bash
set -euo pipefail

kit=${1:?usage: verify-language-bundles.sh EXECUTABLE VERSION SHA256 BUNDLE_ROOT}
version=${2:?missing expected version}
digest=${3:?missing expected SHA-256}
bundles=${4:?missing bundle root}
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
python3 "$script_dir/check_language_set.py" "$bundles"
"$work/kit" verify "$script_dir/../examples/plain-text"
for language in rust python; do
  "$work/kit" verify "$bundles/$language"
  version=$(<"$script_dir/../languages/$language/BUNDLE_VERSION")
  "$work/kit" verify "$bundles/talos-language-$language-$version-portable.tbnd"
done
