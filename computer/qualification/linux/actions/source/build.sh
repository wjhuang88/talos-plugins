#!/usr/bin/env bash
# Generate bindings only in scratch storage. Nothing is linked into the helper.
set -euo pipefail
[[ $# == 1 && $1 == /* && ! -e $1 ]] || exit 2
umask 077
work=$(mktemp -d)
trap 'rm -f -- "$work"/*.h "$work"/*.c; rmdir -- "$work"' EXIT
protocols=$(pkg-config --variable=pkgdatadir wayland-protocols)
sources=()
for name in ext-foreign-toplevel-list ext-image-capture-source ext-image-copy-capture; do
    xml="$protocols/staging/$name/$name-v1.xml"
    test -f "$xml"
    wayland-scanner client-header "$xml" "$work/$name.h"
    wayland-scanner private-code "$xml" "$work/$name.c"
    sources+=("$work/$name.c")
done
cc -std=c17 -O2 -Wall -Wextra -Werror -I"$work" "$(dirname "$0")/capture.c" "${sources[@]}" \
    -o "$1" $(pkg-config --cflags --libs wayland-client)
env -i "$1" --check
