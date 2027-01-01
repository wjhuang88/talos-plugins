"""Opt-in, source-only Windows x64 test. Never accept an external PID or helper."""
import argparse
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
from tempfile import TemporaryDirectory
import threading
import time
import uuid

from check_computer_session import (ACTION_CAPABILITIES, SEMANTIC_ACTIONS, FrameReadError,
                                    decode, digest, exchange, require)
from check_language_set import REPO
from test_computer_fixture import COMPUTER, WINDOWS, check_session, check

APP = COMPUTER / "qualification/windows/uia/actions-app.cs"
VISUAL = APP.with_name("visual-app.cs")
VERSION = "talos.computer.executor/v1"
HELLO = dict(major=1, minor=0, max_frame=65536, capability="computer")


@contextmanager
def local_child(*args):
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        watchdog = threading.Timer(75, child.kill)
        watchdog.start()
        try:
            yield child
        finally:
            watchdog.cancel()
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def line(app, *, check_cover=False):
    answer = app.stdout.readline(128)
    require(answer.isascii() and answer.endswith(b"\n"), "missing application event")
    reply = answer[:-1].removesuffix(b"\r").decode("ascii")
    require("\r" not in reply, "invalid application event")
    if check_cover:
        for reason in ("placement", "flush", "focus", "geometry", "hit", "state"):
            if reply == "FAILED cover " + reason:
                raise ValueError("fixture cover failed at " + reason)
    return reply


def change(app, event):
    app.stdin.write((event + "\n").encode("ascii"))
    app.stdin.flush()
    reply = line(app, check_cover=event in {"cover", "disabled-overlay", "check-cover"})
    require(reply == "CHANGED " + event, "application mutation failed")


def finish(app, clicks, edits):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    status, _, events = line(app).rpartition(" ")
    require(status == f"READBACK {clicks} {edits} 0 0 True" and events.isdecimal()
            and (int(events) >= edits if edits else events == "0"), "independent readback mismatch")
    require(app.wait(timeout=5) == 0 and not app.stdout.read(1) and not app.stderr.read(1),
            "test application did not exit cleanly")
    return int(events)


def exit_reason(child):
    # Never dump pipes, crash data or unrecognized exit values. Do not
    # send another request or consume a later receipt on this channel.
    try:
        code = child.wait(timeout=1)
    except subprocess.TimeoutExpired:
        return "still running"
    if os.name == "posix" and -signal.NSIG < code < 0:
        for name in ("SIGABRT", "SIGSEGV", "SIGBUS", "SIGTRAP", "SIGKILL", "SIGILL", "SIGTERM", "SIGSYS"):
            if getattr(signal, name, None) == -code:
                return name
        return "other signal"
    return {0: "normal exit", 1: "session error", 101: "panic", 0xc0000005: "access violation",
            0xc00000fd: "stack overflow", 0xc0000374: "heap corruption",
            0xc0000409: "fast fail", 0x80000003: "breakpoint",
            0xe06d7363: "native exception"}.get(code & 0xffffffff, "other exit")


def canonical_v4(token):
    if type(token) is not str or len(token) != 36:
        return False
    try:
        value = uuid.UUID(token)
    except ValueError:
        return False
    return value.version == 4 and str(value) == token


def opened(result):
    require(type(result) is dict and set(result) == {"session_opened"}
            and canonical_v4(result["session_opened"]), "invalid session receipt")
    return result["session_opened"]


def single_window(result, session):
    require(type(result) is dict and set(result) == {"windows"} and type(result["windows"]) is list
            and len(result["windows"]) == 1, "no unique eligible window")
    window = result["windows"][0]
    require(type(window) is dict and set(window) == {"session", "window"}
            and window["session"] == session and canonical_v4(window["window"])
            and window["window"] != session, "invalid window receipt")
    return window


class Session:
    def __init__(self, child, *, require_visual, unix_actions=False):
        require(not (require_visual and unix_actions), "conflicting qualification modes")
        self.child = child
        self.nonce = uuid.uuid4().hex
        self.count = 0
        ready = exchange(child, self.nonce, dict(type="hello", **HELLO))
        require(ready == dict(type="ready", session=self.nonce, **HELLO), "unexpected handshake")
        caps = self.call({"capabilities": {}})
        require((not unix_actions and caps == {"capabilities": ACTION_CAPABILITIES})
                or (not require_visual and caps == {"capabilities": SEMANTIC_ACTIONS}),
                "unexpected capabilities")
        self.images = require_visual
        self.observations = set()
        self.session = opened(self.call({"open_session": {}}))
        self.window = single_window(self.call({"list_windows": {"session": self.session}}), self.session)
        self.references = {self.session, self.window["window"]}

    def fresh(self, token):
        require(canonical_v4(token) and token not in self.references, "invalid or reused reference")
        self.references.add(token)

    def call(self, operation, *, error=False):
        self.count += 1
        payload = json.dumps(dict(version=VERSION, operation=operation), separators=(",", ":"))
        try:
            reply = exchange(self.child, self.nonce,
                             dict(type="request", id=self.count, timeout_ms=15000, payload=payload))
        except FrameReadError as error_reading:
            detail = exit_reason(self.child)
            raise ValueError(f"fixture request {self.count} failed: {error_reading} ({detail})") from None
        raw = reply.pop("payload", None)
        # Report only known protocol categories for this synthetic fixture.
        # Never copy a helper's payload, references or image into a failure log.
        if (not error and reply == dict(type="error", session=self.nonce, id=self.count)
                and isinstance(raw, str)):
            for reason in ("stale_target", "unsupported", "cancelled_before_effect",
                           "indeterminate", "partial_effect"):
                if raw == json.dumps(reason):
                    raise ValueError(f"fixture request {self.count} failed with {reason}")
        kind = "error" if error else "result"
        require(reply == dict(type=kind, session=self.nonce, id=self.count) and isinstance(raw, str)
                and 1 <= len(raw.encode()) <= 16384, f"unexpected reply at request {self.count}")
        response = decode(raw)
        if error:
            reason = "stale_target" if error is True else error
            require(response == reason, "unexpected refusal")
        return response

    def picture(self, dpi, color=b"\x00\x00\xff"):
        require(self.images, "window capture unsupported on this worker")
        start = time.monotonic()
        result = self.call({"observe": self.window})
        view = result["observed"]
        obs = view["observation"]
        self.fresh(obs["observation"])
        identity = uuid.UUID(obs["observation"])
        size = view["png_bytes"]
        require(set(result) == {"observed"} and obs == dict(window=self.window, observation=str(identity))
                and identity.version == 4 and identity not in self.observations
                and view == dict(observation=obs, width=400, height=260, scale_milli=(dpi * 1000 + 48) // 96,
                                 elements=[], png_bytes=size)
                and type(size) is int and 45 <= size <= 2 * 1024**2, "invalid fixture metadata")
        self.observations.add(identity)
        data = self.child.stdout.read(size)
        require(len(data) == size and time.monotonic() - start < 15, "incomplete or late fixture PNG")
        readback().inspect_fixture(data, color)
        return obs

    def discard(self, request):
        raw = json.dumps(dict(version=VERSION, operation=request))
        body = json.dumps(dict(type="request", session=self.nonce, id=self.count + 1,
                               timeout_ms=15000, payload=raw)).encode()
        self.child.stdin.write(len(body).to_bytes(4, "big") + body)
        self.child.stdin.flush()

    def stop(self, *, close=True):
        if close:
            require(self.call({"close_session": {"session": self.session}}) == {"completed": {}},
                    "close failed")
        reply = exchange(self.child, self.nonce, dict(type="stop"))
        require(reply == dict(type="stopped", session=self.nonce), "missing stop receipt")
        self.child.stdin.close()
        require(self.child.wait(timeout=5) == 0 and not self.child.stderr.read(1)
                and not self.child.stdout.read(1), "unexpected shutdown")

    def observe(self, name="待办"):
        value = self.call({"observe_semantic": self.window})
        require(set(value) == {"semantic_observed"}, "unexpected semantic disclosure")
        view = value["semantic_observed"]
        obs = view["observation"]
        require(set(view) == {"elements", "observation"} and obs["window"] == self.window
                and set(obs) == {"window", "observation"},
                "unbound observation")
        self.fresh(obs["observation"])
        children = view["elements"]
        require(len(children) == 3, "unexpected eligible control count")
        refs = {}
        for child in children:
            token = child.pop("element")
            self.fresh(token)
            label = child.get("name")
            if label == "":
                require(child == dict(role="edit", name="", state="enabled", actions=["set_value"]), "edit content or wrong action")
            else:
                require(label in {name, "Other"} and child == dict(
                    role="button", name=label, state="enabled", actions=["invoke_element"]), "unexpected label or action")
            refs[label] = dict(observation=obs, element=token)
        require(set(refs) == {"", name, "Other"} and len({t["element"] for t in refs.values()}) == 3,
                "ambiguous action")
        return refs[name], refs[""]


def visual_sequence(client, picture, scroll_at, click_at, confirm):
    """Run visual.json on one fresh window. Only refs, pixels and image metadata vary."""
    require(client.images and client.count == 3 and not client.observations, "expected fresh visual session")

    def apply(name, **fields):
        require(client.call({name: fields}) == {"completed": {}}, "missing visual completion")
        confirm(name)  # Independent application pipe. Never advance on a missing effect.

    def target(name, point):
        x, y = point
        return {"pixel": dict(observation=picture(name), x=x, y=y)}

    apply("scroll", target=target("scroll", scroll_at), horizontal=0, vertical=-1)
    apply("click", target=target("click", click_at))
    apply("press_key", observation=picture("press_key"), key="right")
    apply("type_text", observation=picture("type_text"), text="中文✓")
    require(len(client.observations) == 4 and client.count == 11, "unexpected visual sequence")
    client.stop()


def exercise(app_binary, helper, case, *, require_visual=False):
    print("Running", case, flush=True)
    with local_child(app_binary, "--isolated") as app:
        ready = line(app).split()
        require(len(ready) == 5 and ready[:2] == ["READY", str(app.pid)] and int(ready[2]) > 0
                and 48 <= int(ready[3]) <= 768 and ready[4] == "True", "no foreground fixture")
        clicks = edits = 0
        with local_child(helper, "--actions", str(app.pid)) as child:
            client = Session(child, require_visual=require_visual)
            button, edit = client.observe()
            invoke = {"invoke_element": button}
            if case == "success":
                require(client.call(invoke) == {"completed": {}} and line(app) == "INVOKED 1",
                        "button did not fire once")
                current, field = client.observe("已选择")
                require(current["observation"] != button["observation"], "reused observation")
                require(client.call({"set_value": {"target": field, "value": "目标✓"}}) == {"completed": {}}
                        and line(app) == "REPLACED 1", "replacement failed")
                clicks = edits = 1
                client.call({"invoke_element": current}, error=True)
                client.stop(close=False)
            elif case == "deny":
                client.stop()
            elif case == "lost":
                # Deliberately discard the response, wait only for the independent effect.
                client.discard(invoke)
                require(line(app) == "INVOKED 1", "missing independent effect")
                clicks = 1
                child.kill()
                child.wait(timeout=5)
            else:
                if case == "wrong-role":
                    invoke = {"invoke_element": edit}
                elif case == "reobserve":
                    client.observe()
                else:
                    change(app, case)
                client.call(invoke, error=True)
                client.stop(close=False)
        events = finish(app, clicks, edits)
        print(f"PASS {case} session={ready[2]} dpi={ready[3]} clicks={clicks} edits={edits} "
              f"notifications={events} other=0 guard=0",
              flush=True)


def readback():
    spec = importlib.util.spec_from_file_location("fixture_png", APP.with_name("readback.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def finish_visual(app, expected):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    require(line(app, check_cover=True) == f"FINAL {expected} 0 0 True",
            "visual application state or counters differ")
    require(app.wait(timeout=5) == 0 and not app.stdout.read(1) and not app.stderr.read(1),
            "visual application did not exit cleanly")


def exercise_visual(app_binary, helper, case):
    print("Running visual", case, flush=True)
    with local_child(app_binary, "--isolated-sample" if case == "sample" else "--isolated") as app:
        ready = line(app).split()
        require(len(ready) == 5 and ready[:2] == ["READY", str(app.pid)] and int(ready[2]) > 0
                and 96 <= int(ready[3]) <= 480 and ready[4] == "True", "no per-monitor foreground fixture")
        dpi = int(ready[3])
        expected = "0 0 0 0 0 0 0"
        with local_child(helper, "--actions", str(app.pid)) as child:
            client = Session(child, require_visual=True)

            def effect(operation, event):
                require(client.call(operation) == {"completed": {}} and line(app) == event,
                        "missing independent visual effect")

            def point(obs):
                return {"pixel": dict(observation=obs, x=81, y=140)}

            if case == "sample":
                def picture(name):
                    color = {"scroll": b"\x00\x00\xff", "click": b"\xff\xff\x00"}.get(name, b"\x00\xff\x00")
                    return client.picture(dpi, color)

                def confirm(name):
                    events = dict(scroll="SCROLLED 1", click="DETAILS 1", press_key="KEY 1", type_text="INSERTED 1")
                    require(line(app) == events[name], "missing independent visual effect")
                    change(app, "check-" + name)
                    if name == "press_key":
                        change(app, "edit")

                visual_sequence(client, picture, (81, 140), (81, 140), confirm)
                expected = "0 1 1 1 1 1 1"
            elif case in {"ignore-wheel", "ignore-edit"}:
                if case == "ignore-wheel":
                    button, _ = client.observe()
                    effect({"invoke_element": button}, "INVOKED 1")
                    expected = "1 0 0 0 0 0 0"
                else:
                    change(app, "edit")
                change(app, case)
                obs = client.picture(dpi)
                operation = ({"scroll": dict(target=point(obs), horizontal=0, vertical=-1)}
                             if case == "ignore-wheel" else {"type_text": dict(observation=obs, text="中文✓")})
                client.call(operation, error="indeterminate")
                require(line(app) == "IGNORED 1" and child.wait(timeout=5) == 1
                        and not child.stdout.read(1), "unconfirmed action did not end the helper")
            elif case in {"success", "lost"}:
                button, _ = client.observe()
                effect({"invoke_element": button}, "INVOKED 1")
                client.observe("已选择")
                picture = client.picture(dpi)
                scroll = {"scroll": dict(target=point(picture), horizontal=0, vertical=-1)}
                if case == "lost":
                    client.discard(scroll)
                    require(line(app) == "SCROLLED 1", "missing independent scroll")
                    child.kill()
                    child.wait(timeout=5)
                    expected = "1 1 0 0 0 0 0"
                else:
                    effect(scroll, "SCROLLED 1")
                    picture = client.picture(dpi, b"\xff\xff\x00")
                    effect({"click": {"target": point(picture)}}, "DETAILS 1")
                    client.observe("已完成")
                    picture = client.picture(dpi, b"\x00\xff\x00")
                    effect({"press_key": dict(observation=picture, key="right")}, "KEY 1")
                    change(app, "edit")
                    picture = client.picture(dpi, b"\x00\xff\x00")
                    insert = {"type_text": dict(observation=picture, text="中文✓")}
                    effect(insert, "INSERTED 1")
                    client.call(insert, error=True)
                    client.stop(close=False)
                    expected = "1 1 1 1 1 1 1"
            elif case == "password":
                change(app, "password")
                client.call({"observe": client.window}, error=True)
                client.stop(close=False)
            elif case == "stop":
                client.picture(dpi)
                client.stop()
            else:
                if case == "occlusion":
                    change(app, "cover")
                if case == "selection":
                    change(app, "edit")
                obs = client.picture(dpi)
                operation = {"click": {"target": point(obs)}}
                if case == "stale":
                    client.picture(dpi)
                elif case == "semantic":
                    client.observe()
                elif case == "outside":
                    operation["click"]["target"]["pixel"]["x"] = 400
                elif case == "button":
                    operation["click"]["target"]["pixel"].update(x=80, y=24)
                elif case == "expires":
                    time.sleep(31)
                elif case == "exit":
                    finish_visual(app, expected)
                elif case == "selection":
                    change(app, case)
                    operation = {"type_text": dict(observation=obs, text="中文✓")}
                elif case == "occlusion":
                    change(app, "check-cover")
                else:
                    change(app, case)
                client.call(operation, error=True)
                client.stop(close=False)
        if case != "exit":
            finish_visual(app, expected)
        print(f"PASS visual {case} session={ready[2]} dpi={dpi} pictures={len(client.observations)} "
              f"counts={expected} other=0 guard=0", flush=True)


def qualify(output, *, visual=False, second_monitor=False):
    require(os.name == "nt" and platform.machine().lower() in {"amd64", "x86_64"},
            "requires an isolated Windows x64 desktop")
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    require(os.environ.get("SOURCE", source) == source and not subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=REPO), "expected an exact clean checkout")
    check_session(WINDOWS, output, actions=True)
    helper = COMPUTER / "target" / WINDOWS / "release/talos-computer-helper.exe"
    record = decode((output / (WINDOWS + ".json")).read_bytes())
    require(digest(helper) == record["helper_sha256"] and check(
        output / record["asset"], WINDOWS, helper, session=True, actions=True) == record["sha256"],
        "local package and executable differ")
    with TemporaryDirectory() as temp:
        binary = Path(temp) / "actions-app.exe"
        compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([compiler, "/nologo", "/platform:x64", "/target:exe", "/out:" + str(binary),
                        "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", APP], check=True)
        subprocess.run([binary, "--check"], check=True, timeout=10)
        print(f"Source {source} Windows {platform.version()} fixture {digest(binary)}", flush=True)
        for case in ("success", "deny", "wrong-role", "reobserve", "rename", "duplicate",
                     "move", "resize", "child", "disable", "replace", "guard", "lost"):
            require(digest(helper) == record["helper_sha256"], "unexpected helper change")
            exercise(binary, helper, case, require_visual=visual)
        if visual:
            binary = Path(temp) / "visual-app.exe"
            subprocess.run([compiler, "/nologo", "/platform:x64", "/target:exe", "/out:" + str(binary),
                            "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", VISUAL], check=True)
            subprocess.run([binary, "--check"], check=True, timeout=10)
            print(f"Source {source} Windows {platform.version()} visual fixture {digest(binary)}", flush=True)
            cases = ["success", "sample", "stop", "occlusion", "cover", "disabled-overlay", "stale", "semantic", "outside", "button",
                     "move", "resize", "child", "disable", "replace", "change-focus", "guard", "dialog",
                     "selection", "password", "repaint", "lost", "exit", "expires", "ignore-wheel", "ignore-edit"]
            if second_monitor:
                cases.append("other-monitor")
            for case in cases:
                require(digest(helper) == record["helper_sha256"], "unexpected helper change")
                exercise_visual(binary, helper, case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isolated-windows-desktop", action="store_true", required=True)
    parser.add_argument("--visual", action="store_true", help="approve local capture of the synthetic test form only")
    parser.add_argument("--second-monitor", action="store_true", help="also require a real second monitor")
    parser.add_argument("--output", type=Path, required=True, help="new private candidate directory")
    args = parser.parse_args()
    if args.second_monitor and not args.visual:
        parser.error("--second-monitor requires --visual")
    qualify(args.output.resolve(), visual=args.visual, second_monitor=args.second_monitor)
