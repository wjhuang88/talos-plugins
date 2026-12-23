#!/usr/bin/env bash
# Only trusted, locally built candidates. No downloads or user desktop access.
set -euo pipefail
if [ "$#" != 4 ] || [[ ! "$3" =~ ^[a-f0-9]{64}$ ]]; then
    echo "usage: bash verify-session.sh TALOS PACKAGE.tbnd SHA256 QUALIFY_SESSION" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
exec timeout -k 5 150 bwrap --unshare-all --new-session --die-with-parent --clearenv \
  --ro-bind /usr /usr --ro-bind /etc /etc --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib /lib64 \
  --dev /dev --proc /proc --tmpfs /tmp --tmpfs /run --dir /var --symlink /run /var/run \
  --setenv HOME /tmp/home --setenv XDG_RUNTIME_DIR /tmp/runtime --setenv PATH /usr/bin --setenv LANG C.UTF-8 \
  --setenv GSK_RENDERER cairo --setenv DISPLAY :37 --setenv GTK_A11Y atspi --setenv GDK_BACKEND x11 \
  --ro-bind "${XVFB:-/usr/bin/Xvfb}" /xvfb --ro-bind "$here" /fixture \
  --ro-bind "$1" /talos --ro-bind "$2" /local.tbnd --ro-bind "$4" /embedded \
  --setenv COMPUTER_SHA256 "$3" --chdir /tmp /usr/bin/bash -eu -c '
    mkdir -m700 /tmp/home /tmp/runtime
    mkdir -m1777 /tmp/.X11-unix
    /xvfb :37 -screen 0 800x600x24 -nolisten tcp >/tmp/xlog 2>&1 &
    for i in $(seq 1 100); do test -S /tmp/.X11-unix/X37 && break; sleep .05; done
    test -S /tmp/.X11-unix/X37
    exec dbus-run-session -- python3 /fixture/verify-session.py'
