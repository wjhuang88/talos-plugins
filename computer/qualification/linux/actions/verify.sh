#!/usr/bin/env bash
# Launch only a local build from the clean checkout. No inherited desktop,
# home, login manager, input devices, network or accessibility bus.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../../../.."
test -z "$(git status --porcelain)"
case "$1" in
    x11|wayland) ;;
    *) exit 2 ;;
esac
case "$(uname -m)" in
    x86_64|aarch64) target="$(uname -m)-unknown-linux-musl" ;;
    *) exit 2 ;;
esac
xvfb=$(command -v Xvfb)
test -x "$xvfb"
helper=$(python3 -B - "$target" <<'PY'
from pathlib import Path
import sys

sys.path.insert(0, "scripts")
from test_computer_fixture import build
helper, digest = build(sys.argv[1], session=True, actions=True)
print("Local helper SHA-256", digest, file=sys.stderr)
print(helper)
PY
)
git rev-parse HEAD
exec timeout -k 5 210 bwrap --unshare-all --die-with-parent --new-session --clearenv \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 \
    --ro-bind /etc/fonts /etc/fonts --ro-bind /etc/passwd /etc/passwd --ro-bind /etc/group /etc/group \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache --ro-bind /etc/machine-id /etc/machine-id \
    --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --dir /var --symlink /run /var/run \
    --setenv HOME /tmp/home --setenv XDG_RUNTIME_DIR /tmp/runtime --setenv PATH /usr/bin \
    --setenv LANG C.UTF-8 --setenv GSK_RENDERER cairo --setenv GTK_A11Y atspi \
    --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv PYTHONPATH /scripts \
    --ro-bind "$xvfb" /xvfb --ro-bind "$helper" /helper --ro-bind "$PWD/scripts" /scripts \
    --ro-bind "$PWD/computer/qualification/linux/actions" /fixture --chdir /tmp \
    /usr/bin/bash /fixture/start.sh "$1"
