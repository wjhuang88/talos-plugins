#!/usr/bin/env bash
# Sandbox entry point. Refuse to run as a standalone desktop script.
set -euo pipefail
test "$0" = /fixture/start.sh || exit 1
if [[ ${1:-} == source ]]; then
    test -x /source && test -x /sway && test ! -e /helper || exit 1
else
    test -x /helper || exit 1
fi
if [[ $# == 2 && $1 == --container && ( $2 == full || $2 == sway ) ]]; then
    shift
    test "$(id -u)" = 65534
    test ! -e /run/dbus
    test -s /etc/machine-id
    umask 077
    xvfb=/usr/bin/Xvfb
    dpkg-query -W libgtk-4-1 at-spi2-core xvfb
    pkg-config --modversion wlroots-0.20
    sha256sum /helper /actions-app /visual-app /registry /layer /scene-check /sway
else
    test $# = 1 || exit 2
    xvfb=/usr/lib/xorg/Xvfb
    test -x "$xvfb"
    dbus-uuidgen > /etc/machine-id
    printf 'fixture:x:%s:%s:Fixture:/tmp/home:/bin/false\n' "$(id -u)" "$(id -g)" >/etc/passwd
    printf 'fixture:x:%s:\n' "$(id -g)" >/etc/group
fi
mkdir -m700 /tmp/home /tmp/runtime
mkdir -m1777 /tmp/.X11-unix
export DISPLAY=:37 GDK_BACKEND=x11
screen=1024x768x24
if [[ $1 == buttons || $1 == full ]]; then screen=1280x1024x24; fi
"$xvfb" :37 -screen 0 "$screen" -nolisten tcp >/tmp/xvfb.log 2>&1 &
if [[ $1 == buttons ]]; then export FIXTURE_SERVER=$!; fi
for _ in {1..100}; do
    test -S /tmp/.X11-unix/X37 && break
    sleep 0.05
done
test -S /tmp/.X11-unix/X37
exec dbus-run-session -- bash -euc '
if [[ $1 == full ]]; then
    export XDG_SESSION_TYPE=x11
    exec python3 -Bu /fixture/full.py
elif [[ $1 == buttons ]]; then
    exec python3 -Bu /fixture/buttons.py
elif [[ $1 == wayland || $1 == refusal || $1 == source || $1 == sway || $1 == stock ]]; then
    if [[ -x /sway ]]; then
        printf "xwayland disable\ndefault_border none\nfocus_follows_mouse no\nmouse_warping none\n" > /tmp/sway.conf
        if [[ $1 == source || $1 == sway || $1 == stock ]]; then
            printf "for_window [app_id=\".*\"] floating enable, resize set width 400 px height 224 px, move position center\n" >> /tmp/sway.conf
        fi
        if [[ $1 == sway ]]; then
            # Private compositor only. Keep just capture and trace fence tokens.
            # The helper receives neither this flag nor any diagnostic pipe.
            WAYLAND_DEBUG=server WLR_BACKENDS=x11 WLR_RENDERER=pixman /sway -c /tmp/sway.conf \
              >/dev/null 2> >(LC_ALL=C grep --line-buffered -oE "(ext_image_copy_capture_frame_v1[@#][0-9]+[.]capture|ext_session_lock_manager_v1[@#][0-9]+[.]destroy)[(][)]" \
                            | sed -u "s/.*[.]//" > /tmp/captures) &
        else
            WLR_BACKENDS=x11 WLR_RENDERER=pixman /sway -c /tmp/sway.conf >/tmp/sway.log 2>&1 &
        fi
        kind=sway
    else
        niri --config /dev/null >/tmp/niri.log 2>&1 &
        kind=niri
    fi
    compositor=$!
    if [[ $1 == sway ]]; then export FIXTURE_SERVER=$compositor; fi
    for _ in {1..200}; do
        test -S /tmp/runtime/wayland-1 && break
        sleep 0.05
    done
    test -S /tmp/runtime/wayland-1
    export GDK_BACKEND=wayland WAYLAND_DISPLAY=wayland-1
    unset DISPLAY
    if [[ $1 == refusal || $1 == source || $1 == sway || $1 == stock ]]; then
        export XDG_SESSION_TYPE=wayland
        /registry --isolated-registry "$compositor"
        if [[ $1 == sway || $1 == stock ]]; then
            exec python3 -Bu /fixture/sway.py "$compositor" "$1"
        fi
        if [[ $1 == source ]]; then
            exec python3 -Bu /fixture/source.py "$compositor"
        fi
        exec python3 -Bu /fixture/wayland.py "$kind" "$compositor"
    fi
fi
exec python3 -Bu /fixture/driver.py
' sh "$1"
