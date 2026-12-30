# Wayland source and input checks

[Computer #210](../../../docs/tasks/computer-actions.md) separates platform
availability from user consent and the effect in the target application.
The [qualification example](portal.rs) never runs in a packaged helper.
It reads just two public properties of an **already running** desktop
portal. It never creates a portal session, requests a source, connects
to PipeWire, changes focus or sends input.

## Reproduce without a desktop

Run from `computer/` with Rust 1.99.0, Python 3, GIO bindings and
`dbus-daemon`. The `atspi` feature supplies the existing locked zbus
and Tokio dependencies. This check makes no AT-SPI call.

```sh
cargo test --locked --features atspi --example qualify_wayland_portal
cargo build --locked --features atspi --example qualify_wayland_portal
/usr/bin/python3 -B qualification/linux/test-portal.py target/debug/examples/qualify_wayland_portal
```

The [private fixture](test-portal.py) starts an empty GIO test bus.
It checks the absent service before registering its own two properties.
It covers a window source with no pointer, keyboard only, the converse,
missing properties, invalid types, denied reads, independent timeouts
and owner withdrawal. It requires queries to the unique owner with
auto-start disabled. No desktop capability follows from a fixture result.

## Read a disposable Wayland session

Run only in an isolated, explicitly selected account with its own
Wayland compositor and local session bus. Check both settings separately.
Inspect the public properties using an independent client as well.

```sh
target/debug/examples/qualify_wayland_portal --isolated-wayland
busctl --user --auto-start=no --timeout=2s get-property \
  org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop \
  org.freedesktop.portal.ScreenCast AvailableSourceTypes
busctl --user --auto-start=no --timeout=2s get-property \
  org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop \
  org.freedesktop.portal.RemoteDesktop AvailableDeviceTypes
```

Only `read` reports a Boolean, including a zero mask. The
[ScreenCast property](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.ScreenCast.html)
reports monitor, window and virtual monitor on bits 1, 2 and 4.
[RemoteDesktop](https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html)
reports keyboard, pointer and touchscreen on the same masks. Never
interpret bits in one group as capabilities of the other.

A group stays `null` for `missing`, `invalid_args`, `read_denied`,
`timeout`, `invalid` or `unavailable`. A property read denial says
nothing about a user decision on a future session. GDBus may report
InvalidArgs for an absent interface. Never parse a localized denial
or print a raw reply. Each property call has a one-second budget. A
missing owner, a different owner at the end or a five-second overall
timeout yields status 77 and no report. Missing opt-in or invalid
environment yields status 2. The probe compares the unique owner at
the start and end only. The same connection can release and reacquire
the well-known name between samples without being detected.
The result can include two unknown groups. No result authorizes input.

## Reproduce the different portal configurations

Use a new private home, runtime directory, private D-Bus, software
rendering and no host input, display or network access for each run.
Use a disposable headless Mutter compositor and PipeWire. In that
private home only, set `.config/xdg-desktop-portal/portals.conf` before
starting the services. For the window-only check use

```ini
[preferred]
default=none
org.freedesktop.impl.portal.ScreenCast=gnome
org.freedesktop.impl.portal.RemoteDesktop=none
org.freedesktop.impl.portal.Access=gtk
```

Repeat in separate disposable sessions with both entries set to
`gnome`, then with ScreenCast set to `none` and RemoteDesktop set to
`gnome`. Use `mutter --headless --no-x11 --virtual-monitor 800x600`.
Before starting a portal, check exit 77. For a ready backend, wait
for `org.gnome.Mutter.ScreenCast`, then explicitly start the GNOME
portal backend in the fixture and wait for its source property.
Start the public portal last. Use the two public properties above
for the measurement. A cold start can advertise different masks.
Record actual values and startup order. No automatic retries.

Only an independently authorized window selection, its bound stream
and a decoded live frame can qualify capture. Input needs a separate
grant and a provable destination at dispatch. On missing interfaces,
denial, stale mappings or expiry leave that route unavailable. Never
substitute monitor capture, compositor-wide injection or XWayland.

## Configure a single source and close before Start

The [separate opt-in example](window.rs) checks the public ScreenCast
request and session protocol. The original property probe remains passive.
Build from a clean checkout and run the [private bus suite](test-window.py)
first. It supplies its own local service without activation directories.

```sh
cargo build --locked --features atspi --example qualify_wayland_window
/usr/bin/python3 -B qualification/linux/test-window.py target/debug/examples/qualify_wayland_window
```

In the isolated ScreenCast-only compositor above, require native Wayland
without DISPLAY and a single absolute Unix socket address. After the
independent startup and mask checks, run the second example there only.

```sh
target/debug/examples/qualify_wayland_window --configure-window-only
```

It addresses the existing unique owner with auto-start disabled, watches
ownership and session closure and requires ScreenCast version 4 or newer,
window sources and a hidden cursor. It listens for each unicast response
on its fresh expected request path before sending the method. It requires
the expected session handle and an empty successful selection response.
Selection requests one window, no cursor and no persistence. There is no
Start, chooser, permission request, stream, input, device selection or
restore token. No session or request identifier is printed.

The example attempts Close on the original owner and predicted session
path even after an unsuccessful request. It checks the typed session
version before Close and UnknownMethod afterwards. Version zero is valid.
The first three seconds cover setup, the request pair has four seconds
and the entire test has ten seconds. Configuration and closure must both
succeed for exit 0. Invalid invocation exits 2. All other failures exit
77 without a report. A process exit drops the private bus connection.
Only the successful configuration and closure are measured. Actual
window selection, a trusted stream-to-application binding, redaction
and directed input remain separate work.
