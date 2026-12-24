#!/usr/bin/env bash
# Inside verify-session.sh or the isolated qualification container only.
set -eu
test "$HOME" = /tmp/home && test "$DISPLAY" = :37 || exit 2
mkdir -m700 /tmp/home /tmp/runtime
mkdir -m1777 /tmp/.X11-unix
"$1" :37 -screen 0 800x600x24 -nolisten tcp >/tmp/xlog 2>&1 &
for i in $(seq 1 100); do
    test -S /tmp/.X11-unix/X37 && break
    sleep .05
done
test -S /tmp/.X11-unix/X37
exec timeout -k 5 135 dbus-run-session -- python3 /fixture/verify-session.py
