#!/usr/bin/env bash
# Sandbox entry point. Refuse to run as a standalone desktop script.
set -euo pipefail
test "$0" = /fixture/start.sh && test -x /helper && test -x /xvfb || exit 1
dbus-uuidgen > /etc/machine-id
printf 'fixture:x:%s:%s:Fixture:/tmp/home:/bin/false\n' "$(id -u)" "$(id -g)" >/etc/passwd
printf 'fixture:x:%s:\n' "$(id -g)" >/etc/group
mkdir -m700 /tmp/home /tmp/runtime
mkdir -m1777 /tmp/.X11-unix
export DISPLAY=:37 GDK_BACKEND=x11
/xvfb :37 -screen 0 1024x768x24 -nolisten tcp >/tmp/xvfb.log 2>&1 &
for _ in {1..100}; do
    test -S /tmp/.X11-unix/X37 && break
    sleep 0.05
done
test -S /tmp/.X11-unix/X37
exec dbus-run-session -- bash -euc '
if [[ $1 == wayland ]]; then
    niri --config /dev/null >/tmp/niri.log 2>&1 &
    for _ in {1..200}; do
        test -S /tmp/runtime/wayland-1 && break
        sleep 0.05
    done
    test -S /tmp/runtime/wayland-1
    export GDK_BACKEND=wayland WAYLAND_DISPLAY=wayland-1
    unset DISPLAY
fi
exec python3 -Bu /fixture/driver.py
' sh "$1"
