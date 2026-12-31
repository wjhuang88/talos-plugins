"""Private niri only. Match the new GTK processes without trusting titles.
No cast request, portal selection, pointer or keyboard commands.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import socket
import struct
import subprocess
import sys

from check_computer_session import require
from driver import HERE, Session, child, session as semantic_session, until


def record(reader):
    def fields(items):
        data = dict(items)
        require(len(data) == len(items), "duplicate field")
        return data

    data = reader.readline(65537)
    require(len(data) <= 65536 and data.endswith(b"\n"), "incomplete record")
    return json.loads(data.decode(), object_pairs_hook=fields)


class Compositor:
    def __init__(self, pid):
        self.pid = pid
        runtime = Path("/tmp/runtime")
        until(lambda: any(runtime.glob("niri*.sock")))
        self.path, = runtime.glob("niri*.sock")

    @contextmanager
    def request(self, name):
        require(name in ("EventStream", "Windows", "Casts"), "read-only queries only")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(4)
            sock.connect(str(self.path))
            peer = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            require(peer[:2] == (self.pid, os.getuid()), "unexpected compositor")
            sock.sendall(json.dumps(name).encode() + b"\n")
            with sock.makefile("rb") as stream:
                yield stream

    def inventory(self, name):
        with self.request(name) as stream:
            reply = record(stream)["Ok"][name]
            require(type(reply) is list, "expected inventory")
            return reply


def event(stream, name, matches):
    for _ in range(100):
        msg = record(stream)
        if name in msg and matches(msg[name]):
            return msg[name]
    raise ValueError("missing compositor event")


@contextmanager
def window(stream):
    with child(["/actions-app", "--isolated"], stderr=subprocess.DEVNULL) as app:
        require(app.stdout.readline() == f"READY {app.pid}\n".encode(), "missing app")
        opened = event(stream, "WindowOpenedOrChanged", lambda v: v["window"]["pid"] == app.pid)
        key = opened["window"]["id"]
        require(type(key) is int and key >= 0, "invalid window identity")
        yield app, key
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(app.stdout.readline() == b"READBACK 0 0 0\n" and app.wait(timeout=3) == 0
                and not app.stdout.read(1), "unexpected application effects")
        event(stream, "WindowClosed", lambda v: v["id"] == key)


def refusal(app, variables):
    env = {"DBUS_SESSION_BUS_ADDRESS": os.environ["DBUS_SESSION_BUS_ADDRESS"], **variables}
    with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.DEVNULL) as process:
        session = Session(process)  # Requires exactly the seven semantic operations.
        session.select()
        session.observe()
        session.request("observe", session.window, error="unsupported")
        session.stop(close=False)  # Includes EOF, so an attachment fails the run.


def exercise(compositor, stream):
    require(record(stream) == {"Ok": "Handled"}, "no compositor events")
    require(not compositor.inventory("Windows") and not compositor.inventory("Casts"),
            "expected an empty private compositor")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as trap:
        # A connection remains queued even if the helper immediately closes it.
        trap.bind("/tmp/.X11-unix/X38")
        trap.listen(8)
        with window(stream) as (first, before):
            refusal(first, {})
            with semantic_session(first) as original:
                original.select()
                target = original.observe()[0]
                with window(stream) as (second, after):
                    rows = compositor.inventory("Windows")
                    require(len(rows) == 2 and before != after
                            and rows[0]["title"] == rows[1]["title"] and rows[0]["app_id"] == rows[1]["app_id"]
                            and {r["id"]: r["pid"] for r in rows} == {before: first.pid, after: second.pid}
                            and [r["id"] for r in rows if r["is_focused"]] == [after],
                            "unexpected focus or identity")
                    # The independent focus change is visible in the compositor
                    # and both apps. An old target must never follow the focus.
                    for app, active in ((first, 0), (second, 1)):
                        app.stdin.write(b"status\n")
                        app.stdin.flush()
                        require(app.stdout.readline() == f"STATUS 0 0 0 {active}\n".encode(),
                                "unconfirmed focus change")
                    original.request("invoke_element", target, error="stale_target")
                    original.stop(close=False)
                    for key, value in [("WAYLAND_DISPLAY", "wayland-1"), ("WAYLAND_SOCKET", "9"),
                                       ("XDG_SESSION_TYPE", "wayland")]:
                        print(f"Checking mixed environment with {key}", flush=True)
                        refusal(second, {"DISPLAY": ":38", key: value})
                    require(not compositor.inventory("Casts"), "unexpected cast")
            remaining, = compositor.inventory("Windows")
            require(remaining["id"] == before and remaining["pid"] == first.pid, "lost window binding")
        require(not select.select([trap], [], [], 0)[0], "unexpected X11 connection")
    require(not compositor.inventory("Windows") and not compositor.inventory("Casts"), "unexpected end state")


if __name__ == "__main__":
    if (__file__ != "/fixture/wayland.py" or os.environ.get("XDG_RUNTIME_DIR") != "/tmp/runtime"
            or os.environ.get("WAYLAND_DISPLAY") != "wayland-1" or "DISPLAY" in os.environ
            or os.environ.get("GDK_BACKEND") != "wayland" or not Path("/registry").is_file()
            or len(sys.argv) != 2 or not sys.argv[1].isdecimal() or int(sys.argv[1]) <= 1):
        raise SystemExit(2)
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(login.stdout.readline() == b"ready\n", "login fixture unavailable")
        server = Compositor(int(sys.argv[1]))
        with server.request("EventStream") as events:
            exercise(server, events)
    print("PASS two matching GTK identities, distinct windows, 4 image refusals, 1 stale action, 0 X connections, 0 effects")
