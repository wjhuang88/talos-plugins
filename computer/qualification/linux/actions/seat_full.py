"""Extended visual qualification, restricted to the same empty diskless guest as seat.py."""
from contextlib import ExitStack, contextmanager, nullcontext
import os
from pathlib import Path
import subprocess
import sys
import time

from check_computer_session import require
from driver import child
from full import exercise
from qualify_computer_actions import Session, line
from qualify_computer_buttons import observe
from seat import before_expiry, guest, lock, membership, output, read_count, validate, withdrawn

OPERATIONS = ("observe", "click", "scroll", "type_text", "press_key")
EMPTY = "0 0 0 0 5 0 0 0"


@contextmanager
def application(platform, *, plain=False):
    with child(["/visual-app", "--plain" if plain else "--isolated"]) as app:
        if platform == "x11":
            xid = output("xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid))
            require(xid.isdecimal(), "ambiguous fixture window")
            output("xdotool", "windowfocus", xid)
        require(line(app) == f"READY {app.pid} 400 224 1", "unexpected GTK window")
        yield app


def finish(app, expected):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    require(line(app) == "READBACK " + expected and app.wait(timeout=3) == 0 and not app.stdout.read(1),
            "unexpected application effect")


@contextmanager
def client(app, platform):
    fields = ("DISPLAY",) if platform == "x11" else ("WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "SWAYSOCK")
    env = {k: os.environ[k] for k in ("DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_TYPE", *fields)}
    with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as process:
        membership(app, process)
        yield Session(process, require_visual=True)


def operation(conn, name):
    require(name in OPERATIONS, "unknown gesture")
    if name == "observe":
        return {"observe": conn.window}
    obs = observe(conn, 400, 224, 1, [(4, 4, 396, 52), (4, 60, 396, 108), (4, 116, 396, 164)])
    if name == "press_key":
        return {name: dict(observation=obs, key="enter")}
    if name == "type_text":
        return {name: dict(observation=obs, text="中文🦀")}
    if name == "scroll":
        return {name: dict(target={"pixel": dict(observation=obs, x=200, y=120)}, horizontal=2, vertical=0)}
    return {name: {"target": {"pixel": dict(observation=obs, x=200, y=28)}}}


@before_expiry()
def deny(platform, event):
    # Each pipe holds its own pending action. No call can target another
    # pipe's observation. Check the same pristine application at the end.
    with application(platform) as app, ExitStack() as stack:
        if platform == "x11":
            # XRecordFutureClients must include the retained connections.
            # Cover all four preparations through teardown of every helper.
            stack.enter_context(read_count(4))
        pending = []
        for name in OPERATIONS:
            conn = stack.enter_context(client(app, platform))
            pending.append((conn, operation(conn, name)))
        if event == "lock":
            locker = lock(app, platform)
        with nullcontext() if event == "lock" else withdrawn(event):
            for conn, command in pending:
                conn.call(command, error="stale_target")
                conn.stop(close=False)
        finish(app, EMPTY)
        if event == "lock":
            require(locker.poll() is None, "lock lost")


def qualify(case):
    require(__file__ == "/fixture/seat_full.py", "requires the isolated guest launcher")
    platform = guest(case, full=True)
    if case.endswith("-exit"):
        with application(platform) as app, client(app, platform) as conn:
            operation(conn, "press_key")
            membership(app, conn.child)
            app.stdin.write(b"status\n")
            app.stdin.flush()
            require(line(app) == "STATUS 0 0 0 1", "unexpected effect before exit")
            validate(platform)
            Path("/home/fixture/observed").touch(exist_ok=False)
            time.sleep(30)
            raise SystemExit("guest session was not terminated")
    for test in ("all", "insert", "plain", "ignore", "divert", "lost"):
        validate(platform)
        with application(platform, plain=test == "plain") as app, client(app, platform) as conn:
            expected = exercise(app, conn, test, 1)
            finish(app, expected)
        print(f"PASS seat {platform} {test} guard=0")
    for event in ("hint", "hint-back", "seat", "seat-back", "lock"):
        validate(platform)
        deny(platform, event)
        if event != "lock":
            validate(platform)
        print(f"PASS seat {platform} {event} stale=5 effects=0")
    print(f"PASS seat {case}", flush=True)
    Path("/home/fixture/passed").touch(exist_ok=False)
    time.sleep(30)
    raise SystemExit("expected guest shutdown")


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1:3] != ["--approve-isolated-seat", "--approve-local-actions"]:
        raise SystemExit(2)
    qualify(sys.argv[3])
