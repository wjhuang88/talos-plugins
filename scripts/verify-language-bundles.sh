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
language=
signed=
if (( $# )) && [[ $1 != --* ]]; then
  signed=${1:?missing signed repository root}
  shift
fi
if (( $# )); then
  [[ $# == 2 && $1 == --language && ( $2 == rust || $2 == python ) ]] || usage
  language=$2
fi

script_dir=$(cd "$(dirname "$0")" && pwd)
exec python3 -B "$script_dir/verify_language_bundles.py" "$kit" "$version" "$digest" "$bundles" "$signed" "$language"
