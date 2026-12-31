"""Local builds only on a new, empty Sway in a private PID and network namespace."""
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from driver import HERE, MODE, child
from qualify_computer_actions import Session, line
from qualify_computer_buttons import drive, observe
from wayland import Sway

AREAS = [(4, 4, 396, 108), (4, 116, 396, 220)]


def run(server, env, case):
    require(not server.windows(), "expected empty private compositor")
    MODE.write_text("normal")
    with child(["/actions-app", "--isolated-buttons"]) as app:
        require(line(app) == f"READY {app.pid} 400 224 1", "unexpected geometry")
        key = server.opened(app.pid)
        with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as helper:
            client = Session(helper, require_visual=True)
            if case == "lock":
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
            or len(sys.argv) != 2 or not sys.argv[1].isdecimal() or int(sys.argv[1]) <= 1):
        raise SystemExit("requires the isolated Sway launcher")
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(line(login) == "ready", "missing private login")
        server = Sway(int(sys.argv[1]))
        env = {k: os.environ[k] for k in ("DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_TYPE",
                                          "XDG_RUNTIME_DIR", "WAYLAND_DISPLAY")}
        env["SWAYSOCK"] = str(server.path)
        for case in ("deny", "click", "margin", "stale", "relist", "duplicate", "rename",
                     "disable", "focus", "secure-before", "secure", "lock", "overlap", "return", "lost"):
            print("Checking", case)
            run(server, env, case)
        from full import suite
        suite(server)
