#!/usr/bin/env bash
# In a fresh non-root container with private procfs, /tmp and /run.
set -euo pipefail
test "$0" = /fixture/container.sh && test -x /actions-app && test -x /helper || exit 1
test "$(id -u)" = 65534
test ! -e /run/dbus
umask 077
test $# = 1 && [[ $1 == x11 || $1 == wayland || $1 == buttons || $1 == refusal ]] || exit 2
dpkg-query -W libgtk-4-1 at-spi2-core xvfb sway
sha256sum /helper /actions-app
if [[ $1 == buttons ]]; then sha256sum /guard /reads; fi
mkdir -m700 /tmp/home /tmp/runtime
mkdir -m1777 /tmp/.X11-unix
screen=1024x768x24
if [[ $1 == buttons ]]; then screen=1280x1024x24; fi
Xvfb :37 -screen 0 "$screen" -nolisten tcp >/tmp/xvfb.log 2>&1 &
if [[ $1 == buttons ]]; then export FIXTURE_SERVER=$!; fi
for _ in {1..100}; do
    test -S /tmp/.X11-unix/X37 && break
    sleep 0.05
done
test -S /tmp/.X11-unix/X37
exec dbus-run-session -- bash -euc '
if [[ $1 == buttons ]]; then
    exec python3 -Bu /fixture/buttons.py
elif [[ $1 == wayland || $1 == refusal ]]; then
    # Keep focus on newly mapped children regardless of pointer location.
    printf "xwayland disable\ndefault_border none\nfocus_follows_mouse no\nmouse_warping none\n" > /tmp/sway.conf
    WLR_BACKENDS=x11 WLR_RENDERER=pixman sway -c /tmp/sway.conf >/tmp/sway.log 2>&1 &
    compositor=$!
    for _ in {1..200}; do
        test -S /tmp/runtime/wayland-1 && break
        sleep 0.05
    done
    test -S /tmp/runtime/wayland-1
    export GDK_BACKEND=wayland WAYLAND_DISPLAY=wayland-1
    unset DISPLAY
    if [[ $1 == refusal ]]; then
        export XDG_SESSION_TYPE=wayland
        /registry --isolated-registry "$compositor"
        exec python3 -Bu /fixture/wayland.py sway "$compositor"
    fi
fi
exec python3 -Bu /fixture/driver.py
' sh "$1"
