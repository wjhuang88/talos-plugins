"""Only inside a new diskless QEMU guest. Use real logind and private GTK children."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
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


def guest(platform):
    require(platform in ("x11", "wayland") and os.getuid() == os.geteuid() == 1000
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
            and "talos.test=seat-" + platform in Path("/proc/cmdline").read_text().split(),
            "expected private QEMU fixture")
    expected = (":37", None) if platform == "x11" else (None, "wayland-1")
    require((os.environ.get("DISPLAY"), os.environ.get("WAYLAND_DISPLAY")) == expected,
            "unexpected display")
    paths = [Path(p) for p in ("/helper", "/actions-app", "/reads", "/fixture/hash")]
    for path in paths:
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022,
                "expected a root-owned test file")
    require(paths[-1].read_text().splitlines() ==
            [sha256(path.read_bytes()).hexdigest() for path in paths[:-1]], "wrong local build")
    validate(platform)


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


def visual(event, click):
    with target("x11", True) as app, child(["/reads", "--private-count"]) as reads:
        require(line(reads) == "READY", "missing independent observer")
        env = {k: os.environ[k] for k in ("DISPLAY", "DBUS_SESSION_BUS_ADDRESS")}
        with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as process:
            client = Session(process, buttons=True)
            membership(app, process)
            operation = {"observe": client.window}
            if click:
                obs = observe(client, 400, 224, 1, [(4, 4, 396, 108), (4, 116, 396, 220)])
                operation = {"click": {"target": {"pixel": {"observation": obs, "x": 200, "y": 56}}}}
            with withdrawn(event):
                client.call(operation, error="stale_target")
                client.stop(close=False)
        reads.stdin.write(b"finish\n")
        reads.stdin.flush()
        require(line(reads) == f"READS {int(click)}" and reads.wait(timeout=3) == 0
                and not reads.stdout.read(1), "unexpected GetImage count")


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


def compositor_lock():
    # Never unlock or send anything to the locker. The independent guest
    # controller powers down this one-time VM at the terminal receipt.
    with target("wayland", False) as app, session(app) as invoke, session(app) as edit:
        def focused():
            app.stdin.write(b"status\n")
            app.stdin.flush()
            state = line(app)
            require(state in ("STATUS 0 0 0 0", "STATUS 0 0 0 1"), "unexpected GTK state")
            return state.endswith(" 1")

        invoke.select()
        edit.select()
        button = invoke.observe()[0]
        field = edit.observe()[2]
        membership(app, invoke.process)
        membership(app, edit.process)
        require(focused(), "expected foreground")
        r, w = os.pipe()
        with os.fdopen(r, "rb", buffering=0) as ready:
            with os.fdopen(w, "wb", buffering=0):
                locker = subprocess.Popen(
                    ["/usr/bin/swaylock", "--color", "000000", "--ready-fd", str(w)],
                    pass_fds=[w], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)
            require(select.select([ready], [], [], 5)[0] == [ready] and ready.read(1) == b"\n",
                    "no compositor lock")
        until(lambda: not focused())
        require(locker.poll() is None, "lock exited")
        locked = property_value("LockedHint")
        require(locked in ("yes", "no"), "invalid lock hint")
        invoke.request("invoke_element", button, error="stale_target")
        invoke.stop(close=False)
        edit.request("set_value", dict(target=field, value="目标✓"), error="stale_target")
        edit.stop(close=False)
    require(locker.poll() is None, "lock lost")
    print(f"PASS wayland compositor lock LockedHint={locked} stale=2 effects=0")


def run(platform):
    guest(platform)
    if platform == "x11":
        buttons.run(None, "deny")
        buttons.run(None, "click")
    native("success")
    for event in ("hint", "hint-back", "seat", "seat-back"):
        for op in ("invoke", "edit", "observe", "click"):
            validate(platform)
            if op in ("observe", "click"):
                if platform != "x11":
                    continue
                visual(event, op == "click")
            else:
                semantic(platform, event, op == "invoke")
            validate(platform)
            print(f"PASS {platform} {event} {op} stale_target effects=0")
    native("success")
    if platform == "x11":
        buttons.run(None, "lost")
        buttons.run(None, "click", 2)
    else:
        compositor_lock()
    print(f"PASS seat {platform}", flush=True)
    with Path("/home/fixture/result").open("x") as result:
        result.write("TEST_PASS\n")
    time.sleep(30)
    raise SystemExit("expected guest shutdown")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--approve-isolated-seat":
        raise SystemExit(2)
    run(sys.argv[2])
