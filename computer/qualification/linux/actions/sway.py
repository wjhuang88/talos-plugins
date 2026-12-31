"""Local builds only on a new, empty Sway in a private PID and network namespace."""
from contextlib import contextmanager
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from driver import HERE, MODE, child, until
from qualify_computer_actions import Session, change, line
from qualify_computer_buttons import drive, observe
from wayland import Sway
from sway_race import captures, race

AREAS = [(4, 4, 396, 108), (4, 116, 396, 220)]


def generation(server, key):
    row, = server.windows()
    require(row["id"] == key and row["visible"] and row["is_focused"], "unexpected toplevel change")
    return row["scene"]


@contextmanager
def obstruction(app, kind):
    if kind == "layer":
        with child(["/layer", "--isolated"]) as guard:
            require(line(guard) == "LAYER", "non-grabbing overlay missing")
            yield
    else:
        change(app, "popup")
        yield
        change(app, "dismiss")


def obscure(server, app, client, key, case):
    kind, when = case.split("-")
    previous = generation(server, key)
    require(type(previous) is int and previous > 0, "missing initial compositor proof")
    if when != "before":
        ref = observe(client, 400, 224, 1, AREAS)
        click = {"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}
    with obstruction(app, kind):
        until(lambda: generation(server, key) is None)
        if when != "return":
            client.call({"observe": client.window} if when == "before" else click, error=True)
    until(lambda: generation(server, key) is not None)
    require(generation(server, key) > previous, "surface transition was lost")
    if when == "return":
        client.call(click, error=True)
    client.stop(close=False)
    return 0


def run(server, env, case, login):
    require(not server.windows(), "expected empty private compositor")
    MODE.write_text("normal")
    with child(["/actions-app", "--isolated-buttons"]) as app:
        require(line(app) == f"READY {app.pid} 400 224 1", "unexpected geometry")
        key = server.opened(app.pid)
        with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as helper:
            client = Session(helper, require_visual=True)
            if case == "stock":
                require(generation(server, key) is None, "expected unmodified Sway")
                client.call({"observe": client.window}, error=True)
                client.stop(close=False)
                count = 0
            elif case.startswith(("capture-", "write-", "handoff-")):
                count = race(server, app, client, login, case, AREAS)
            elif case.startswith(("popup-", "layer-")):
                count = obscure(server, app, client, key, case)
            elif case == "lock":
                MODE.write_text("locked")
                client.call({"observe": client.window}, error=True)
                client.stop(close=False)
                count = 0
            elif case in {"overlap", "return"}:
                if case == "return":
                    ref = observe(client, 400, 224, 1, AREAS)
                with child(["/actions-app", "--isolated-guard"]) as guard:
                    require(line(guard) == f"READY {guard.pid} 400 224 1", "missing neighbor")
                    rival = server.opened(guard.pid)
                    if case == "overlap":
                        client.call({"observe": client.window}, error=True)
                    guard.stdin.write(b"finish\n")
                    guard.stdin.flush()
                    require(line(guard) == "READBACK 0 0 0" and guard.wait(timeout=5) == 0, "guard effect")
                server.closed(rival)
                if case == "return":
                    require(server.opened(app.pid) == key, "lost original window")
                    client.call({"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}, error=True)
                client.stop(close=False)
                count = 0
            else:
                count = drive(client, app, case, 400, 224, 1, AREAS)
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(line(app) == f"READBACK {count} 0 0" and app.wait(timeout=5) == 0
                and not app.stdout.read(1), "unexpected action")
        server.closed(key)
        print(f"PASS Sway {case} images={len(client.observations)} clicks={count} guard=0")


if __name__ == "__main__":
    if (__file__ != "/fixture/sway.py" or not Path("/helper").is_file()
            or os.environ.get("XDG_RUNTIME_DIR") != "/tmp/runtime" or "DISPLAY" in os.environ
            or os.environ.get("WAYLAND_DISPLAY") != "wayland-1" or os.environ.get("GDK_BACKEND") != "wayland"
            or len(sys.argv) != 3 or sys.argv[2] not in ("stock", "sway")
            or not sys.argv[1].isdecimal() or int(sys.argv[1]) <= 1):
        raise SystemExit("requires the isolated Sway launcher")
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(line(login) == "ready", "missing private login")
        server = Sway(int(sys.argv[1]))
        env = {k: os.environ[k] for k in ("DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_TYPE",
                                          "XDG_RUNTIME_DIR", "WAYLAND_DISPLAY")}
        env["SWAYSOCK"] = str(server.path)
        if sys.argv[2] == "stock":
            run(server, env, "stock", login)
            raise SystemExit(0)
        require(captures(server) == 0, "unexpected initial capture")
        run(server, env, "click", login)
        require(captures(server) == 1, "wrong positive capture count")
        for case in ("handoff-native", "capture-native", "write-native",
                     "capture-lock", "write-lock", "handoff-lock", "capture-popup", "write-popup",
                     "handoff-popup", "layer-before", "layer-after", "layer-return",
                     "popup-before", "popup-after", "popup-return", "deny", "margin", "stale", "relist", "duplicate", "rename",
                     "disable", "focus", "secure-before", "secure", "lock", "overlap", "return", "lost"):
            print("Checking", case)
            run(server, env, case, login)
        from full import suite
        suite(server)
