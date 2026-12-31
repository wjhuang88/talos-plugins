"""Test-only login1 peer for a private system bus inside the disposable sandbox."""
import os
from pathlib import Path
from gi.repository import Gio, GLib

ROOT = "/org/freedesktop/login1"
SESSION = ROOT + "/session/test"
SEAT = ROOT + "/seat/test"
SERVICE = "org.freedesktop.login1"
MODE = Path("/tmp/login-state")


def method(bus, sender, path, interface, name, args, invocation):
    target = MODE.read_text()
    current = SESSION + "2" if target == str(args.unpack()[0]) else SESSION
    invocation.return_value(GLib.Variant("(o)", (current,)))


def prop(bus, sender, path, interface, key):
    mode = MODE.read_text()
    if key == "LockedHint" and mode.startswith("after-"):
        _, count, effect = mode.split("-")
        if int(count) > 1:
            MODE.write_text(f"after-{int(count)-1}-{effect}")
        else:
            mode = effect
            MODE.write_text(effect)
    if key == "LockedHint" and mode in ("locksignal", "seatsignal"):
        if mode == "locksignal":
            bus.emit_signal(None, SESSION, SERVICE + ".Session", "Lock", None)
        else:
            change = GLib.Variant("(sa{sv}as)", (SERVICE + ".Seat", {}, ["ActiveSession"]))
            bus.emit_signal(None, SEAT, "org.freedesktop.DBus.Properties", "PropertiesChanged", change)
    if key == "LockedHint" and mode == "hold":
        Path("/tmp/queried").touch()
        while MODE.read_text() == "hold":
            GLib.usleep(10000)
    if key == "LockedHint" and mode == "pause":
        # Only the Xvfb or Sway launched inside this private PID namespace.
        # A pidfd prevents resumption or suspension of a recycled PID.
        import signal
        pid = int(os.environ["FIXTURE_SERVER"])
        server = os.pidfd_open(pid)
        binary = os.readlink(f"/proc/{pid}/exe")
        x11 = (os.environ.get("DISPLAY") == ":37" and Path("/reads").is_file()
               and binary in ("/usr/bin/Xvfb", "/usr/lib/xorg/Xvfb"))
        wayland = (os.environ.get("WAYLAND_DISPLAY") == "wayland-1" and "DISPLAY" not in os.environ
                   and Path("/layer").is_file() and binary == "/sway")
        if pid <= 1 or not (x11 or wayland):
            raise SystemExit(2)
        MODE.write_text("paused")
        signal.pidfd_send_signal(server, signal.SIGSTOP)

        def resume():
            signal.pidfd_send_signal(server, signal.SIGCONT)
            os.close(server)
            print("RESUMED", flush=True)
            return False

        def lock():
            MODE.write_text("locked")
            bus.emit_signal(None, SESSION, SERVICE + ".Session", "Lock", None)
            bus.flush_sync(None)
            print("LOCKED", flush=True)
            GLib.timeout_add(15 if wayland else 40, resume)
            return False

        GLib.timeout_add(20, lock)
    values = {
        "ActiveSession": ("test", SESSION if mode != "seat" else "/"),
        "User": (os.getuid() + int(mode == "user"), ROOT + "/user/test"),
        "Seat": ("test", SEAT),
        "Display": ":38" if mode == "otherdisplay" else os.environ.get("DISPLAY", ""),
        "Class": "user" if mode != "greeter" else "greeter",
        "Type": mode if mode in ("tty", "wayland") else os.environ["GDK_BACKEND"],
        "Remote": mode == "remote",
        "Active": mode != "inactive",
        "State": "closing" if mode == "logout" else "active",
        "LockedHint": mode == "locked",
    }
    return GLib.Variant(PROPS[key], values[key])


PROPS = dict(ActiveSession="(so)", User="(uo)", Seat="(so)", Class="s", Type="s", Display="s",
             Remote="b", Active="b", State="s", LockedHint="b")
if __name__ == "__main__":
    if __file__ != "/fixture/login.py" or not Path("/helper").is_file():
        raise SystemExit("Run verify.sh in a clean local checkout")
    Path("/run/dbus").mkdir()
    import subprocess
    subprocess.run(["dbus-daemon", "--session", "--fork",
                    "--address=unix:path=/run/dbus/system_bus_socket"], check=True)
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    MODE.write_text("normal")
    for path, name, methods in [
        (ROOT, "Manager", '<method name="GetSessionByPID"><arg type="u" direction="in"/>'
                          '<arg type="o" direction="out"/></method>'),
        (SEAT, "Seat", '<property name="ActiveSession" type="(so)" access="read"/>'),
        (SESSION, "Session", "".join(f'<property name="{k}" type="{v}" access="read"/>'
                                     for k, v in PROPS.items() if k != "ActiveSession")),
    ]:
        xml = f'<node><interface name="{SERVICE}.{name}">{methods}</interface></node>'
        iface = Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
        bus.register_object(path, iface, method, prop, None)
    Gio.bus_own_name_on_connection(bus, SERVICE, Gio.BusNameOwnerFlags.NONE,
                                   lambda *_: print("ready", flush=True), None)
    GLib.MainLoop().run()
