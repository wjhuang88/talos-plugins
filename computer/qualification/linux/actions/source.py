"""One-shot source qualification on an empty private Sway. No input APIs."""
from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from driver import child
from wayland import Sway, valid_handle


@contextmanager
def button(sway, *, guard):
    mode = "--isolated-guard" if guard else "--isolated-buttons"
    with child(["/actions-app", mode], stderr=subprocess.DEVNULL) as app:
        require(app.stdout.readline() == f"READY {app.pid} 400 224 1\n".encode(), "missing buttons")
        key = sway.opened(app.pid)
        require(type(key) is int and key >= 0, "bad window ID")
        yield app, key
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(app.stdout.readline() == b"READBACK 0 0 0\n" and app.wait(timeout=3) == 0
                and not app.stdout.read(1), "unexpected effects")
        sway.closed(key)


def status(app, focused):
    require(app.poll() is None, "app exited")
    app.stdin.write(b"status\n")
    app.stdin.flush()
    require(app.stdout.readline() == f"STATUS 0 0 0 {int(focused)}\n".encode(), "unexpected focus")


def pair(sway, target, guard):
    rows = sway.windows()
    require(len(rows) == 2 and target[1] != guard[1], "expected two distinct windows")
    handles = []
    rect = None
    for app, key in (target, guard):
        row, = (r for r in rows if r["id"] == key)
        focused = key == target[1]
        require(type(row["pid"]) is int and row["pid"] == app.pid and type(row["id"]) is int
                and row["is_focused"] is focused and row["visible"] is True, "wrong target")
        require(valid_handle(row["handle"]) and row["handle"] not in handles, "invalid toplevel")
        handles.append(row["handle"])
        box = row["rect"]
        require(set(box) == {"x", "y", "width", "height"}
                and all(type(n) is int and n >= 0 for n in box.values())
                and (box["width"], box["height"]) == (400, 224)
                and row["content"] == dict(x=0, y=0, width=400, height=224)
                and (rect is None or rect == box), "unexpected placement")
        rect = box
        status(app, focused)
    require(rows[0]["title"] == rows[1]["title"] == "Talos isolated actions"
            and type(rows[0]["app_id"]) is str and rows[0]["app_id"].strip()
            and rows[0]["app_id"] == rows[1]["app_id"], "missing identical metadata")
    return handles, rect


def current(sway, target, guard, binding):
    try:
        return pair(sway, target, guard) == binding
    except (ValueError, OSError):
        return False


def send(process, data):
    process.stdin.write(data)
    process.stdin.flush()


def result(process, expected):
    require(process.stdout.readline(80) == expected + b"\n" and not process.stdout.read(1)
            and process.wait(timeout=3) == int(expected.startswith(b"STOP")), "unexpected probe result")


def exercise(sway, case):
    require(not sway.windows(), "expected empty private display")
    with button(sway, guard=True) as guard, ExitStack() as active, ExitStack() as extra:
        # The first window really has focus until the second is mapped.
        status(guard[0], True)
        target = active.enter_context(button(sway, guard=False))
        binding = pair(sway, target, guard)
        chosen, other = binding[0]
        peer = guard[0].pid if case == "peer" else sway.pid
        with child(["/source", "--isolated-buttons", str(peer)],
                   {"TALOS_SWAY_BUTTON_TEST": "local-only"}, stderr=subprocess.DEVNULL) as probe:
            if case == "background":
                # The same two live identities in the opposite order. Both
                # windows match the expected metadata and rectangle. Only
                # the foreground window may proceed.
                target, guard = guard, target
                chosen, other = other, chosen
                binding = [chosen, other], binding[1]
            if case == "invalid":
                chosen = other
            if case == "unknown":
                chosen = next(name for name in ("A", "B", "C") if name not in binding[0])
            send(probe, f"{chosen}\n{other}\n".encode("ascii"))
            if case == "peer":
                return result(probe, b"STOP peer 0 0")
            if case in ("unknown", "invalid"):
                return result(probe, b"STOP unmatched 0 0")
            for stage in ("SOURCE", "CAPTURE", "READ"):
                require(probe.stdout.readline(80) == stage.encode() + b"\n", "source unavailable")
                if case == "exit" and stage == "CAPTURE":
                    active.close()
                    remaining, = sway.windows()
                    require(remaining["id"] == guard[1] and remaining["handle"] == other,
                            "invalid surviving window")
                if case == "focus" and stage == "CAPTURE":
                    replacement = extra.enter_context(button(sway, guard=True))
                    status(target[0], False)
                    status(replacement[0], True)
                    require([r["id"] for r in sway.windows() if r["is_focused"]] == [replacement[1]],
                            "expected focus change")
                # Exercise the real binding check on every gate. Loss of
                # focus and exit must invalidate it without an explicit veto.
                live = current(sway, target, guard, binding)
                invalidated = ((case in ("exit", "focus") and stage == "CAPTURE")
                               or (case == "background" and stage == "SOURCE"))
                require(live != invalidated, "unexpected binding state")
                if not live or case == stage:
                    send(probe, b"-")
                    return result(probe, b"STOP withheld 1 0" if stage == "READ" else b"STOP withheld 0 0")
                send(probe, b"+")
            result(probe, b"MATCH 1 1")
            require(pair(sway, target, guard) == binding, "selection changed")


if __name__ == "__main__":
    if (__file__ != "/fixture/source.py" or not Path("/source").is_file() or Path("/helper").exists()
            or os.environ.get("XDG_RUNTIME_DIR") != "/tmp/runtime" or "DISPLAY" in os.environ
            or os.environ.get("WAYLAND_DISPLAY") != "wayland-1" or "WAYLAND_SOCKET" in os.environ
            or os.environ.get("GDK_BACKEND") != "wayland" or os.environ.get("XDG_SESSION_TYPE") != "wayland"
            or len(sys.argv) != 2 or not sys.argv[1].isdecimal() or int(sys.argv[1]) < 2):
        raise SystemExit(2)
    server = Sway(int(sys.argv[1]))
    for name in ("peer", "invalid", "unknown", "background", "SOURCE", "CAPTURE", "exit", "focus", "READ", "match"):
        exercise(server, name)
        require(not server.windows(), "unexpected survivor")
        print(f"PASS Sway {name} captures={int(name in ('READ', 'match'))} reads={int(name == 'match')} effects=0")
