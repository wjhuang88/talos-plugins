"""Only inside a new diskless QEMU guest. Use real logind and private GTK children."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import re
import select
import stat
import subprocess
import sys
import time

from check_computer_session import require
from driver import child, native, session, until
from qualify_computer_actions import Session, line
from qualify_computer_buttons import observe
import buttons


def output(*args):
    return subprocess.check_output(args, text=True, timeout=3, stderr=subprocess.DEVNULL).strip()


def property_value(prop):
    return output("loginctl", "show-session", os.environ["XDG_SESSION_ID"], "-p", prop, "--value")


def validate(platform):
    for prop, value in {
        "Type": platform, "Class": "user", "User": "1000", "Remote": "no", "Active": "yes",
        "State": "active", "Seat": "seat0", "VTNr": "1", "LockedHint": "no",
        "Display": ":37" if platform == "x11" else "",
    }.items():
        require(property_value(prop) == value, "unexpected login state")


def guest(case, *, full=False):
    cases = ("x11", "wayland", "x11-buttons", "x11-exit", "wayland-exit")
    extended = ("x11-full", "wayland-full", "x11-full-exit", "wayland-full-exit")
    require(case in (extended if full else cases), "unknown seat case")
    platform = case.split("-")[0]
    require(os.getuid() == os.geteuid() == 1000
            and __file__ == "/fixture/seat.py" and os.environ.get("HOME") == "/home/fixture"
            and os.environ.get("GDK_BACKEND") == platform and os.environ.get("GTK_A11Y") == "atspi"
            and os.environ.get("XDG_SESSION_TYPE") == platform
            and os.environ.get("XDG_RUNTIME_DIR") == "/run/user/1000"
            and "DBUS_SYSTEM_BUS_ADDRESS" not in os.environ and "WAYLAND_SOCKET" not in os.environ
            and Path("/etc/hostname").read_text().strip() == "fixture"
            and Path("/sys/class/dmi/id/sys_vendor").read_text().strip() == "QEMU"
            and Path("/sys/class/tty/tty0/active").read_text().strip() == "tty1"
            and {dev.name for dev in Path("/sys/class/net").iterdir()} == {"lo"}
            and not list(Path("/sys/class/block").iterdir())
            and [arg for arg in Path("/proc/cmdline").read_text().split()
                 if arg.startswith("talos.test=")] == ["talos.test=seat-" + case],
            "expected private QEMU fixture")
    require(os.environ.get("XDG_SESSION_ID", "").isalnum()
            and os.environ.get("DBUS_SESSION_BUS_ADDRESS", "").startswith("unix:")
            and ";" not in os.environ["DBUS_SESSION_BUS_ADDRESS"],
            "expected one local bus")
    expected = (":37", None) if platform == "x11" else (None, "wayland-1")
    require((os.environ.get("DISPLAY"), os.environ.get("WAYLAND_DISPLAY")) == expected,
            "unexpected display")
    binaries = [Path(p) for p in ("/helper", "/actions-app", "/reads")]
    inputs = [Path(__file__), Path("/fixture/hash")]
    if full:
        binaries.append(Path("/visual-app"))
        inputs.extend([Path("/fixture/seat_full.py"), Path("/fixture/full.py")])
        require("XAUTHORITY" not in os.environ, "unexpected display authority")
        if platform == "wayland":
            binaries.append(Path("/usr/bin/sway"))
            require(re.fullmatch(r"/run/user/1000/sway-ipc\.1000\.[1-9][0-9]*\.sock",
                                 os.environ.get("SWAYSOCK", "")), "wrong private Sway path")
        else:
            require("SWAYSOCK" not in os.environ, "mixed display")
    for path in binaries + inputs:
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
                "expected a root-owned test file")
    require(Path("/fixture/hash").read_text().splitlines() ==
            [sha256(path.read_bytes()).hexdigest() for path in binaries], "wrong local build")
    validate(platform)
    return platform


def hint(locked):
    output("busctl", "--system", "call", "org.freedesktop.login1",
           "/org/freedesktop/login1/session/self", "org.freedesktop.login1.Session",
           "SetLockedHint", "b", "true" if locked else "false")
    until(lambda: property_value("LockedHint") == ("yes" if locked else "no"))


def terminal(number):
    # A fixed marker for the independent guest controller. No privileges,
    # terminal ioctls or support for requesting an arbitrary console.
    require(number in (1, 2), "unexpected terminal")
    marker = Path("/home/fixture") / f"vt{number}"
    marker.touch(exist_ok=False)
    until(lambda: not marker.exists()
          and Path("/sys/class/tty/tty0/active").read_text().strip() == f"tty{number}"
          and property_value("Active") == ("yes" if number == 1 else "no"))


@contextmanager
def withdrawn(event):
    require(event in ("hint", "hint-back", "seat", "seat-back"), "unknown withdrawal")
    if event.startswith("hint"):
        hint(True)
        restore, argument = hint, False
    else:
        terminal(2)
        restore, argument = terminal, 1
    returned = event.endswith("-back")
    if returned:
        restore(argument)
    try:
        yield
    finally:
        if not returned:
            restore(argument)


@contextmanager
def before_expiry():
    # Include application startup, acquiring references, withdrawal and
    # final counters. A timeout cannot qualify as an explicit revocation.
    start = time.monotonic()
    yield
    require(0 <= time.monotonic() - start < 10, "insufficient timing evidence")


@contextmanager
def target(platform, visual):
    mode = "--isolated-buttons" if visual else "--isolated"
    with child(["/actions-app", mode], stderr=subprocess.DEVNULL) as app:
        if platform == "x11":
            # The new Xvfb has no window manager. Focus only our own child.
            xid = output("xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid))
            require(xid.isdecimal(), "ambiguous test window")
            output("xdotool", "windowfocus", xid)
        expected = f"READY {app.pid}" + (" 400 224 1" if visual else "")
        require(line(app) == expected, "window unavailable")
        yield app
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(line(app) == "READBACK 0 0 0" and app.wait(timeout=3) == 0 and not app.stdout.read(1),
                "unexpected application effect")


def membership(app, helper):
    for proc in (app, helper):
        scope = f"session-{os.environ['XDG_SESSION_ID']}.scope"
        groups = Path(f"/proc/{proc.pid}/cgroup").read_text().splitlines()
        require(proc.poll() is None and any(g.startswith("0::") and scope in g.split("/") for g in groups),
                "wrong session scope")


@contextmanager
def read_count(expected):
    with child(["/reads", "--private-count"]) as reads:
        require(line(reads) == "READY", "missing independent observer")
        yield
        reads.stdin.write(b"finish\n")
        reads.stdin.flush()
        require(line(reads) == f"READS {expected}" and reads.wait(timeout=3) == 0
                and not reads.stdout.read(1), "unexpected GetImage count")


@contextmanager
def visual_client(app):
    env = {k: os.environ[k] for k in ("DISPLAY", "DBUS_SESSION_BUS_ADDRESS","XDG_SESSION_TYPE")}
    with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as process:
        client = Session(process, require_visual=True)
        membership(app, process)
        yield client


def pixel(client):
    obs = observe(client, 400, 224, 1, [(4, 4, 396, 108), (4, 116, 396, 220)])
    return {"click": {"target": {"pixel": {"observation": obs, "x": 200, "y": 56}}}}


@before_expiry()
def visual(event, click):
    with target("x11", True) as app, read_count(int(click)), visual_client(app) as client:
        operation = pixel(client) if click else {"observe": client.window}
        with withdrawn(event):
            client.call(operation, error="stale_target")
            client.stop(close=False)


@before_expiry()
def semantic(platform, event, invoke):
    with target(platform, False) as app, session(app) as client:
        client.select()
        button, _, field = client.observe()
        membership(app, client.process)
        with withdrawn(event):
            if invoke:
                client.request("invoke_element", button, error="stale_target")
            else:
                client.request("set_value", dict(target=field, value="目标✓"), error="stale_target")
            client.stop(close=False)


def lock(app, platform):
    # Never unlock or send anything to the locker. The independent guest
    # controller powers down this one-time VM at the terminal receipt.
    def focused():
        app.stdin.write(b"status\n")
        app.stdin.flush()
        state = line(app)
        require(state in ("STATUS 0 0 0 0", "STATUS 0 0 0 1"), "unexpected GTK state")
        return state.endswith(" 1")

    require(focused(), "expected foreground")
    r, w = os.pipe()
    with os.fdopen(r, "rb", buffering=0) as ready:
        with os.fdopen(w, "wb", buffering=0):
            if platform == "wayland":
                cmd = ["/usr/bin/swaylock", "--color", "000000", "--ready-fd", str(w)]
                env, ack = {"XDG_RUNTIME_DIR": "/run/user/1000", "WAYLAND_DISPLAY": "wayland-1"}, b"\n"
            else:
                cmd = ["/usr/bin/i3lock", "--nofork", "--color", "000000"]
                env, ack = {"DISPLAY": ":37", "XSS_SLEEP_LOCK_FD": str(w)}, b""
            locker = subprocess.Popen(cmd, env=env, pass_fds=[w], stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        require(select.select([ready], [], [], 5)[0] == [ready] and ready.read(1) == ack,
                "missing locker confirmation")
    until(lambda: not focused())
    require(locker.poll() is None, "lock exited")
    locked = property_value("LockedHint")
    require(locked in ("yes", "no"), "invalid lock hint")
    print(f"LOCKED {platform} GTK inactive LockedHint={locked}")
    return locker


@before_expiry()
def locked_buttons():
    with (target("x11", True) as app, read_count(1),
          visual_client(app) as view, visual_client(app) as click):
        op = pixel(click)
        locker = lock(app, "x11")
        view.call({"observe": view.window}, error="stale_target")
        view.stop(close=False)
        click.call(op, error="stale_target")
        click.stop(close=False)
    require(locker.poll() is None, "lock lost")
    return "PASS x11 image lock stale=2 GetImage=1 effects=0"


@before_expiry()
def locked_controls(platform):
    with target(platform, False) as app, session(app) as invoke, session(app) as edit:
        invoke.select()
        edit.select()
        button = invoke.observe()[0]
        field = edit.observe()[2]
        membership(app, invoke.process)
        membership(app, edit.process)
        locker = lock(app, platform)
        invoke.request("invoke_element", button, error="stale_target")
        invoke.stop(close=False)
        edit.request("set_value", dict(target=field, value="目标✓"), error="stale_target")
        edit.stop(close=False)
    require(locker.poll() is None, "lock lost")
    return f"PASS {platform} semantic lock stale=2 effects=0"


def transitions(platform):
    if platform == "x11":
        buttons.run(None, "deny")
        buttons.run(None, "click")
    native("success")
    ops = ("invoke", "edit", "observe", "click") if platform == "x11" else ("invoke", "edit")
    for event in ("hint", "hint-back", "seat", "seat-back"):
        for op in ops:
            validate(platform)
            if op in ("observe", "click"):
                visual(event, op == "click")
            else:
                semantic(platform, event, op == "invoke")
            validate(platform)
            print(f"PASS {platform} {event} {op} stale_target effects=0")
    native("success")
    if platform == "x11":
        buttons.run(None, "lost")
        buttons.run(None, "click", 2)
    validate(platform)
    print(locked_controls(platform))


def wait_for_exit(platform):
    # Keep the two processes, their private pipes and an unused semantic
    # observation live. Only the external guest controller can report exit.
    with target(platform, False) as app, session(app) as client:
        client.select()
        client.observe()
        membership(app, client.process)
        app.stdin.write(b"status\n")
        app.stdin.flush()
        require(line(app) == "STATUS 0 0 0 1", "unexpected effect before exit")
        validate(platform)
        Path("/home/fixture/observed").touch(exist_ok=False)
        time.sleep(30)
        raise SystemExit("guest session was not terminated")


def run(case):
    platform = guest(case)
    if case.endswith("-exit"):
        wait_for_exit(platform)
        raise SystemExit("unexpected return from exit check")
    if case == "x11-buttons":
        print(locked_buttons())
    else:
        transitions(platform)
    print(f"PASS seat {case}", flush=True)
    Path("/home/fixture/passed").touch(exist_ok=False)
    time.sleep(30)
    raise SystemExit("expected guest shutdown")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--approve-isolated-seat":
        raise SystemExit(2)
    run(sys.argv[2])
