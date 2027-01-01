"""One isolated visual application. No external target or inherited desktop."""
import os
from pathlib import Path
import subprocess
import sys

from check_computer_session import require
from qualify_computer_actions import Session, change, line
from qualify_computer_buttons import observe, unix_sample

KEYS = {"left": "Left", "right": "Right", "up": "Up", "down": "Down",
        "enter": "Return", "escape": "Escape", "tab": "Tab", "backspace": "BackSpace"}
CASES = ("rich-protected", "rich-hidden", "tail-protected", "tail-hidden",
         "all", "sample", "insert", "plain", "masked", "click-scroll", "axis", "focus",
         "select", "selection", "move", "range", "hidden-key", "hidden-insert",
         "protected-key", "protected-insert", "private", "lock", "ignore", "divert", "lost")


def pair(app, key, count):
    for verb in ("DOWN", "UP"):
        require(line(app) == f"{verb} {KEYS[key]} {count}", "unpaired or misdirected key")


def completed(client, command):
    require(client.call(command) == {"completed": {}}, "missing completion")


def exercise(app, client, case, scale):
    def image():
        areas = [tuple(n*scale for n in (4, y+4, 396, y+52)) for y in (0, 56, 112)]
        if case == "sample":
            areas[2] = tuple(n*scale for n in (188, 116, 212, 164))
        return observe(client, 400*scale, 224*scale, scale, areas)

    def point(obs, y):
        return {"pixel": dict(observation=obs, x=200*scale, y=y*scale)}

    def key(obs, token="enter"):
        return {"press_key": {"observation": obs, "key": token}}

    def insert(obs):
        return {"type_text": {"observation": obs, "text": "中文🦀"}}

    def scroll(obs, h=2, v=0):
        return {"scroll": {"target": point(obs, 120), "horizontal": h, "vertical": v}}

    zero = "0 0 0 0 5 0 0 0"
    if case == "sample":
        # GTK's central thumb can resolve to a different internal child.
        # Use the verified track, inside the four-pixel mask inset.
        return unix_sample(app, client, image, (190*scale, 120*scale), (200*scale, 28*scale), pair)
    if case in ("tail-protected", "tail-hidden", "rich-protected", "rich-hidden"):
        # The caret and its run remain plain. Only the last character
        # becomes protected. Hidden suffixes shorten CharacterCount.
        change(app, "home")
        _, editor = client.observe("Open")
        change(app, case)
        client.call({"set_value": {"target": editor, "value": "目标✓"}}, error=True)
        client.stop(close=False)
        return zero
    if case == "all":
        target, _ = client.observe("Open")
        completed(client, {"invoke_element": target})
        require(line(app) == "CLICK 1", "wrong semantic effect")
        completed(client, {"click": {"target": point(image(), 28)}})
        require(line(app) == "CLICK 2", "wrong visual effect")
        completed(client, scroll(image()))
        for n, token in enumerate(KEYS, 1):
            completed(client, key(image(), token))
            pair(app, token, n)
        _, editor = client.observe("Open")
        completed(client, {"set_value": {"target": editor, "value": "目标✓"}})
        client.stop()
        return "2 0 1 1 7 8 8 2"
    if case == "insert":
        command = insert(image())
        completed(client, command)
        client.call(command, error=True)
        client.stop(close=False)
        return "0 0 1 0 5 0 0 1"
    if case == "plain":
        # An unmodified GTK 4 application still gets directed value operations.
        completed(client, scroll(image(), -1))
        completed(client, insert(image()))
        client.call(key(image()), error=True)
        client.stop(close=False)
        return "0 0 1 1 4 0 0 1"
    if case == "selection":
        change(app, "select")
    obs = image()
    if case == "lost":
        client.discard(key(obs))
        pair(app, "enter", 1)
        client.child.kill()
        client.child.wait(timeout=5)
        return "0 0 0 0 5 1 1 0"
    if case == "private":
        change(app, case)
        client.call(key(obs), error="indeterminate")
        require(client.child.wait(timeout=5) == 1 and not client.child.stdout.read(1),
                "missing application receipt did not terminate")
        return zero
    if case in ("ignore", "divert"):
        change(app, case)
        client.call(key(obs), error="indeterminate")
        pair(app, "enter", 1)
        require(client.child.wait(timeout=5) == 1 and not client.child.stdout.read(1),
                "uncertain delivery did not terminate")
        return "0 0 0 0 5 1 1 0"
    if case.startswith(("hidden-", "protected-")):
        attr, verb = case.split("-")
        change(app, attr)
        client.call(key(obs) if verb == "key" else insert(obs), error=True)
        client.stop(close=False)
        return zero
    if case in ("focus", "select", "move", "range"):
        change(app, case)
    if case == "lock":
        from driver import MODE
        MODE.write_text("locked")
    wrong = {"focus": key(obs), "select": insert(obs), "selection": key(obs), "move": insert(obs),
             "lock": key(obs), "range": scroll(obs), "axis": scroll(obs, 0, 1),
             "masked": {"click": {"target": point(obs, 192)}},
             "click-scroll": {"click": {"target": point(obs, 120)}}}
    client.call(wrong[case], error=True)
    client.stop(close=False)
    return "0 0 0 1 1 0 0 0" if case == "range" else zero


def application_mode(case):
    return {"plain": "--plain", "sample": "--isolated-sample"}.get(case, "--isolated")


def native_window(server, pid):
    from wayland import valid_handle

    row, = server.windows()  # Sway.windows also requires xdg_shell for every client.
    require(row["pid"] == pid and row["visible"] and row["is_focused"] and valid_handle(row["handle"])
            and type(row["scene"]) is int and row["scene"] > 0, "unproven native sample window")
    return row


def run(server, env, case, scale=1):
    from driver import MODE, child

    require(not server or not server.windows(), "unexpected competing window")
    MODE.write_text("normal")
    label = env["XDG_SESSION_TYPE"]
    print("Checking", label, case, scale)
    with child(["/visual-app", application_mode(case)],
               os.environ | {"GDK_SCALE": str(scale)}) as app:
        if not server:
            xid, = subprocess.check_output(
                ["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid)],
                timeout=5, text=True).splitlines()
            require(xid.isdigit(), "invalid fixture window")
            subprocess.run(["xdotool", "windowfocus", xid], check=True, timeout=5)
        require(line(app) == f"READY {app.pid} 400 224 {scale}", "missing GTK window")
        if server:
            target = server.opened(app.pid)
            if case == "sample":
                from sway_race import captures
                before = native_window(server, app.pid)
                start = captures(server)
        with child(["/helper", "--actions", str(app.pid)], env, stderr=subprocess.PIPE) as helper:
            client = Session(helper, require_visual=True)
            expected = exercise(app, client, case, scale)
        if server and case == "sample":
            require(native_window(server, app.pid) == before and captures(server) == start + 4,
                    "native sample ownership or capture count changed")
            print("Verified native xdg_shell sample window and four capture requests")
        app.stdin.write(b"finish\n")
        app.stdin.flush()
        require(line(app) == "READBACK " + expected and app.wait(timeout=5) == 0
                and not app.stdout.read(1), "incorrect widget state, event count or neighbor change")
        if server:
            server.closed(target)
        print(f"PASS {label} {case} scale={scale} images={len(client.observations)} guard=0")


def suite(server):
    env = {k: os.environ[k] for k in ("DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_TYPE")}
    if server:
        env.update(XDG_RUNTIME_DIR="/tmp/runtime", WAYLAND_DISPLAY="wayland-1", SWAYSOCK=str(server.path))
    else:
        env["DISPLAY"] = ":37"
    for case in CASES:
        run(server, env, case)
    if not server:
        run(server, env, "all", 2)
        run(server, env, "sample", 2)


if __name__ == "__main__":
    if (__file__ != "/fixture/full.py" or not Path("/visual-app").is_file()
            or os.environ.get("XDG_RUNTIME_DIR") != "/tmp/runtime" or len(sys.argv) != 1
            or os.environ.get("DISPLAY") != ":37" or os.environ.get("GDK_BACKEND") != "x11"
            or os.environ.get("XDG_SESSION_TYPE") != "x11"):
        raise SystemExit("requires the isolated X11 launcher")
    from driver import HERE, child

    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(line(login) == "ready", "missing private login")
        suite(None)
