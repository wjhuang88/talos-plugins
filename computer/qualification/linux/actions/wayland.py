"""Private niri or Sway only. Match the new GTK processes without trusting titles.
No cast request, portal selection, pointer or keyboard commands.
"""
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import select
import socket
import struct
import subprocess
import sys

from check_computer_session import require
from driver import HERE, Session, child, session as semantic_session, until


def decode(data):
    def fields(items):
        data = dict(items)
        require(len(data) == len(items), "duplicate field")
        return data

    def number(raw):
        value = float(raw)
        require(math.isfinite(value), "invalid compositor number")
        return value

    return json.loads(data.decode(), object_pairs_hook=fields, parse_float=number, parse_constant=number)


def record(reader):
    data = reader.readline(65537)
    require(len(data) <= 65536 and data.endswith(b"\n"), "incomplete record")
    return decode(data)


@contextmanager
def connect(path, pid):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(4)
        sock.connect(str(path))
        peer = struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        require(peer[:2] == (pid, os.getuid()), "unexpected compositor")
        yield sock


def valid_handle(value):
    return (type(value) is str and 1 <= len(value) <= 32
            and all("!" <= c <= "~" for c in value))


class Sway:
    def __init__(self, pid):
        self.pid = pid
        self.path = Path(f"/tmp/runtime/sway-ipc.{os.getuid()}.{pid}.sock")
        until(self.path.is_socket)

    def windows(self):
        # GET_TREE only. Do not send an IPC command or switch focus.
        with connect(self.path, self.pid) as sock, sock.makefile("rb") as reader:
            sock.sendall(struct.pack("=6sII", b"i3-ipc", 0, 4))
            magic, size, kind = struct.unpack("=6sII", reader.read(14))
            require(magic == b"i3-ipc" and kind == 4 and 0 < size <= 65536, "unexpected tree")
            raw = reader.read(size)
            require(len(raw) == size, "short tree")
        pending = [decode(raw)]
        windows = []
        while pending:
            node = pending.pop()
            pending.extend(node["nodes"])
            pending.extend(node["floating_nodes"])
            if node.get("pid") is not None:
                require(node["shell"] == "xdg_shell", "unexpected surface type")
                windows.append(dict(id=node["id"], pid=node["pid"], title=node["name"],
                                    app_id=node["app_id"], is_focused=node["focused"],
                                    handle=node.get("foreign_toplevel_identifier"),
                                    scene=node.get("talos_scene_v2"),
                                    rect=node.get("rect"), content=node.get("window_rect"),
                                    visible=node.get("visible")))
        return windows

    def opened(self, pid):
        row, = (w for w in self.windows() if w["pid"] == pid)
        return row["id"]

    def closed(self, key):
        until(lambda: all(w["id"] != key for w in self.windows()))


class Niri:
    def __init__(self, pid):
        self.pid = pid
        runtime = Path("/tmp/runtime")
        until(lambda: any(runtime.glob("niri*.sock")))
        self.path, = runtime.glob("niri*.sock")

    @contextmanager
    def request(self, name):
        require(name in ("EventStream", "Windows", "Casts"), "read-only queries only")
        with connect(self.path, self.pid) as sock:
            sock.sendall(json.dumps(name).encode() + b"\n")
            with sock.makefile("rb") as stream:
                yield stream

    def windows(self):
        with self.request("Casts") as stream:
            require(record(stream)["Ok"]["Casts"] == [], "unexpected cast")
        with self.request("Windows") as stream:
            rows = record(stream)["Ok"]["Windows"]
            require(type(rows) is list, "expected inventory")
            return rows

    def event(self, name, matches):
        for _ in range(100):
            msg = record(self.events)
            if name in msg and matches(msg[name]):
                return msg[name]
        raise ValueError("missing compositor event")

    def opened(self, pid):
        opened = self.event("WindowOpenedOrChanged", lambda v: v["window"]["pid"] == pid)
        return opened["window"]["id"]

    def closed(self, key):
        self.event("WindowClosed", lambda v: v["id"] == key)


@contextmanager
def window(compositor):
    with child(["/actions-app", "--isolated"], stderr=subprocess.DEVNULL) as app:
        require(app.stdout.readline() == f"READY {app.pid}\n".encode(), "missing app")
        key = compositor.opened(app.pid)
        require(type(key) is int and key >= 0, "invalid window identity")
        yield app, key
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(app.stdout.readline() == b"READBACK 0 0 0\n" and app.wait(timeout=3) == 0
                and not app.stdout.read(1), "unexpected application effects")
        compositor.closed(key)


def refusal(app, variables):
    env = {"DBUS_SESSION_BUS_ADDRESS": os.environ["DBUS_SESSION_BUS_ADDRESS"], **variables}
    with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.DEVNULL) as process:
        session = Session(process)  # Requires exactly the seven semantic operations.
        session.select()
        session.observe()
        session.request("observe", session.window, error="unsupported")
        session.stop(close=False)  # Includes EOF, so an attachment fails the run.


def exercise(compositor):
    require(not compositor.windows(),
            "expected an empty private compositor")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as trap:
        # A connection remains queued even if the helper immediately closes it.
        trap.bind("/tmp/.X11-unix/X38")
        trap.listen(8)
        with window(compositor) as (first, before):
            refusal(first, {})
            with semantic_session(first) as original:
                original.select()
                target = original.observe()[0]
                with window(compositor) as (second, after):
                    rows = compositor.windows()
                    require(len(rows) == 2 and before != after
                            and all(type(r["id"]) is int and type(r["pid"]) is int
                                    and type(r["is_focused"]) is bool for r in rows)
                            and rows[0]["title"] == rows[1]["title"] == "Talos isolated actions"
                            and type(rows[0]["app_id"]) is str and rows[0]["app_id"].strip()
                            and rows[0]["app_id"] == rows[1]["app_id"]
                            and {r["id"]: r["pid"] for r in rows} == {before: first.pid, after: second.pid}
                            and [r["id"] for r in rows if r["is_focused"]] == [after],
                            "unexpected focus or identity")
                    if isinstance(compositor, Sway):
                        handles = {r["id"]: r["handle"] for r in rows}
                        require(all(valid_handle(h) for h in handles.values())
                                and handles[before] != handles[after], "missing separate toplevel identifiers")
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
                    require([r["id"] for r in compositor.windows() if r["is_focused"]] == [after],
                            "unexpected focus transfer")
            remaining, = compositor.windows()
            require(remaining["id"] == before and remaining["pid"] == first.pid, "lost window binding")
            if isinstance(compositor, Sway):
                require(remaining["handle"] == handles[before], "changed toplevel identifier")
        require(not select.select([trap], [], [], 0)[0], "unexpected X11 connection")
    require(not compositor.windows(), "unexpected end state")


if __name__ == "__main__":
    if (__file__ != "/fixture/wayland.py" or os.environ.get("XDG_RUNTIME_DIR") != "/tmp/runtime"
            or os.environ.get("WAYLAND_DISPLAY") != "wayland-1" or "DISPLAY" in os.environ
            or os.environ.get("GDK_BACKEND") != "wayland" or not Path("/registry").is_file()
            or len(sys.argv) != 3 or sys.argv[1] not in ("niri", "sway")
            or not sys.argv[2].isdecimal() or int(sys.argv[2]) <= 1):
        raise SystemExit(2)
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(login.stdout.readline() == b"ready\n", "login fixture unavailable")
        if sys.argv[1] == "niri":
            server = Niri(int(sys.argv[2]))
            with server.request("EventStream") as server.events:
                require(record(server.events) == {"Ok": "Handled"}, "no compositor events")
                exercise(server)
        else:
            exercise(Sway(int(sys.argv[2])))
    print("PASS matching GTK titles and app IDs, distinct windows, 4 image refusals,"
          " 1 stale action, 0 X connections to test socket, 0 effects")
