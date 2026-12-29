"""Exercise the availability probe on a fresh private bus with no desktop."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import unittest

from gi.repository import Gio, GLib

PORTAL = "org.freedesktop.portal.Desktop"
OBJECT = "/org/freedesktop/portal/desktop"
GETS = [("org.freedesktop.portal.ScreenCast", "AvailableSourceTypes"),
        ("org.freedesktop.portal.RemoteDesktop", "AvailableDeviceTypes")]
NODE = Gio.DBusNodeInfo.new_for_xml("""
<node><interface name="org.freedesktop.DBus.Properties">
  <method name="Get">
    <arg type="s" direction="in"/><arg type="s" direction="in"/>
    <arg type="v" direction="out"/>
  </method>
</interface></node>
""")


class PortalTests(unittest.TestCase):
    def setUp(self):
        # No inherited bus, registered desktop services, grants or Wayland socket.
        self.private = Gio.TestDBus.new(Gio.TestDBusFlags.NONE)
        self.private.up()
        self.addCleanup(self.private.down)
        self.address = self.private.get_bus_address()
        self.bus = Gio.DBusConnection.new_for_address_sync(
            self.address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT |
            Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        self.addCleanup(self.bus.close_sync, None)
        self.events = []

    def name(self, method):
        args = (PORTAL, 4) if method == "RequestName" else (PORTAL,)
        result = self.bus.call_sync(
            "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", method,
            GLib.Variant("(su)" if len(args) == 2 else "(s)", args), GLib.VariantType.new("(u)"),
            Gio.DBusCallFlags.NO_AUTO_START, 2000, None)
        self.assertEqual(result.unpack(), (1,))

    def probe(self, expected=0, args=("--isolated-wayland",)):
        result = subprocess.run(
            [BINARY, *args], capture_output=True, timeout=8,
            env={"DBUS_SESSION_BUS_ADDRESS": self.address, "WAYLAND_DISPLAY": "fixture",
                 "XDG_SESSION_TYPE": "wayland"})
        self.assertEqual(result.returncode, expected)
        if expected:
            self.assertEqual(result.stdout, b"")
            return None
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def get(self, connection, sender, path, interface, method, params, request):
        message = request.get_message()
        self.events.append((params.unpack(), message.get_destination(),
                            bool(message.get_flags() & Gio.DBusMessageFlags.NO_AUTO_START)))
        value = self.fixture[GETS.index(params.unpack())]
        if value == "withdraw":
            self.name("ReleaseName")
            value = 2
        if value == "timeout":
            # Leave this one unanswered. The other property must still be read.
            return
        if value is None:
            request.return_dbus_error("org.freedesktop.DBus.Error.UnknownProperty", "omitted")
            return
        failures = {"read_denied": "AccessDenied", "invalid_args": "InvalidArgs", "unavailable": "Failed"}
        if value in failures:
            name = failures[value]
            request.return_dbus_error("org.freedesktop.DBus.Error." + name, "private fixture detail")
            return
        kind = {str: "s", bool: "b", int: "u"}[type(value)]
        request.return_value(GLib.Variant("(v)", (GLib.Variant(kind, value),)))

    def test_private_properties(self):
        self.probe(2, ())
        self.probe(77)
        self.name("RequestName")
        token = self.bus.register_object(OBJECT, NODE.interfaces[0], self.get, None, None)
        self.addCleanup(self.bus.unregister_object, token)
        cases = [
            (2, 0, True, False, False),
            (2, 1, True, False, True),
            (0, 2, False, True, False),
            (2, None, True, None, None),
            (None, 2, None, True, False),
            ("2", True, None, None, None),
            ("read_denied", 2, None, True, False),
            (2, "read_denied", True, None, None),
            (2, "invalid_args", True, None, None),
            (2, "unavailable", True, None, None),
            (7, 7, True, True, True),
            ("timeout", 2, None, True, False),
            (2, "timeout", True, None, None),
            (2, "withdraw", None, None, None),
        ]
        def status(value):
            if value is None:
                return "missing"
            if value in ("timeout", "unavailable", "read_denied", "invalid_args"):
                return value
            return "read" if type(value) is int else "invalid"

        with ThreadPoolExecutor(max_workers=1) as worker:
            for sources, devices, window, pointer, keyboard in cases:
                with self.subTest(sources=sources, devices=devices):
                    self.events.clear()
                    self.fixture = (sources, devices)
                    loop = GLib.MainLoop()
                    future = worker.submit(self.probe, 77 if devices == "withdraw" else 0)
                    future.add_done_callback(lambda _: GLib.idle_add(loop.quit))
                    loop.run()
                    actual = future.result()
                    self.assertEqual(self.events, [(prop, self.bus.get_unique_name(), True) for prop in GETS])
                    if devices == "withdraw":
                        self.assertIsNone(actual)
                    else:
                        monitor = sources == 7 if type(sources) is int else None
                        touch = devices == 7 if type(devices) is int else None
                        expected = dict(source_status=status(sources), device_status=status(devices),
                                        window=window, monitor=monitor, virtual_monitor=monitor,
                                        pointer=pointer, keyboard=keyboard, touchscreen=touch)
                        self.assertEqual(json.dumps(actual, sort_keys=True), json.dumps(expected, sort_keys=True))


if __name__ == "__main__":
    BINARY = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
