"""Only the two-button GTK child in our fresh private X server."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from driver import HERE, child, MODE, until
from qualify_computer_actions import Session, change, line
from qualify_computer_buttons import drive, observe

GUARD = ("cover-before", "cover", "cover-back", "focus-back", "move", "move-back", "resize")
LOGIN = ("locked", "locksignal", "seat", "seatsignal", "remote", "otherdisplay", "wayland")


DELAYED = ("capture-rename", "capture-focus", "click-rename", "click-focus", "handoff-lock")


def delayed(client, app, case, areas):
    stage, event = case.split("-")
    if stage == "click":
        ref = observe(client, 400, 224, 1, areas)
        request = {"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}
    else:
        request = {"observe": client.window}
    if stage == "handoff":
        # The image has been acquired but must not reach the caller.
        MODE.write_text("after-19-locked")
        client.call(request, error=True)
        require(MODE.read_text() == "locked", "missing handoff withdrawal")
    else:
        # Hold the final login reply, wait for confirmation of the real GTK
        # mutation, then let delivery continue. No timing guesses or retries.
        marker = Path("/tmp/queried")
        marker.unlink(missing_ok=True)
        MODE.write_text(f"after-{8 if stage == 'click' else 11}-hold")
        with ThreadPoolExecutor(max_workers=1) as thread:
            response = thread.submit(client.call, request, error=True)
            try:
                until(marker.exists)
                change(app, event)
            finally:
                MODE.write_text("normal")
            response.result(timeout=5)
    client.stop(close=False)
    return 0


def refused(client, xid, case, areas):
    if case != "cover-before":
        ref = observe(client, 400, 224, 1, areas)
        request = {"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}
    else:
        request = {"observe": client.window}
    if case in GUARD:
        with child(["/guard", xid, case.removesuffix("-before")]) as guard:
            require(line(guard) == "CHANGED", "guard failed to establish X11 state")
            client.call(request, error=True)
            client.stop(close=False)
            guard.stdin.write(b"finish\n")
            guard.stdin.flush()
            require(line(guard) == "GUARD 0" and guard.wait(timeout=5) == 0
                    and not guard.stdout.read(1), "unintended guard event")
    else:
        require(case in LOGIN, "unknown negative case")
        MODE.write_text(case)
        client.call(request, error=True)
        client.stop(close=False)
    return 0


def race(client, login, case, areas):
    if case == "capture-lock":
        request = {"observe": client.window}
        checkpoint = 10
    else:
        ref = observe(client, 400, 224, 1, areas)
        request = {"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}
        checkpoint = 7
    # Interrupt the final synchronous X round trip. The fixture must
    # acknowledge the transition and the independent client counts reads.
    MODE.write_text(f"after-{checkpoint}-pause")
    client.call(request, error=True)
    require(line(login) == "LOCKED" and line(login) == "RESUMED" and MODE.read_text() == "locked",
            "did not reproduce the late lock")
    client.stop(close=False)
    return 0


def run(login, case, scale=1):
    MODE.write_text("normal")
    with child(["/actions-app", "--isolated-buttons"], os.environ | {"GDK_SCALE": str(scale)}) as app:
        ids = subprocess.check_output(
            ["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid)],
            timeout=5, text=True).splitlines()
        require(len(ids) == 1 and ids[0].isdigit(), "ambiguous fixture window")
        subprocess.run(["xdotool", "windowfocus", ids[0]], check=True, timeout=5)
        require(line(app) == f"READY {app.pid} 400 224 {scale}", "wrong isolated window")
        env = {name: os.environ[name] for name in ("DBUS_SESSION_BUS_ADDRESS", "DISPLAY")}
        env["XDG_SESSION_TYPE"] = "x11"
        with child(["/reads", "--private-count"]) as counter:
            require(line(counter) == "READY", "missing request counter")
            with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as helper:
                client = Session(helper, require_visual=True)
                areas = [tuple(n*scale for n in (4, y+4, 396, y+108)) for y in (0, 112)]
                if case in GUARD + LOGIN:
                    count = refused(client, ids[0], case, areas)
                elif case in DELAYED:
                    count = delayed(client, app, case, areas)
                elif case in ("capture-lock", "click-lock"):
                    count = race(client, login, case, areas)
                else:
                    count = drive(client, app, case, 400*scale, 224*scale, scale, areas)
            counter.stdin.write(b"finish\n")
            counter.stdin.flush()
            reads = len(client.observations) + int(case == "handoff-lock")
            require(line(counter) == f"READS {reads}" and counter.wait(timeout=5) == 0
                    and not counter.stdout.read(1), "unexpected X11 GetImage count")
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(line(app) == f"READBACK {count} 0 0" and app.wait(timeout=5) == 0
                and not app.stdout.read(1), "independent counters differ")
        print(f"PASS {case} scale={scale} observations={len(client.observations)} GetImage={reads} clicks={count} guard=0")


if __name__ == "__main__":
    if (__file__ != "/fixture/buttons.py" or not Path("/helper").is_file()
            or os.environ.get("DISPLAY") != ":37" or os.environ.get("GDK_BACKEND") != "x11"):
        raise SystemExit("requires the isolated X11 launcher")
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(login.stdout.readline() == b"ready\n", "missing private login")
        for case in ["deny", "click", "margin", "unsupported", "stale", "relist", "duplicate",
                     "rename", "disable", "focus", "secure-before", "secure", *GUARD, *LOGIN,
                     "capture-lock", "click-lock", *DELAYED, "lost"]:
            print("Checking", case)
            run(login, case)
        run(login, "click", 2)
