#!/usr/bin/env bash
# Compile a fresh local target. The passive argument does not start NSApp.
set -euo pipefail
[[ $# == 1 && $1 == /* && ! -e $1 && ! -L $1 ]] || exit 2
cd "$(dirname "$0")/../.."
/usr/bin/xcrun --sdk macosx clang -mmacosx-version-min=15.0 -fobjc-arc -fblocks \
    -Wall -Wextra -Werror -O2 -I integrations/appkit integrations/appkit/TalosPairButton.m \
    qualification/macos/full-app.m -framework AppKit -framework CoreGraphics -o "$1"
"$1" --check
