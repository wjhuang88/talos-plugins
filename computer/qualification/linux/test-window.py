"""Exercise the opt-in source configuration example on a private bus."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import select
import subprocess
import sys
import tempfile
import unittest

from gi.repository import Gio, GLib

PORTAL = "org.freedesktop.portal.Desktop"
ROOT = "/org/freedesktop/portal/desktop"
SCREEN = "org.freedesktop.portal.ScreenCast"
SESSION = "org.freedesktop.portal.Session"
PROPS = "org.freedesktop.DBus.Properties"
REQUEST = "org.freedesktop.portal.Request"
DBUS = "org.freedesktop.DBus"
V = GLib.Variant
NODE = Gio.DBusNodeInfo.new_for_xml(f"""
<node>
  <interface name="{PROPS}">
    <method name="Get">
      <arg type="s" direction="in"/><arg type="s" direction="in"/>
      <arg type="v" direction="out"/>
    </method>
  </interface>
  <interface name="{SCREEN}">
    <method name="CreateSession">
      <arg type="a{{sv}}" direction="in"/><arg type="o" direction="out"/>
    </method>
    <method name="SelectSources">
      <arg type="o" direction="in"/><arg type="a{{sv}}" direction="in"/>
      <arg type="o" direction="out"/>
    </method>
    <method name="Start"/>
  </interface>
  <interface name="{SESSION}"><method name="Close"/></interface>
</node>
""")


class WindowTests(unittest.TestCase):
    def setUp(self):
        # TestDBus may choose an abstract socket. Require the same absolute
        # filesystem address as the operator probe and no activation paths.
        directory = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(directory.cleanup)
        config = Path(directory.name, "private.conf")
        self.address = f"unix:path={directory.name}/bus"
        config.write_text(f"""<busconfig>
          <type>session</type><listen>{self.address}</listen><auth>EXTERNAL</auth>
          <policy context="default">
            <allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/>
          </policy>
        </busconfig>""", encoding="utf-8")
        daemon = subprocess.Popen(
            ["dbus-daemon", f"--config-file={config}", "--nofork", "--print-address=1"],
            stdout=subprocess.PIPE)
        self.addCleanup(daemon.stdout.close)
        self.addCleanup(daemon.wait, 5)
        self.addCleanup(daemon.terminate)
        self.assertTrue(select.select([daemon.stdout], [], [], 5)[0])
        self.assertEqual(daemon.stdout.readline().decode().strip().split(",")[0], self.address)
        self.bus = self.connect()
        self.other = self.connect()
        self.seen = set()
        self.session_objects = []
        self.export(ROOT, PROPS)
        self.export(ROOT, SCREEN)

    def connect(self):
        bus = Gio.DBusConnection.new_for_address_sync(
            self.address, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT |
            Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
        self.addCleanup(bus.close_sync, None)
        return bus

    def export(self, path, interface):
        key = self.bus.register_object(path, NODE.lookup_interface(interface), self.dispatch, None, None)
        if path == ROOT:
            self.addCleanup(self.bus.unregister_object, key)
        else:
            self.session_objects.append(key)

    def name(self, acquire):
        method, args = ("RequestName", V("(su)", (PORTAL, 4))) if acquire else (
            "ReleaseName", V("(s)", (PORTAL,)))
        result = self.bus.call_sync(
            DBUS, "/org/freedesktop/DBus", DBUS, method, args, GLib.VariantType.new("(u)"),
            Gio.DBusCallFlags.NO_AUTO_START, 2000, None)
        self.assertEqual(result.unpack(), (1,))

    def token(self, options, key):
        token = options.pop(key)
        self.assertRegex(token, re.compile(r"^talos[0-9a-f]{32}$"))
        self.assertNotIn(token, self.seen)
        self.seen.add(token)
        return token

    def dispatch(self, connection, sender, path, interface, method, params, call):
        try:
            message = call.get_message()
            self.assertEqual(message.get_destination(), self.bus.get_unique_name())
            self.assertTrue(message.get_flags() & Gio.DBusMessageFlags.NO_AUTO_START)
            self.assertEqual(sender, self.sender or sender)
            self.sender = sender
            if method == "Get":
                iface, key = params.unpack()
                self.events.append(key)
                if path == ROOT:
                    self.assertEqual(iface, SCREEN)
                    mask = {"AvailableSourceTypes": 2, "version": 4, "AvailableCursorModes": 1}
                    value = mask[key]
                    if self.case == "monitor" and key == "AvailableSourceTypes":
                        value = 1
                    if self.case == "old" and key == "version":
                        value = 3
                    if self.case == "cursor" and key == "AvailableCursorModes":
                        value = 2
                else:
                    self.assertEqual((iface, path, key), (SESSION, self.session, "version"))
                    value = 0
                call.return_value(V("(v)", (V("u", value),)))
                return
            self.events.append(method)
            if method == "Close":
                self.assertEqual((interface, path), (SESSION, self.session))
                if self.case == "bad-close":
                    call.return_dbus_error("org.freedesktop.DBus.Error.Failed", "secret")
                    return
                if self.case != "lingering":
                    while self.session_objects:
                        self.bus.unregister_object(self.session_objects.pop())
                call.return_value(V("()", ()))
                return
            self.assertEqual((path, interface), (ROOT, SCREEN))
            self.assertIn(method, ("CreateSession", "SelectSources"))
            create = method == "CreateSession"
            options = params.unpack()[-1]
            typed = params.get_child_value(0 if create else 1)
            prefix = sender[1:].replace(".", "_")
            request = f"{ROOT}/request/{prefix}/" + self.token(options, "handle_token")
            if create:
                self.session = f"{ROOT}/session/{prefix}/" + self.token(options, "session_handle_token")
                self.assertEqual(options, {})
                self.export(self.session, PROPS)
                self.export(self.session, SESSION)
                details = {"session_handle": V("s", self.session)}
                if self.case == "handle":
                    details = {"session_handle": V("s", self.session + "_foreign")}
                if self.case == "type":
                    details = {"session_handle": V("o", self.session)}
            else:
                self.assertEqual(params.unpack()[0], self.session)
                self.assertEqual(options, dict(types=2, multiple=False, cursor_mode=1, persist_mode=0))
                for key in options:
                    kind = "b" if key == "multiple" else "u"
                    self.assertIsNotNone(typed.lookup_value(key, GLib.VariantType.new(kind)))
                details = {}
                if self.case == "extra":
                    details["restore_token"] = V("s", "secret")
                if self.case == "reacquire":
                    self.name(False)
                    self.name(True)
            if self.case == "revoked" and create:
                self.bus.emit_signal(sender, self.session, SESSION, "Closed", V("(a{sv})", ({},)))
            code = int((create and self.case == "cancel") or (not create and self.case == "denied"))
            response = V("(ua{sv})", (code, details))
            if self.case == "foreign" and not create:
                self.other.emit_signal(sender, request, REQUEST, "Response", response)
                self.bus.emit_signal(sender, request + "_other", REQUEST, "Response", response)
            elif self.case != "timeout" or create:
                dest = None if self.case == "broadcast" else sender
                # Deliberately send the signal before returning the request path.
                self.bus.emit_signal(dest, request, REQUEST, "Response", response)
                if self.case == "duplicate":
                    self.bus.emit_signal(sender, request, REQUEST, "Response", response)
            if self.case == "path" and create:
                request += "_other"
            call.return_value(V("(o)", (request,)))
        except Exception as exc:
            self.errors.append(exc)
            call.return_dbus_error("org.freedesktop.DBus.Error.Failed", "private fixture detail")

    def run_probe(self, expected, args=("--configure-window-only",), **extra):
        env = dict(DBUS_SESSION_BUS_ADDRESS=self.address, WAYLAND_DISPLAY="fixture",
                   XDG_SESSION_TYPE="wayland")
        env.update(extra)
        result = subprocess.run([BINARY, *args], capture_output=True, timeout=13, env=env)
        self.assertEqual(result.returncode, expected, result.stderr)
        if expected:
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"secret", result.stderr)
            self.assertNotIn(b"talos", result.stderr)
        else:
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout),
                             dict(configured_window=True, closed=True, started=False))

    def test_explicit_local_opt_in(self):
        self.run_probe(2, ())
        self.run_probe(2, DISPLAY=":1")
        self.run_probe(2, WAYLAND_DISPLAY="")
        self.run_probe(2, XDG_SESSION_TYPE="x11")
        for address in ("unix:path=relative", "unix:abstract=other", "tcp:host=localhost",
                        self.address + ";unix:path=/tmp/other"):
            self.run_probe(2, DBUS_SESSION_BUS_ADDRESS=address)
        self.run_probe(77)

    def test_configuration(self):
        self.name(True)
        preflight = ["AvailableSourceTypes", "version", "AvailableCursorModes"]
        with ThreadPoolExecutor(max_workers=1) as worker:
            for case in ("ok", "monitor", "old", "cursor", "cancel", "handle", "type", "path",
                         "duplicate", "revoked", "broadcast", "denied", "extra", "reacquire",
                         "foreign", "timeout", "bad-close", "lingering", "ok"):
                with self.subTest(case=case):
                    self.case, self.events, self.errors, self.sender = case, [], [], None
                    loop = GLib.MainLoop()
                    job = worker.submit(self.run_probe, 0 if case == "ok" else 77)
                    job.add_done_callback(lambda _: GLib.idle_add(loop.quit))
                    loop.run()
                    while self.session_objects:
                        self.bus.unregister_object(self.session_objects.pop())
                    if self.errors:
                        raise self.errors[0]
                    job.result()
                    if case in ("monitor", "old", "cursor"):
                        n = {"monitor": 1, "old": 2, "cursor": 3}[case]
                        self.assertEqual(self.events, preflight[:n])
                        continue
                    sequence = preflight + ["CreateSession"]
                    if case in ("ok", "bad-close", "lingering", "denied", "extra", "reacquire",
                                "foreign", "timeout"):
                        sequence += ["version", "SelectSources"]
                    if case in ("ok", "bad-close", "lingering", "revoked"):
                        sequence += ["version"]
                    sequence.append("Close")
                    if case == "lingering":
                        sequence.append("version")
                    self.assertEqual(self.events, sequence)


if __name__ == "__main__":
    BINARY = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
