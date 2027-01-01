# Linux action qualification

[Plugin #210](https://github.com/wjhuang88/talos-plugins/issues/210) covers
the native implementation. [Talos #1583](https://github.com/wjhuang88/talos/issues/1583)
introduced the action protocol on Windows. The Linux producer uses the
same [semantic exchange](../../../actions/semantic.json) and version.
The [matching visual host](https://github.com/wjhuang88/talos/issues/1650)
selects X11 or Wayland explicitly. Both use one `linux-visual` file per
CPU and the [complete ordered capability set](../../../actions/compatibility.md).
See [complete local actions](#complete-local-actions) for the new tests.
Existing Linux 0.1.0 packages and their session contract stay unchanged.

## Build and inspect the semantic package

Use a fresh checkout, Rust 1.99.0 and Python 3.14. Run at the project
root with a Linux GNU-hosted toolchain on x86_64 or aarch64 targeting
the same CPU with musl. An output directory must be new.

```sh
target="$(uname -m)-unknown-linux-musl"
rustup target add "$target"
cargo test --locked --manifest-path computer/Cargo.toml --target "$target" --features linux-actions --all-targets
python3 -B scripts/test_computer_fixture.py "$target" --actions --output target/linux-actions
path="target/linux-actions/talos-computer-0.2.0-$target.tbnd"
talos bundle inspect-native --target "$target" "$path"
talos-plugin-testkit inspect-native --target "$target" "$path"
```

The native job builds twice, compares the helpers and TBNDs byte for
byte and runs the two passive profiles on the first local build. Use
the [pinned Kit](../../../../.github/testkit-release.json) in CI. Inspect
CI downloads as data only. A marker distinguishes the build profiles
during packaging. The host still needs to verify the expected source,
target, version, entire package digest and component. No device access
is required for setup, capabilities, open, close or stop.

## Semantic host integration

Use private pipes, protocol 1.0, the approved local Unix
`DBUS_SESSION_BUS_ADDRESS` and a live operator-selected PID in canonical
decimal form. No display address, Wayland socket, login override, session
token, clipboard or external commands are needed by the helper.
`--session PID` retains the six legacy capabilities. Only `--actions PID`
offers the seven ordered capabilities in the sample, ending with
`invoke_element`, `set_value` and `close_session`. Even the attachment-aware
interface offers no images or coordinate, text insertion or key input.
The Rust caller must use a dedicated thread outside Tokio. See the
[host responsibilities](../../../../docs/decisions/029-computer-actions.md).

Use only trusted desktop services and a qualified GTK application whose
accessible objects have stable identities. Both processes must have the
same local, active, unlocked graphical logind session and seat on the
system bus. Missing PID membership, a non-graphical session, a lock hint
or an inaccessible service prevents desktop work. A user service running
outside the login scope may be ineligible. Revalidate the application
and authorization independently in the host. Sampling cannot detect
every transition between the last check and the native call. Watch for
signals from the original login1 owner for this session and seat and
for changes of the service owner. Refuse if the final control and frame
comparison takes more than 250 ms after the last lock query.

The first scope is one active GTK frame with one content panel and at
most 32 direct children, including one focused eligible control.
In the tested GTK version, both enabled and disabled buttons omit the
AT-SPI ENABLED flag. Require SENSITIVE, SHOWING and VISIBLE along with
the relevant role and focus checks. Buttons require a bounded name
unique among eligible buttons, one label and one click
action. The single unnamed edit may only be a writable multi-line text
view with visible, editable defaults. A masked single-line GtkEntry can
report the ordinary TEXT role. Reject single-line edits and password
roles. Never request text, editable names or window titles. Changes to
the eligible controls, layout within the frame, focus, application,
session or provider invalidate delivery. Window-relative extents convey
no global placement or occlusion evidence. This profile offers no
pixel targeting. After failure discard the session. After an uncertain
write reconcile the effect independently and never replay it.

## Isolated execution

Run the two checks separately on a disposable Linux user account with
unprivileged Bubblewrap, Xvfb, xdotool, niri, GTK 4, AT-SPI, D-Bus and
Python 3.14 with PyGObject. Building the native test application also
requires a C17 compiler, pkg-config and GTK 4 development headers.
The launcher assumes a merged /usr layout
and these tools under /usr/bin except for Xvfb, resolved from PATH.
It builds from local source. Never substitute an executable from CI.

```sh
bash computer/qualification/linux/actions/verify.sh x11
bash computer/qualification/linux/actions/verify.sh wayland
```

Each run has fresh PID, filesystem, network, D-Bus and display namespaces.
Only the test program uses xdotool to focus its own Xvfb window. Wayland
runs in a private nested niri compositor. No calls go to the everyday
desktop. A test peer under the private /run simulates login1. GTK,
the accessibility registry, D-Bus transport and helper actions are real.
The harness checks effects through a separate application pipe. It covers
a named button, a Unicode replacement, a protected neighbor, duplicate
and changed labels, focus transfer, role mismatch, session withdrawal,
timeout, changes during revalidation and a lost reply. A forced terminal
failure can print a fixed exchange error. Only the final counters and
a zero launcher exit status indicate success. This does not qualify a real
login transition, a physical device, host approvals or public distribution.

The [manual native workflow](../../../../docs/tasks/computer-actions.md#manual-semantic-qualification)
runs the same driver in isolated containers on both CPU families.
It uses Sway for Wayland and keeps the test bus and display private.

## Semantic target for an installed host

Use [actions-app.c](actions-app.c) for a distinct native process identity.
This application is built separately and never packed in the helper.
Build it locally at the pinned plugin revision. These commands run at
the repository root in a fresh, non-root, disposable graphical login.

```sh
work=$(mktemp -d)
cc -std=c17 -O2 -Wall -Wextra -Werror computer/qualification/linux/actions/actions-app.c \
  -o "$work/actions-app" $(pkg-config --cflags --libs gtk4)
env -i "$work/actions-app" --check
sha256sum "$work/actions-app"
```

Keep the following two runs separate. Only the test application uses
display variables. Use the private session's D-Bus and accessibility
services. X11 needs its own `DISPLAY` and any required X authorization.
Wayland needs the private `XDG_RUNTIME_DIR` and `WAYLAND_DISPLAY`.
Do not add any of these display variables to the helper environment.

```sh
GTK_A11Y=atspi GDK_BACKEND=x11 "$work/actions-app" --isolated
```

```sh
GTK_A11Y=atspi GDK_BACKEND=wayland "$work/actions-app" --isolated
```

Let a separate controller keep the application's input and output pipes
open. Wait for `READY PID`, check the child process and digest, then
select only that process. Keep the test window active and its first
button focused throughout the positive case. Never switch focus on
behalf of an action. Confirm each exact operation independently.
Invoke 待办, check `INVOKED 1`, reobserve 已选择, and replace the entire
value of the unnamed edit with `目标✓`. Expect `REPLACED 1`. The line
`status` on the application pipe gives `STATUS 1 1 0 1` for one click,
one change, zero guard events and an active window. Send `finish` after
the helper stops. Require `READBACK 1 1 0` and exit zero. The program
checks the actual value internally. It exits after at most about three
minutes. Never use the counters as a substitute for host approval.

Use a new process for each refusal. Send `duplicate`, `rename`, `disable`
or `focus` on the application pipe after observation. Wait for `CHANGED`
and the command name before trying the old button. For `readonly` test
the old edit. Check that an empty replacement is also refused. Each
case must end with `READBACK 0 0 0` and exit zero. The isolated launchers
above check all seven native cases alongside the PyGObject scenarios.
Private Xvfb has no window manager. Only its test controller uses
xdotool for initial focus of the single visible window of its own child.

## Isolated X11 button images

The separate `linux-visual` build is for local qualification only. Keep the
seven-operation build and the [installed Unix host](../../../../docs/tasks/computer-actions.md#unix-host-candidate-on-2026-12-31)
together. The two packages have the same target, ID and version. Keep
different output directories and verify the whole-package digest. The
visual build requires separate host approval for local images and input.
There is no approval here to disclose an image to a model.

Use the same toolchain and isolation as above. Add the X11 and Xtst
development libraries and a private Xvfb with RECORD, Composite, XRes,
Shape, Render and RandR 1.5. Run from a clean checkout. The last command
permits reads of the new synthetic two-button window and single targeted
button actions in separate disposable sessions.

```sh
target="$(uname -m)-unknown-linux-musl"
cargo test --locked --manifest-path computer/Cargo.toml --target "$target" --features linux-visual --all-targets
python3 -B scripts/test_computer_fixture.py "$target" --visual --output target/linux-visual
path="target/linux-visual/talos-computer-0.2.0-$target.tbnd"
talos bundle inspect-native --target "$target" "$path"
talos-plugin-testkit inspect-native --target "$target" "$path"
bash computer/qualification/linux/actions/verify.sh x11 --approve-local-buttons
```

The launcher compiles [the application](actions-app.c) and runs it with
`--isolated-buttons`. It grants the local helper only the session D-Bus
address, `XDG_SESSION_TYPE=x11` and `DISPLAY=:N` on an isolated server. No X authority file,
inherited home, Wayland socket, input device or network is needed.
Never read or pass Xauthority or other X11 credentials. Do not change
server access controls. Follow the [offline refusal checks](../../../actions/vectors/README.md#x11-refusals)
and [device handoff](../../../../docs/computer-visual-handoff.md#x11-拒绝场景).
Without a canonical local display, with either Wayland variable or `SWAYSOCK`, or
without the explicit X11 session type, the X11 route is unavailable.
Require all twelve operations even in this smaller exercise. A visual
caller must refuse a semantic-only offer. `--session PID` always has six.
The profile alone establishes no window or session eligibility.

The login and display checks require a trusted X11 session. The server
must already accept the local non-root user, match that UID and PID
namespace and have a recognized executable. The harness binds Xvfb
read-only and simulates login1. It tests a single monitor and a single
direct, focused, unobscured GTK 4 window with an opaque ARGB surface.
Neither a client-supplied PID nor a title identifies the window. The
helper reads that drawable, masks everything except eligible button
interiors in memory and binds a pixel to one AT-SPI button. It verifies
the hit before calling that object's action. There is no pointer or
keyboard injection. Do not retain frames or pipe transcripts.

[The counter](reads.c) observes only GetImage requests from new clients
on this private display. It never selects replies, events or image
data. [The guard](guard.c) changes coverage, focus or geometry. The
driver checks reads, returned images, application effects and guard
events separately. A late lock can discard a frame after acquisition.
These checks sample separate services and cannot make them atomic.
After an uncertain write consult the application before recovery.
Never replay the click. See the separate [diskless guest checks](seat.md)
for real logind transitions, i3lock, Swaylock and session termination.
Ordinary X11 window managers, multiple monitors and an installed
image-aware Unix host remain untested.

## Wayland refusal and window identity

Use the same disposable setup, plus Wayland client development headers,
niri 26.04 or Sway 1.12. The second command uses Sway from PATH. Both
build the shared `linux-visual` helper locally and start a fresh Wayland desktop.
Do not run the Python driver separately.

```sh
bash computer/qualification/linux/actions/verify.sh wayland --check-visual-refusal
bash computer/qualification/linux/actions/verify.sh wayland --check-visual-refusal sway
```

The [registry probe](registry.c) checks the compositor socket's PID and
UID before the first registry request. It reports the advertised versions
of the toplevel list, toplevel capture source and image copy interfaces.
Zero means absent. It never binds those interfaces. Source discovery
is separate from [portal and device checks](../portal.md). No interface
or identifier by itself authorizes a frame.

[The driver](wayland.py) checks the compositor peer independently on
each IPC connection. The local niri event stream and Sway GET_TREE
give two window IDs and two PIDs even though title and app ID match.
Sway also reports distinct opaque toplevel identifiers. Check the
surviving identifier after closing its neighbor. The two applications
confirm focus transfer. An earlier button reference must fail without
invoking either target.

Require the seven-action response with only the session bus and with
each of three conflicting environment settings. An image request must
return `unsupported` without an attachment. A private listening socket
must see no connection to the supplied X11 address. Both applications
must finish with `READBACK 0 0 0`. The conflicting settings are negative
tests only. An image-free Wayland host supplies the approved D-Bus address alone.
The helper never needs compositor IPC for semantic actions.

## Private Sway window source

Use Sway 1.12 and wlroots 0.20 on a disposable local x86_64 Linux
account with the [isolation prerequisites](#isolated-execution),
libwayland-client, wayland-scanner and the three staging protocols from
wayland-protocols 1.50. No graphics device is needed. In this test Sway
runs on the private Xvfb display with Pixman. Xwayland is disabled.
The permission below covers exactly the test frames from the new
two-button GTK fixtures. Do not run the individual programs separately.

```sh
bash computer/qualification/linux/actions/verify.sh wayland --approve-local-buttons sway
```

This test does not mount or execute the helper. [The driver](source.py)
checks both private GTK pipes and Sway's read-only tree. The two windows
have the same rectangle, title and application ID. The background guard
has reversed colors. Match two distinct processes and stable Sway IDs
to their `foreign_toplevel_identifier` values. Check identity, focus
and placement again before creating the source, copying and examining
the pixels. Refuse an incorrect peer, duplicate or unknown identity,
an unfocused target, loss of a target, an additional window taking
focus and withdrawal at each decision. In the two-window background
case only the foreground selection passes revalidation. A separate
case adds a third window after source preparation.

[The one-shot client](source/capture.c) verifies the Wayland socket peer
before its first registry request. It binds only the toplevel list,
toplevel image source, image copy and shared memory interfaces.
`bound=0` describes the separate [registry check](registry.c).
A missing window source stops this test. Never select a monitor,
pointer, keyboard, remote desktop or portal as a substitute.

Require one 400 × 224 frame at scale 1 with normal orientation, a
timestamp and one full damage rectangle. Check only the expected blue
and green marker strips in locked anonymous memory. A refusal at
`READ` follows a capture and precedes pixel checks. Only the positive
case inspects both markers. Capture and read counts come from the test
client. Both applications independently report zero effects on exit.
No image is written to a file, printed or sent to a model.

The [build](source/build.sh) generates client bindings only in private
scratch storage. `--check` on that client runs synthetic ID and pixel
controls without a display. No part of this C client enters a TBND.
The visual helper uses its own locked Rust Wayland client. Neither a
compositor ID nor this private sample proves that
an ordinary desktop has no obscuring layer, popup, changed content or
lock. The checks are separate samples. No installed host has granted
this test path.

## Complete local actions

Use one [visual build](#isolated-x11-button-images) per CPU with the
[isolated prerequisites](#isolated-execution) above. For Wayland also
install the [private source prerequisites](#private-sway-window-source),
`gtk4-layer-shell-0` development files, GNU grep and sed. Test **stock**
Sway first. The following driver starts a new compositor on a new Xvfb
and checks that observing a window fails without the compositor proof.

```sh
bash computer/qualification/linux/actions/verify.sh wayland --check-stock-sway sway
```

On approval for local synthetic images and gestures only, run each
command separately. First [build the pinned Sway with its read-only
scene check](../../../integrations/sway/README.md) for the second command.
Keep `work` from those instructions. Do not replace the system compositor.

```sh
bash computer/qualification/linux/actions/verify.sh x11 --approve-local-actions
PATH="$work/private:$PATH" bash computer/qualification/linux/actions/verify.sh wayland --approve-local-actions sway
```

The [launcher](verify.sh) rebuilds locally in the checkout. It enters a
private PID, network and mount namespace with no inherited display,
input devices or login manager. The helper sees the approved session
D-Bus address and only the following display variables.

| Route | Required display environment | Exclude |
| --- | --- | --- |
| X11 | `XDG_SESSION_TYPE=x11`, `DISPLAY=:N` | `XAUTHORITY`, `WAYLAND_DISPLAY`, `WAYLAND_SOCKET`, `SWAYSOCK` |
| Wayland | `XDG_SESSION_TYPE=wayland`, `XDG_RUNTIME_DIR`, `WAYLAND_DISPLAY=wayland-N`, `SWAYSOCK=$XDG_RUNTIME_DIR/sway-ipc.UID.PID.sock` | `DISPLAY`, `XAUTHORITY`, `WAYLAND_SOCKET` |

For Wayland use two distinct user-owned sockets directly under a canonical
private runtime directory with mode 0700. Verify that both peers belong
to the same trusted, active Sway process in the same graphical login.
Require a single active display, a native undecorated window and a
matching `talos_scene_v2` subscription, tree and toplevel ID. Reject stock
Sway, the older experimental scene field, niri, XWayland and any mixed
environment for this route. The helper never requests a full output.

The [complete fixture](visual-app.c) uses a 400 × 224 window with a
protected neighbor. Run `sample` in the order of [visual.json](../../../actions/visual.json).
Use four fresh masked observations. Check the vertical track at (190, 120)
and button at (200, 28) in logical units, multiplied by the observed
integer scale for the original image pixels. Expect one change from 5 to
6, one activation, a right key pair and insertion of `中文✓` between L and R.
The application checks each cumulative state before another observation.
On Wayland it independently checks its sole mapped native GTK toplevel
and surface during delivery. The private [Sway driver](full.py) additionally
requires one matching native PID, handle, focus and scene across this
case, and four capture requests between trace fences. These trace counts
apply only to the isolated compositor. Never trace a physical desktop.

In the separate `all` case check two activations, a scrollbar advancing from 5
to 7, eight individually observed pairs, and a final literal replacement.
In a new process insert `中文🦀` between `L` and `R` without replacing either.
The app checks the exact contents internally. Its event counters and the
[driver](full.py) check both halves and the token of each key. Missing
or rejected handling after dispatch ends the session. No retry is allowed.
Without the [optional key integration](../../../integrations/gtk4/README.md)
the unmodified editor still accepts eligible direct insertion and the
scrollbar accepts an in-range step. Reject key delivery there. GTK reports
zero as its minimum increment, so use one accessible unit in that case.
Only button and scrollbar interiors enter the PNG. Editors remain black.

Use only a trusted non-private plain `GtkTextView` without embedded
images, child anchors or styling. GTK's
[visible character count](https://github.com/GNOME/gtk/blob/2938ffc815387baf7c7894dfe6e345fa35761eaf/gtk/gtkaccessibletext.c#L215-L229)
omits [hidden characters and pictures](https://github.com/GNOME/gtk/blob/2938ffc815387baf7c7894dfe6e345fa35761eaf/gtk/gtktextbuffer.c#L2283-L2297).
Check the two sides of the caret and reject a nonempty character
rectangle at the reported end. Compare [Orca's window coordinates](https://github.com/GNOME/orca/blob/f3567314eccf87c71e48da926f19855027433db6/src/orca/ax_text.py#L1060-L1079).
Before whole-field replacement also check for explicit attributes at
every offset including the endpoint, capped at 16,384 characters within
the same 250 ms final sample. Any timeout refuses the write. These checks
cannot establish that arbitrary rich text or private input is safe.
Never fetch the editor contents to classify it.

The [Sway tests](sway_race.py) cover loss of authority before capture,
dispatch and image delivery. Check a delayed login1 signal, a transient
popup and a native compositor lock with no mapped lock surface. Only the
[private test client](scene-check.c) may acquire and release its own lock
on a preconnected socket of the nested `/sway`. The isolated compositor
trace keeps only capture and fence tokens. Wait for the fence even when
expecting zero captures. Record zero late images, unintended clicks and
guard effects. Preserve real login, device, TUI and SDK tests separately.

### Manual Linux matrix

The [visual workflow](../../../../.github/workflows/qualify-computer-visual.yml)
has a separate `linux-full` choice. On protected main, the named operator
must approve both local captures and clicks (`approve_local_buttons`) and
local synthetic gestures and text (`approve_local_actions`). Both default
to false. Leave the second unchecked for the original X11 and macOS jobs.
Routine CI never invokes the desktop.

Each disposable native runner builds one local `linux-visual` package.
The [launcher](run-container.sh) checks its helper digest against the
receipt for the same commit, target, run and attempt before each launch
and again after a successful exit. Failure or timeout goes straight to
cleanup. Two new containers run the X11 and Sway suites above
with separate private buses, PID namespaces, simulated login1 and empty
temporary filesystems. No host display, input device, credentials,
network or writable source is mounted. The Sway lock cases use the
nested compositor only. Keep the source and package hashes, job links
and fixed counters. Never export images or a runnable helper from these
jobs.

The [test image](Containerfile.full) uses architecture-specific Ubuntu
26.10 image digests and the distribution's signed package repositories.
Build the [Sway extension](../../../integrations/sway/README.md) with
[wlroots 0.20.3](https://gitlab.freedesktop.org/wlroots/wlroots/-/tree/0.20.3)
from source. Use the [cached upstream tarball](https://distfiles.alpinelinux.org/distfiles/edge/wlroots-0.20.3.tar.gz)
because the [first hosted run](https://github.com/wjhuang88/talos-plugins/actions/runs/53004810497)
rejected different bytes from the live archive endpoint on both CPUs.
Keep the original SHA-256 checks before the build and in the image,
plus the MIT license check. The cached file also matches the SHA-512 in [Alpine's packaging record](https://github.com/alpinelinux/aports/blob/12f23aee6ba47ea013b4d0542eb79e6d3b135085/community/wlroots0.20/APKBUILD).
Use only the X11 backend and software rendering in the nested compositor.
The build dependencies stay in the temporary image and never enter the
TBND. For local Podman comparisons use `notmpcopyup` on both tmpfs mounts
to [start empty](https://docs.podman.io/en/latest/markdown/podman-run.1.html#tmpfs-fs).
