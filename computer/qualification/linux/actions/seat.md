# Login and lock checks in a diskless guest

[Computer #210](../../../../docs/tasks/computer-actions.md#diskless-linux-login-and-lock-checks)
uses a separate [guest driver](seat.py) for systemd-logind. It never
starts the simulated login1 service used by [the container tests](README.md#isolated-execution).
The application, AT-SPI bus, two lockers and helper run as the same
unprivileged fixture user. Only the guest controller can switch VTs
or end a login. None of this code is a bundle resource.

**Use five fresh, dedicated QEMU guests.** Never use an ordinary VM,
an operator session, a host terminal, a mounted home or a host bus.
Each guest is discarded while locked or after the test login exits.
Do not try to unlock it. The command-line opt-in covers only these
synthetic GTK children and local counters. Never save frames, pipe
transcripts, control names or private desktop data.

## Prepare the test inputs

From a clean native Linux x86_64 checkout, use Rust 1.99.0 and the
[local build prerequisites](README.md#isolated-execution). Use an
empty output location. Keep the locally built helper and receipt
together. Verify the receipt against the exact helper, bundle, target,
source and notices before staging. Never boot a downloaded helper.

```sh
target=x86_64-unknown-linux-musl
python3 -B scripts/test_computer_fixture.py "$target" --visual --output target/seat-build
a=computer/qualification/linux/actions
cc -std=c17 -O2 -Wall -Wextra -Werror "$a/actions-app.c" -o target/seat-app $(pkg-config --cflags --libs gtk4)
cc -std=c17 -O2 -Wall -Wextra -Werror "$a/reads.c" -o target/seat-reads -lXtst -lX11
env -i target/seat-app --check
env -i target/seat-reads --check
sha256sum "computer/target/$target/release/talos-computer-helper" target/seat-app target/seat-reads
```

Create a private, memory-only Linux root with systemd as PID 1, a
system bus at `/run/dbus/system_bus_socket`, systemd-logind, PAM,
procfs, cgroup v2, sysfs, a virtual VGA console, GTK 4, Xvfb, xdotool,
D-Bus session tools, AT-SPI services, Python 3.14 with PyGObject,
Sway with Pixman, i3lock and Swaylock. Disable core dumps. Keep
journals volatile. Use only a locked fixture account, no password
entry, no display manager and no credential prompt.

* Stage the three local executables in order at `/helper`, `/actions-app`
  and `/reads`. Put just their three lowercase SHA-256 values, one per
  line in order, in `/fixture/hash`. Make all test inputs root-owned
  and read-only to the fixture user. The hashes guard against a staging
  mistake. Authenticate the source and tools independently.
* Copy `seat.py`, `driver.py`, `buttons.py` and `login.py` into `/fixture`.
  The last file supplies a shared constant only. Copy the repository's
  `scripts/*.py` modules to `/scripts`. Set `PYTHONPATH=/scripts:/fixture`
  only for the private driver. Do not forward the host environment.
* Run QEMU unprivileged with KVM, two CPUs, 1536 MiB, a kernel and an
  initramfs. Use `-no-user-config -nodefaults -display none -vga std
  -nic none -monitor none -no-reboot`, no input forwarding, shared
  directories, drives or host devices. Bound the VM externally, with
  standard input closed and a private serial console for fixed results.
  Use DMI vendor `QEMU`, hostname `fixture`, loopback only and no
  block devices. Add exactly one `talos.test=seat-CASE` kernel argument.

## Start a private login inside the guest

The guest controller runs independently of the test session. Give
`fixture` UID 1000 and a new empty `/home/fixture`. Use a dedicated
service with `User=fixture`, `PAMName=fixture`, `TTYPath=/dev/tty1`,
`StandardInput=tty` and a fresh PAM session through `pam_systemd`.
Use `XDG_SESSION_CLASS=user`, `XDG_SEAT=seat0`, `XDG_VTNR=1` and
`XDG_SESSION_TYPE=x11` or `wayland`. Check the active, local, unlocked
user session, its seat and tty in logind. The resulting runtime
directory must be `/run/user/1000`.

Use a private `dbus-run-session`, `LANG=C.UTF-8`, `GTK_A11Y=atspi`,
`GSK_RENDERER=cairo`, `GSETTINGS_BACKEND=memory` and the corresponding
`GDK_BACKEND`. The desktop and helper must belong to this login scope.

* For X11 supply `DISPLAY=:37` and the matching `PAM_XDISPLAY` to
  `pam_systemd` as a display manager would. The recorded guest used
  a session module whose only open-session action set that PAM item.
  Start a fresh Xvfb on `:37` at 1280 × 1024 × 24 with TCP disabled
  and no window manager. Only the driver focuses its own GTK child.
* For Wayland keep the login's X display empty. Use Xvfb only as a
  private backend for Sway with `WLR_BACKENDS=x11`, `WLR_RENDERER=pixman`,
  `xwayland disable` and no focus following the pointer. Wait for its
  socket. Only the GTK side and locker need `WAYLAND_DISPLAY=wayland-1`.
  Remove `DISPLAY` before running the driver.
* The helper receives just the private session bus address for semantic
  requests. Only X11 image checks also pass `DISPLAY=:37` and
  `XDG_SESSION_TYPE=x11`. No login
  override, Wayland socket or keyboard input goes to the helper.

Inside that guest service only, the entry point is
`python3 -Bu /fixture/seat.py --approve-isolated-seat CASE`. The final
argument must match the boot marker. No PID, program path or operator
text is accepted. Each row requires a separate boot.

| CASE | Conditions to verify |
| --- | --- |
| `x11` | Denial, 1× click, semantic writes, four withdrawals, rebuilt application and session, dropped receipt, 2× click and a terminal i3lock with two pending semantic targets |
| `x11-buttons` | One approved image, then i3lock. A new image request and previous pixel target on separate pipes must both fail. Require one total GetImage and zero effects. |
| `wayland` | Initial and rebuilt semantic writes, four withdrawals and a terminal Swaylock with two pending semantic targets |
| `x11-exit` | Idle semantic observation and open pipes at termination of the X11 login |
| `wayland-exit` | The same exit check for the Wayland login |

## Independent controller and receipts

Use a trusted controller built into the disposable guest. No component
in the bundle or this driver has controller privileges. Use the presence
of fresh, empty, single-link regular files owned by UID 1000 under
`/home/fixture` only. Never interpret their contents, follow links or
accept a session, device or PID from the user process. Check markers
against the boot case. Stop on errors, duplicate markers, timeout or
missing evidence.

1. In the transition cases, honor only `vt2` and `vt1` in alternating
   order. Switch the virtual console of this guest to the fixed
   destination and remove the marker. The driver waits for both
   `tty0/active` and the session's `Active` property. Separately,
   `SetLockedHint` tests only the hint. In each pair try the old
   reference once while withdrawn and in a new case once after return.
2. Require `stale_target`, clean stop and application readback with all
   counters zero. Each negative case must finish in less than ten
   seconds from before application launch through readback. The helper
   allows 30 seconds for an observation. Discard slow results rather than
   crediting a possible expiry. X RECORD counts GetImage requests
   without subscribing to image data. For locks, require i3lock's
   [sleep lock descriptor closure](https://github.com/i3/i3lock/blob/2.16/i3lock.c#L914-L916)
   or Swaylock's readiness byte, loss of GTK activation and a live
   locker through readback. Do not infer a lock from the hint. Require
   the correct final `PASS seat CASE` and `passed` marker before shutdown.
3. For the two exit checks, `observed` is a readiness signal only.
   Independently confirm the original fixture session, class, display
   type, seat and UID, the two live executables in its scope, the exact
   helper arguments and open pipes. Hold a pidfd for each, then use
   logind to terminate only that guest login. Within ten seconds confirm
   both pidfds report exit, the session and its cgroup are gone and
   logind remains active. The driver must never report its own success.
4. Power off the guest on success or failure. Discard the guest root.
   Report only the fixed counters, build identity, environment and
   outcome. No operation may be retried after possible dispatch.

These tests qualify specific private Linux sessions. A physical user
login, a display-manager logout, another locker, a host-managed process
tree and client approvals need their own evidence.

## Complete visual actions

Run the original five cases with the current local `linux-visual` helper
first. Keep the original three-file digest list for those boots. For
the following four additional boots use [seat_full.py](seat_full.py)
only after separate approval of a disposable seat and its synthetic
local images, gestures and edits. The new controls use the same
[private login](#start-a-private-login-inside-the-guest) and
[controller rules](#independent-controller-and-receipts). Never use
this driver on a workstation or on a login shared with other tasks.

1. Compile the [extended GTK target](visual-app.c) with the
   [application-owned key controller](../../../integrations/gtk4/README.md).
   Use the same source tree and compiler as for the original GTK target.

   ```sh
   cc -std=c17 -O2 -Wall -Wextra -Werror -I computer/integrations/gtk4 \
     computer/qualification/linux/actions/visual-app.c computer/integrations/gtk4/talos-keys.c \
     -o target/seat-visual $(pkg-config --cflags --libs gtk4)
   sha256sum target/seat-visual
   ```

2. Stage the result as `/visual-app` and also copy `seat_full.py` and
   `full.py` to `/fixture`. Append the visual application hash to
   `/fixture/hash`. Only on Wayland, include the locally built
   [dedicated Sway](../../../integrations/sway/README.md) with its license
   in the guest. Use a root-owned `/usr/bin/sway` and append its hash as
   the fifth line. Do not change the host compositor. The module
   `login.py` is an import dependency only. Keep logind in charge.
3. Use one undecorated 400 × 224 window, unit scale and one seat. In
   the private Sway configuration disable Xwayland, borders, pointer
   focus and pointer warping. Set new native windows floating and
   centered with size 400 × 224. Check that Sway is a member of the
   same graphical login. Pass the absolute
   `/run/user/1000/sway-ipc.1000.PID.sock` for this child as `SWAYSOCK`
   alongside its Wayland display name. For X11 omit both Wayland fields
   and the Sway socket. Omit `XAUTHORITY` on both. Use the
   [minimal helper environment](README.md#complete-local-actions).
4. Match the sole `talos.test=seat-CASE` argument to the case below.
   Start `python3 -Bu /fixture/seat_full.py --approve-isolated-seat --approve-local-actions CASE`
   inside that guest only. Use a fresh boot for each row. Do not submit
   any external PID or application path.

| CASE | Required observations |
| --- | --- |
| `x11-full` | Six independent action cases and five withdrawals, then discard the locked X11 guest |
| `wayland-full` | The same checks on the native Sway toplevel, ending with Swaylock |
| `x11-full-exit` | Terminate the guest login after a valid image and before the pending key |
| `wayland-full-exit` | The same termination check for the native Wayland application |

The positive cases check activation, scroll, eight pairs, whole-field
replacement and insertion. The other controls cover an unregistered
editor, an ignored or diverted key and a discarded receipt. Check
both key counters and guard effects inside the application. After a
confirmed insertion the driver submits the consumed reference with a
new request ID and requires refusal. Never retry an uncertain action.

For each of the hint, hint-return, VT, VT-return and actual lock
cases, prepare five independent helper sessions on a fresh application.
Leave one without an image. In each of the others, prepare one approved
observation for a click, scroll, insertion or key. After withdrawal
require exactly five `stale_target` errors, zero effects and the original
application state. Each group must finish within the ten-second bound.
On X11 start the [future-client counter](https://www.x.org/releases/current/doc/recordproto/record.html)
before opening any helper connection. Require exactly four GetImage
requests in total, matching the four preparations. Keep the counter
active through readback and helper teardown so an extra request on a
retained connection fails the test. Do not infer a Wayland capture
count from the wire. Require
the terminal locker to remain live. The exit cases leave both pipes
open and must be verified independently by the controller, using
`/visual-app` as the child. No exit case may report a driver pass.
