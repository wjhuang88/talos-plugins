"""Extra opt-in AppKit cases following the separate two-button preflight."""
import os
import subprocess

from check_computer_session import digest, require
from qualify_computer_actions import Session, change, line
from qualify_computer_buttons import observe, unix_sample

KEYS = ("enter", "escape", "tab", "backspace", "left", "right", "up", "down")
CASES = ("all", "sample", "insert", "masked", "axis", "range", "select", "move", "focus",
         "plain", "ignore-scroll", "ignore-up", "wrong-key", "lost")
ZERO = "0 0 0 0 5 0 0 0"
PAIR = "0 0 0 0 5 1 1 0"


def pair(app, key, count):
    for event in ("DOWN", "UP"):
        require(line(app) == f"{event} {key} {count}", "wrong responder, key, order or pair count")


def finish(app, expected):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    require(line(app) == "READBACK " + expected and app.wait(timeout=5) == 0
            and not app.stdout.read(1), "unexpected editor, key, bar or neighbor effect")


def exercise(app, client, case, height, scale):
    require(case in CASES and 210 <= height <= 260 and scale in (1, 2), "invalid AppKit case")
    # NSView uses bottom-left points. The receipt uses top-left pixels.
    regions = [(28, height-170, 156, height-130), (224, height-170, 352, height-130),
               (28, height-106, 372, height-82)]
    if case == "sample":
        regions[2] = (188, height-116, 212, height-68)
    areas = [tuple(n * scale for n in rect) for rect in regions]

    def image():
        return observe(client, 400*scale, height*scale, scale, areas)

    def point(obs, x, y):
        return dict(pixel=dict(observation=obs, x=x*scale, y=(height-y)*scale))

    def key(obs, token="enter"):
        return {"press_key": dict(observation=obs, key=token)}

    def scroll(obs, h=2, v=0):
        return {"scroll": dict(target=point(obs, 200, 94), horizontal=h, vertical=v)}

    def complete(command):
        require(client.call(command) == {"completed": {}}, "missing completion receipt")

    if case == "sample":
        return unix_sample(app, client, image, (200*scale, (height-92)*scale),
                           (92*scale, (height-150)*scale), pair, appkit=True)
    if case == "all":
        target, _ = client.observe("Open")
        complete({"invoke_element": target})
        require(line(app) == "INVOKED 1", "wrong semantic effect")
        complete({"click": dict(target=point(image(), 92, 150))})
        require(line(app) == "INVOKED 2", "wrong visual effect")
        complete(scroll(image()))
        for count, name in enumerate(KEYS, 1):
            complete(key(image(), name))
            pair(app, name, count)
        _, field = client.observe("Open")
        complete({"set_value": dict(target=field, value="目标✓")})
        client.stop()
        return "2 0 1 1 7 8 8 2"
    if case in ("insert", "move", "select"):
        change(app, "edit")
    if case == "plain":
        change(app, case)
    obs = image()
    if case == "lost":
        client.discard(key(obs))
        pair(app, "enter", 1)
        client.child.kill()
        client.child.wait(timeout=5)
        return PAIR
    if case in ("ignore-up", "wrong-key", "ignore-scroll"):
        change(app, case)
        wheel = case == "ignore-scroll"
        client.call(scroll(obs) if wheel else key(obs), error="indeterminate")
        if not wheel:
            pair(app, "enter", 1)
        require(client.child.wait(timeout=5) == 1 and not client.child.stdout.read(1),
                "uncertain effect did not terminate")
        return "0 0 0 1 5 0 0 0" if wheel else PAIR
    if case in ("range", "focus", "select", "move"):
        change(app, case)
    if case in ("insert", "select", "move"):
        command = {"type_text": dict(observation=obs, text="中文🦀")}
        if case == "insert":
            complete(command)
            # Verify replay refusal without sending another observation.
    elif case == "masked":
        command = {"click": dict(target=point(obs, 92, 40))}
    elif case in ("range", "axis"):
        command = scroll(obs, 0, 1) if case == "axis" else scroll(obs)
    else:
        command = key(obs)
    client.call(command, error=True)
    client.stop(close=False)
    return {"insert": "0 0 1 0 5 0 0 1", "range": "0 0 0 0 1 0 0 0"}.get(case, ZERO)


def suite(folder, helper, helper_digest):
    from qualify_computer_ax_actions import APP, process

    require("CI" not in os.environ and "GITHUB_ACTIONS" not in os.environ,
            "full AppKit actions require a disposable local desktop")
    binary = folder / "full-app"
    subprocess.run(["/bin/bash", APP.with_name("build-full.sh"), binary], check=True, timeout=90)
    fixture = digest(binary)
    print(f"Local full AppKit fixture SHA-256 {fixture}", flush=True)
    for case in CASES:
        require(not helper.is_symlink() and not binary.is_symlink() and digest(binary) == fixture
                and digest(helper) == helper_digest, "modified local executable")
        print(f"Checking AppKit {case}", flush=True)
        with process(binary, "--isolated-sample" if case == "sample" else "--isolated") as app:
            ready = line(app).split()
            require(len(ready) == 5 and ready[:3] == ["READY", str(app.pid), "400"]
                    and app.poll() is None, "unexpected local application")
            h, scale = map(int, ready[3:])
            with process(helper, "--actions", str(app.pid)) as child:
                client = Session(child, require_visual=True)
                expected = exercise(app, client, case, h, scale)
            finish(app, expected)
            print(f"PASS full AppKit {case} scale={scale} images={len(client.observations)} guard=0", flush=True)
