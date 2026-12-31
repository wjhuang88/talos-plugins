#!/usr/bin/env bash
# Launch only a local build from the clean checkout. No inherited desktop,
# home, login manager, input devices, network or accessibility bus.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../../../.."
status=$(git status --porcelain)
test -z "$status"
mode=${1:-}
if [[ $# == 2 && $mode == x11 && $2 == --approve-local-buttons ]]; then
    mode=buttons
elif [[ $# == 2 && $mode == x11 && $2 == --approve-local-actions ]]; then
    mode=full
    ulimit -c 0
elif [[ $# == 3 && $mode == wayland && $2 == --check-stock-sway && $3 == sway ]]; then
    mode=stock
    ulimit -c 0
elif [[ $# == 3 && $mode == wayland && $2 == --approve-local-actions && $3 == sway ]]; then
    mode=sway
    ulimit -c 0
elif [[ $# == 3 && $mode == wayland && $2 == --approve-local-buttons && $3 == sway ]]; then
    mode=source
    ulimit -c 0
elif [[ $mode == wayland && ( $# == 2 || ( $# == 3 && $3 == sway ) ) && $2 == --check-visual-refusal ]]; then
    mode=refusal
elif [[ $# != 1 || ( $mode != x11 && $mode != wayland ) ]]; then
    exit 2
fi
case "$(uname -m)" in
    x86_64|aarch64) target="$(uname -m)-unknown-linux-musl" ;;
    *) exit 2 ;;
esac
# Build the standalone host target locally. Only mount the executable in
# the private desktop. The helper has no GTK build or runtime dependency.
work=$(mktemp -d)
trap 'rm -f -- "$work/actions-app" "$work/guard" "$work/reads" "$work/registry" "$work/source" "$work/visual-app" "$work/layer" "$work/scene-check" "$work/ext-session-lock."{h,c}; rmdir -- "$work"' EXIT
cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/actions-app.c \
    -o "$work/actions-app" $(pkg-config --cflags --libs gtk4)
env -i "$work/actions-app" --check
sha256sum "$work/actions-app"
extra=()
if [[ $mode == full || $mode == sway ]]; then
    cc -std=c17 -O2 -Wall -Wextra -Werror -I computer/integrations/gtk4 \
        computer/qualification/linux/actions/visual-app.c computer/integrations/gtk4/talos-keys.c \
        -o "$work/visual-app" $(pkg-config --cflags --libs gtk4)
    sha256sum "$work/visual-app"
    extra+=(--ro-bind "$work/visual-app" /visual-app)
fi
if [[ $mode == sway ]]; then
    cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/layer.c \
        -o "$work/layer" $(pkg-config --cflags --libs gtk4-layer-shell-0 gtk4)
    sha256sum "$work/layer"
    xml="$(pkg-config --variable=pkgdatadir wayland-protocols)/staging/ext-session-lock/ext-session-lock-v1.xml"
    wayland-scanner client-header "$xml" "$work/ext-session-lock.h"
    wayland-scanner private-code "$xml" "$work/ext-session-lock.c"
    cc -std=c17 -O2 -Wall -Wextra -Werror -I"$work" computer/qualification/linux/actions/scene-check.c \
        "$work/ext-session-lock.c" -o "$work/scene-check" $(pkg-config --cflags --libs wayland-client)
    sha256sum "$work/scene-check"
    extra+=(--ro-bind "$work/layer" /layer --ro-bind "$work/scene-check" /scene-check)
fi
if [[ $mode == refusal || $mode == source || $mode == sway || $mode == stock ]]; then
    cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/registry.c \
        -o "$work/registry" $(pkg-config --cflags --libs wayland-client)
    env -i "$work/registry" --check
    sha256sum "$work/registry"
    extra+=(--ro-bind "$work/registry" /registry)
    if [[ $# == 3 ]]; then
        sway=$(command -v sway)
        test -x "$sway"
        extra+=(--ro-bind "$sway" /sway)
    fi
elif [[ $mode == buttons ]]; then
    cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/guard.c \
        -o "$work/guard" -lX11
    env -i "$work/guard" --check
    sha256sum "$work/guard"
    cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/reads.c \
        -o "$work/reads" -lXtst -lX11
    env -i "$work/reads" --check
    sha256sum "$work/reads"
    extra+=(--ro-bind "$work/guard" /guard --ro-bind "$work/reads" /reads)
fi
xvfb=$(command -v Xvfb)
test -x "$xvfb"
if [[ $mode == source ]]; then
    bash computer/qualification/linux/actions/source/build.sh "$work/source"
    sha256sum "$work/source"
    extra+=(--ro-bind "$work/source" /source)
else
    helper=$(python3 -B - "$target" "$mode" <<'PY'
import sys

sys.path.insert(0, "scripts")
from test_computer_fixture import build
helper, digest = build(sys.argv[1], session=True, actions=True, visual=sys.argv[2] in ("buttons", "refusal", "sway", "full", "stock"))
print("Local helper SHA-256", digest, file=sys.stderr)
print(helper)
PY
)
    extra+=(--ro-bind "$helper" /helper)
fi
git rev-parse HEAD
timeout -k 5 210 bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 \
    --ro-bind /etc/fonts /etc/fonts \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
    --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --dir /var --symlink /run /var/run \
    --setenv HOME /tmp/home --setenv XDG_RUNTIME_DIR /tmp/runtime --setenv PATH /usr/bin \
    --setenv LANG C.UTF-8 --setenv GSK_RENDERER cairo --setenv GTK_A11Y atspi \
    --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv GIO_USE_VFS local --setenv PYTHONPATH /scripts \
    "${extra[@]}" --ro-bind "$work/actions-app" /actions-app --ro-bind "$PWD/scripts" /scripts \
    --tmpfs /usr/lib/xorg --ro-bind "$xvfb" /usr/lib/xorg/Xvfb --remount-ro /usr/lib/xorg \
    --ro-bind "$PWD/computer/qualification/linux/actions" /fixture --chdir /tmp \
    /usr/bin/bash /fixture/start.sh "$mode"
