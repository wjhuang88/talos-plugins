"""Opt in to one new synthetic GTK application per case on a disposable local login."""
from contextlib import contextmanager
import os
from pathlib import Path
import platform
import re
import shlex
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
if __name__ == "__main__":
    if not sys.flags.isolated or sys.platform != "linux":
        raise SystemExit("use native Linux and Python -I")
    sys.path[:0] = [str(ROOT / "scripts"), str(HERE)]

from check_computer_session import candidate_report, digest, require
from full import application_mode, exercise
from qualify_computer_actions import Session, line
from test_computer_fixture import COMPUTER, check, check_session

# Never run the private login1 simulation, focus a window or change a login.
CASES = ("rich-protected", "rich-hidden", "tail-protected", "tail-hidden",
         "all", "sample", "insert", "plain", "masked", "click-scroll", "axis", "focus",
         "select", "selection", "move", "range", "hidden-key", "hidden-insert",
         "protected-key", "protected-insert", "private", "ignore", "divert", "lost")


def selection(args):
    if (len(args) != 4 or args[0] != "--isolated-linux-desktop" or args[1] not in ("x11", "wayland")
            or args[2:] != ["--approve-local-images", "--approve-local-actions"]):
        raise SystemExit(2)
    return args[1]


def connection(route, env, uid):
    runtime = f"/run/user/{uid}"
    require(uid > 0 and env.get("XDG_SESSION_TYPE") == route and env.get("XDG_RUNTIME_DIR") == runtime
            and env.get("DBUS_SESSION_BUS_ADDRESS") == "unix:path=" + runtime + "/bus"
            and not any(k in env for k in ("CI", "GITHUB_ACTIONS", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
                                           "SSH_CONNECTION", "SSH_TTY", "SSH_CLIENT", "WAYLAND_SOCKET",
                                           "AT_SPI_BUS_ADDRESS", "DBUS_SYSTEM_BUS_ADDRESS", "XAUTHORITY")),
            "requires a dedicated local user bus and login")
    minimal = {"DBUS_SESSION_BUS_ADDRESS": env["DBUS_SESSION_BUS_ADDRESS"], "XDG_SESSION_TYPE": route}
    if route == "x11":
        display = env.get("DISPLAY", "")
        require(not any(k in env for k in ("WAYLAND_DISPLAY", "SWAYSOCK"))
                and re.fullmatch(r":(0|[1-9][0-9]{0,4})", display) and int(display[1:]) <= 65535,
                "expected local X11")
        return minimal | dict(DISPLAY=display)
    display = env.get("WAYLAND_DISPLAY", "")
    ipc = env.get("SWAYSOCK", "")
    require(route == "wayland" and "DISPLAY" not in env
            and re.fullmatch(r"wayland-(0|[1-9][0-9]{0,4})", display)
            and int(display[8:]) <= 65535
            and re.fullmatch(re.escape(f"{runtime}/sway-ipc.{uid}.") + r"[1-9][0-9]{0,9}\.sock", ipc)
            and 1 < int(ipc.split(".")[-2]) < 2**31, "expected dedicated Sway")
    return minimal | dict(XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY=display, SWAYSOCK=ipc)


def properties(verb, who, keys):
    return subprocess.check_output(
        ["/usr/bin/loginctl", "--no-pager", verb, who, "--all", *["--property=" + k for k in keys]],
        stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=4, env={"LC_ALL": "C"}).splitlines()


def only_login(uid, sid):
    sessions = properties("show-user", str(uid), ("Sessions", "Linger", "Display"))
    require(len(sessions) == 3 and b"Linger=no" in sessions and b"Display=" + sid.encode() in sessions,
            "requires a dedicated graphical login")
    values = next((v[9:].split() for v in sessions if v.startswith(b"Sessions=")), [])
    # A per-user service manager is a separate class on newer systemd.
    require(len(values) in (1, 2) and values.count(sid.encode()) == 1, "unexpected parallel login")
    for value in values:
        if value != sid.encode():
            require(re.fullmatch(rb"[a-zA-Z0-9]{1,32}", value)
                    and properties("show-session", value.decode(), ("Class",)) == [b"Class=manager"],
                    "unexpected parallel login")


def validate_login(env, uid, sid):
    # loginctl's "self" never falls back to another graphical session.
    require(re.fullmatch("[a-zA-Z0-9]{1,32}", sid), "missing local login")
    route = env["XDG_SESSION_TYPE"]
    runtime = Path(f"/run/user/{uid}")
    meta = runtime.lstat()
    require(stat.S_ISDIR(meta.st_mode) and stat.S_IMODE(meta.st_mode) == 0o700
            and meta.st_uid == uid and runtime.resolve(strict=True) == runtime, "unexpected runtime")
    sockets = [runtime / "bus"]
    if route == "wayland":
        sockets.extend([runtime / env["WAYLAND_DISPLAY"], Path(env["SWAYSOCK"])])
    else:
        sockets.append(Path("/tmp/.X11-unix/X" + env["DISPLAY"][1:]))
    for sock in sockets:
        info = sock.lstat()
        require(stat.S_ISSOCK(info.st_mode) and info.st_uid == uid
                and sock.resolve(strict=True) == sock, "unexpected local socket")
    expected = dict(Id=sid, Name="talos-qa", Class="user", User=str(uid), Type=route, Remote="no", Active="yes",
                    State="active", LockedHint="no", Seat="seat0", Display=env.get("DISPLAY", ""))
    only_login(uid, sid)
    output = properties("show-session", "self", expected)
    require(sorted(output) == sorted(f"{k}={v}".encode() for k, v in expected.items()),
            "inactive or unconfirmed graphical login")


def claim_login(env, uid, sid):
    validate_login(env, uid, sid)
    # Remains until the disposable login ends, including on failure.
    marker = Path(f"/run/user/{uid}") / f"talos-visual-{sid}.used"
    with marker.open("xb"):
        pass


@contextmanager
def child(args, env, cwd, *, stderr=subprocess.DEVNULL):
    with subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=stderr) as proc:
        timer = threading.Timer(75, proc.kill)
        try:
            timer.start()
            yield proc
        finally:
            timer.cancel()
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)


def suite(env, uid, sid, app, helper, helper_digest):
    route = env["XDG_SESSION_TYPE"]
    fixture = digest(app)
    print(f"Local {route} GTK fixture SHA-256 {fixture}", flush=True)
    scale = None
    for case in CASES:
        print(f"Checking {route} {case}", flush=True)
        validate_login(env, uid, sid)
        require(not app.is_symlink() and digest(app) == fixture, "changed GTK executable")
        gtk = env | dict(HOME=str(app.parent), XDG_RUNTIME_DIR=f"/run/user/{uid}", GDK_BACKEND=route,
                         GTK_A11Y="atspi", GSETTINGS_BACKEND="memory", GIO_USE_VFS="local",
                         GSK_RENDERER="cairo", LANG="C.UTF-8", PATH="/usr/bin")
        with child([app, application_mode(case)], gtk, app.parent) as target:
            ready = line(target).split()
            require(len(ready) == 5 and ready[:4] == ["READY", str(target.pid), "400", "224"]
                    and ready[4] in (("1", "2") if route == "x11" else ("1",))
                    and scale in (None, int(ready[4])) and target.poll() is None, "unexpected GTK window")
            scale = int(ready[4])
            validate_login(env, uid, sid)
            require(not helper.is_symlink() and digest(helper) == helper_digest and target.poll() is None,
                    "changed application or helper")
            with child([helper, "--actions", str(target.pid)], env, app.parent, stderr=subprocess.PIPE) as proc:
                client = Session(proc, require_visual=True)
                expected = exercise(target, client, case, scale)
            target.stdin.write(b"finish\n")
            target.stdin.flush()
            require(line(target) == "READBACK " + expected and target.wait(timeout=5) == 0
                    and not target.stdout.read(1), "unexpected GTK effect")
        print(f"PASS {route} {case} scale={scale} images={len(client.observations)} guard=0", flush=True)


def verify(output, target, source):
    archive, data, _ = candidate_report(output, target, source, None, None, actions=True, visual=True)
    helper = COMPUTER / "target" / target / "release/talos-computer-helper"
    require(not helper.is_symlink() and digest(helper) == data["helper_sha256"]
            and check(archive, target, helper, session=True, actions=True, visual=True) == data["sha256"],
            "unexpected local visual build")
    return helper, data["helper_sha256"]


def compile_fixture(directory):
    app = Path(directory).resolve() / "visual-app"
    adapter = COMPUTER / "integrations/gtk4"
    flags = subprocess.check_output(["pkg-config", "--cflags", "--libs", "gtk4"], text=True, timeout=10)
    subprocess.run(["cc", "-std=c17", "-O2", "-Wall", "-Wextra", "-Werror", "-I", adapter,
                    HERE / "visual-app.c", adapter / "talos-keys.c", "-o", app, *shlex.split(flags)],
                   check=True, timeout=90)
    return app


def qualify(route):
    uid = os.getuid()
    require(uid == os.geteuid() and ROOT == Path.cwd() and ROOT / "computer" == COMPUTER
            and platform.machine() in ("x86_64", "aarch64"), "expected native checkout")
    env = connection(route, os.environ, uid)
    sid = os.environ.get("XDG_SESSION_ID", "")
    source = os.environ.get("SOURCE", "")
    target = platform.machine() + "-unknown-linux-musl"
    output = ROOT / "target" / ("tested-linux-" + route)
    require(re.fullmatch("[a-f0-9]{40}", source)
            and subprocess.check_output(["git", "rev-parse", "HEAD"]).strip() == source.encode()
            and not subprocess.check_output(["git", "status", "--porcelain"])
            and not any(os.path.lexists(path) for path in (output.parent, COMPUTER / "target")),
            "expected a fresh pinned checkout without build directories")
    claim_login(env, uid, sid)
    check_session(target, output, actions=True, visual=True)
    helper, tested = verify(output, target, source)
    print(f"Source {source} Linux {target} {route}", flush=True)
    with TemporaryDirectory() as directory:
        app = compile_fixture(directory)
        suite(env, uid, sid, app, helper, tested)


if __name__ == "__main__":
    os.umask(0o077)
    qualify(selection(sys.argv[1:]))
