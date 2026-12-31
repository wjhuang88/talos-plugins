"""Only the two-button GTK child in our fresh private X server."""
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from driver import HERE, child, MODE
from qualify_computer_actions import Session, line
from qualify_computer_buttons import drive


def run(case, scale=1):
    MODE.write_text("normal")
    with child(["/actions-app", "--isolated-buttons"], os.environ | {"GDK_SCALE": str(scale)}) as app:
        ids = subprocess.check_output(
            ["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid)],
            timeout=5, text=True).splitlines()
        require(len(ids) == 1 and ids[0].isdigit(), "ambiguous fixture window")
        subprocess.run(["xdotool", "windowfocus", ids[0]], check=True, timeout=5)
        require(line(app) == f"READY {app.pid} 400 224 {scale}", "wrong isolated window")
        env = {name: os.environ[name] for name in ("DBUS_SESSION_BUS_ADDRESS", "DISPLAY")}
        with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as helper:
            client = Session(helper, buttons=True)
            areas = [tuple(n*scale for n in (4, y+4, 396, y+108)) for y in (0, 112)]
            count = drive(client, app, case, 400*scale, 224*scale, scale, areas)
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(line(app) == f"READBACK {count} 0 0" and app.wait(timeout=5) == 0
                and not app.stdout.read(1), "independent counters differ")
        print(f"PASS {case} scale={scale} observations={len(client.observations)} clicks={count} guard=0")


if __name__ == "__main__":
    if (__file__ != "/fixture/buttons.py" or not Path("/helper").is_file()
            or os.environ.get("DISPLAY") != ":37" or os.environ.get("GDK_BACKEND") != "x11"):
        raise SystemExit("requires the isolated X11 launcher")
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(login.stdout.readline() == b"ready\n", "missing private login")
        for case in ["deny", "click", "margin", "unsupported", "stale", "relist", "duplicate",
                     "rename", "disable", "focus", "secure-before", "secure", "lost"]:
            print("Checking", case)
            run(case)
        run("click", 2)
