# Dedicated Sway compositor for the full visual fixture

The only supported Wayland capture configuration in this candidate is a
dedicated, trusted Sway with this read-only addition. Never change the
system compositor, connect these tests to an existing session, or send a
configuration command through Sway IPC. The helper and TBND contain no
compositor, patch, shared library, shell or GTK runtime. An operator
qualifies the compositor separately.

## Local source build

Use the [Sway 1.12 source](https://github.com/swaywm/sway/tree/88869399f421d9180dd8b6ed0b5a1f4a3585d252)
and [wlroots 0.20.3](https://gitlab.freedesktop.org/wlroots/wlroots/-/tree/0.20.3).
Install their normal build prerequisites including Meson, Ninja, pkg-config
and system headers. For the isolated test add the [Linux prerequisites](../../qualification/linux/actions/README.md#complete-local-actions),
including `gtk4-layer-shell-0`, `wayland-scanner`, the staging session-lock
protocol, GNU grep and sed. Run as a non-root user with Python 3.14. Use
a fresh scratch directory outside the repository.

```sh
work=$(mktemp -d)
curl -fsSL https://codeload.github.com/swaywm/sway/tar.gz/88869399f421d9180dd8b6ed0b5a1f4a3585d252 -o "$work/sway.tar.gz"
python3 -B computer/integrations/sway/build.py "$work/sway.tar.gz" "$work/private"
PATH="$work/private:$PATH" bash computer/qualification/linux/actions/verify.sh wayland --approve-local-actions sway
```

[build.py](build.py) verifies the archive, MIT license and three input
files before patching a temporary source directory. The local build keeps
Sway's original copyright and license in `private/LICENSE`. It registers
surface and lock listeners in `server.c`, adds a positive integer
`talos_scene_v2` to a proven view in `ipc-json.c` and exposes a
[read-only subscription](talos-event.h) of the same name in
`ipc-server.c`. It preserves the default `unknown` string for the two
newer libinput enums. There is no install
step. Keep the license with this separate test binary. The harness
mounts it read-only at `/sway` in a private namespace. The normal executable
check requires root ownership at `/usr/bin/sway` and no group or other write.
A stock build has no proof and must fail observation. Never qualify
the experimental `talos_scene_v1` build. It lacks lock invalidation.

## Why the compositor participates

Sway's [tree](https://github.com/swaywm/sway/blob/88869399f421d9180dd8b6ed0b5a1f4a3585d252/sway/ipc-json.c#L854-L897)
omits non-focusing shell layers. Its [capture tree](https://github.com/swaywm/sway/blob/88869399f421d9180dd8b6ed0b5a1f4a3585d252/sway/desktop/xdg_shell.c#L81-L124)
can include a popup. As in Cua's [compositor-side popup checks](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/hyprland-plugin/src/ime_popup_guard.cpp),
the compositor can inspect the scene directly. [Our code](talos-view.h)
uses the public wlroots scene graph and surface lifecycle signals. No
hooks or copied Cua implementation. Check the [wlroots crop and destination rules](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/0.20.3/types/scene/surface.c)
and Sway's [empty output tracker](https://github.com/swaywm/sway/blob/88869399f421d9180dd8b6ed0b5a1f4a3585d252/sway/tree/view.c#L89-L105)
before changing either pin.

Require a single tracked mapped surface, one seat, one powered output at
unit scale with no transform, one workspace plus an empty scratchpad,
no lock, a native undecorated focused window entirely inside the output,
and one matching buffer in both the visible and capture trees. Every map
or unmap changes the counter even if the surface disappears before the
next query. [A lock](https://github.com/swaywm/sway/blob/88869399f421d9180dd8b6ed0b5a1f4a3585d252/sway/lock.c#L257-L311)
can hide the target before any lock surface exists. Invalidate on
`new_lock` too. Losing tracking or exhausting the counter disables proof.
Send subscribers only `{}` on these changes. The helper subscribes before
reading the first tree, makes blocking queries before its last asynchronous
login check and rejects any queued event, error or EOF after that check.
The plugin compares that counter along with live peer, process, login,
IPC events, toplevel identifier, output and geometry. The counter is
local evidence from the already trusted compositor. It cannot authenticate
an arbitrary compositor or eliminate the last interval between a check
and dispatch. Decline panels, popups, other mapped clients, fractional
scaling, maximized shells with decorations and XWayland. Never capture an
output to decide whether the window is visible.
