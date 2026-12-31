"""Use private pipes, a real AT-SPI registry and isolated local GTK processes."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

from check_computer_session import SEMANTIC_ACTIONS, decode, exchange, require
from login import MODE

HERE = Path(__file__).resolve().parent


@contextmanager
def child(args, env=None, *, stderr=None):
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, stderr=stderr) as process:
        try:
            yield process
        finally:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=3)


def state(app, op="status"):
    app.stdin.write((op + "\n").encode())
    app.stdin.flush()
    return decode(app.stdout.readline())


def until(check):
    end = time.monotonic() + 5
    while not check():
        require(time.monotonic() < end, "fixture timeout")
        time.sleep(0.02)


def expect(app, count=0, edit=0):
    s = state(app)
    require((s["target"], s["guard"], s["edit"], s["secret"], s["correct"])
            == (count, 0, edit, 0, bool(edit)), "wrong independent counters")


@contextmanager
def surface():
    with child([sys.executable, "-Bu", HERE / "window.py"]) as app:
        until(lambda: state(app)["active"] and state(app)["width"] > 0)
        yield app


class Session:
    def __init__(self, process):
        self.process = process
        self.nonce = uuid.uuid4().hex
        self.seq = 0
        hello = dict(major=1, minor=0, capability="computer", max_frame=65536)
        ready = exchange(process, self.nonce, dict(type="hello", **hello))
        require(ready == dict(type="ready", session=self.nonce, **hello), "wrong greeting")
        require(self.request("capabilities") == {"capabilities": SEMANTIC_ACTIONS}, "wrong profile")
        self.session = self.request("open_session")["session_opened"]

    def request(self, op, fields=None, *, error=None, send_only=False, barrier=None):
        self.seq += 1
        request = dict(version="talos.computer.executor/v1", operation={op: fields or {}})
        message = dict(type="request", id=self.seq, timeout_ms=5000, payload=json.dumps(request))
        if send_only or barrier:
            data = json.dumps({"session": self.nonce, **message}).encode()
            self.process.stdin.write(len(data).to_bytes(4, "big") + data)
            self.process.stdin.flush()
            if send_only:
                return
            barrier()
            size = int.from_bytes(self.process.stdout.read(4), "big")
            require(0 < size <= 65536, "late response size")
            reply = decode(self.process.stdout.read(size))
        else:
            reply = exchange(self.process, self.nonce, message)
        result = decode(reply.pop("payload"))
        require(reply == dict(type="error" if error else "result", session=self.nonce, id=self.seq),
                f"unexpected {op} response")
        if error:
            require(result == error, "unexpected failure category")
        return result

    def select(self):
        windows = self.request("list_windows", dict(session=self.session))["windows"]
        require(len(windows) == 1, "expected one foreground frame")
        self.window = windows[0]

    def observe(self, name="待办"):
        data = self.request("observe_semantic", self.window)["semantic_observed"]
        controls = data["elements"]
        require([(e["role"], e["name"], e["state"], e["actions"]) for e in controls] == [
            ("button", name, "enabled", ["invoke_element"]),
            ("button", "Other", "enabled", ["invoke_element"]),
            ("edit", "", "enabled", ["set_value"])], "wrong metadata")
        require(all(set(e) == {"element", "name", "role", "state", "actions"} for e in controls),
                "unexpected metadata")
        return [dict(observation=data["observation"], element=e["element"]) for e in controls]

    def stop(self, *, close=True):
        if close:
            require(self.request("close_session", dict(session=self.session)) == {"completed": {}},
                    "close refused")
        require(exchange(self.process, self.nonce, dict(type="stop")) ==
                dict(type="stopped", session=self.nonce), "stop refused")
        require(self.process.wait(timeout=3) == 0 and self.process.stdout.read(1) == b"", "stop failed")


@contextmanager
def session(app):
    with child(["/helper", "--actions", str(app.pid)],
               {"DBUS_SESSION_BUS_ADDRESS": os.environ["DBUS_SESSION_BUS_ADDRESS"]}) as process:
        yield Session(process)


def native(case):
    """Use the same native target that the installed host can select by PID."""
    with child(["/actions-app", "--isolated"]) as app:
        if os.environ["GDK_BACKEND"] == "x11":
            # This private Xvfb has no window manager. Only focus the one
            # visible window belonging to the child we just started.
            ids = subprocess.check_output(
                ["xdotool", "search", "--sync", "--onlyvisible", "--pid", str(app.pid)],
                timeout=5).split()
            require(len(ids) == 1 and ids[0].isdigit(), "ambiguous fixture window")
            subprocess.run(["xdotool", "windowfocus", ids[0]], check=True, timeout=5)
        require(app.stdout.readline() == f"READY {app.pid}\n".encode(), "native app unavailable")

        def signal(command, expected):
            app.stdin.write((command + "\n").encode())
            app.stdin.flush()
            require(app.stdout.readline() == (expected + "\n").encode(), "wrong native app state")

        count = int(case == "success")
        with session(app) as helper:
            helper.select()
            target, _, field = helper.observe()
            if count:
                require(helper.request("invoke_element", target) == {"completed": {}}, "no invoke")
                require(app.stdout.readline() == b"INVOKED 1\n", "unexpected invocation count")
                entry = helper.observe("已选择")[2]
                require(helper.request("set_value", dict(target=entry, value="目标✓")) ==
                        {"completed": {}}, "no replacement")
                require(app.stdout.readline() == b"REPLACED 1\n", "unexpected edit count")
                helper.stop()
            elif case == "empty":
                helper.request("set_value", dict(target=field, value=""), error="stale_target")
                helper.stop(close=False)
            else:
                signal(case, "CHANGED " + case)
                if case == "readonly":
                    helper.request("set_value", dict(target=field, value="目标✓"), error="stale_target")
                else:
                    helper.request("invoke_element", target, error="stale_target")
                helper.stop(close=False)
        signal("status", f"STATUS {count} {count} 0 1")
        signal("finish", f"READBACK {count} {count} 0")
        require(app.wait(timeout=3) == 0 and app.stdout.read(1) == b"", "native readback failed")
    print(f"Native {case} passed clicks={count} edits={count} guards=0")


def happy():
    with surface() as app, session(app) as helper:
        helper.select()
        target = helper.observe()[0]
        expect(app)
        require(helper.request("invoke_element", target) == {"completed": {}}, "button failed")
        until(lambda: state(app)["target"] == 1)
        expect(app, 1)
        entry = helper.observe()[2]
        require(helper.request("set_value", dict(target=entry, value="Task 演示")) == {"completed": {}},
                "edit failed")
        helper.stop()
        expect(app, 1, 1)


def refuse(app, case):
    with session(app) as helper:
        helper.select()
        if case in ("duplicate", "unsafe", "another", "protected", "masked"):
            state(app, case)
            helper.request("observe_semantic", helper.window, error="stale_target")
        else:
            target, _, edit = helper.observe()
            if case == "deny":
                helper.stop()
                expect(app)
                return
            if case == "replay":
                helper.request("invoke_element", target)
                until(lambda: state(app)["target"] == 1)
            elif case == "relist":
                helper.select()
            elif case == "reobserve":
                helper.observe()
            elif case == "wrong":
                target = edit
            elif case == "visual":
                helper.request("observe", helper.window, error="unsupported")
                helper.stop(close=False)
                expect(app)
                return
            elif case == "expired":
                time.sleep(31)
            elif case in ("locked", "inactive", "user", "seat", "remote", "logout", "greeter", "tty", "session"):
                MODE.write_text(str(app.pid) if case == "session" else case)
            elif case == "exit":
                app.kill()
                app.wait(timeout=3)
            elif case == "neighbor":
                with surface() as other:
                    until(lambda: not state(app)["active"])
                    helper.request("invoke_element", target, error="stale_target")
                    expect(other)
                helper.stop(close=False)
                expect(app)
                return
            elif case in ("late-label", "late-duplicate", "last-label", "last-duplicate",
                          "last-readonly", "last-dialog", "late-lock", "locksignal", "seatsignal",
                          "uncertain"):
                # Three frame checks, then dispatch's full session check, a
                # final lock sample and a post-delivery check on the same peer.
                if case.endswith(("label", "duplicate", "readonly", "dialog")):
                    MODE.write_text("after-4-hold" if case.startswith("late-") else "after-5-hold")

                    def mutate():
                        until(Path("/tmp/queried").exists)
                        effect = case.split("-")[1]
                        state(app, "rename" if effect == "label" else effect)
                        if effect == "dialog":
                            until(lambda: not state(app)["active"])
                        Path("/tmp/queried").unlink()
                        MODE.write_text("normal")

                    if case == "last-readonly":
                        helper.request("set_value", dict(target=edit, value="Task 演示"),
                                       error="stale_target", barrier=mutate)
                    else:
                        helper.request("invoke_element", target, error="stale_target", barrier=mutate)
                elif case != "uncertain":
                    effect = "locked" if case == "late-lock" else case
                    MODE.write_text(f"after-5-{effect}")
                    helper.request("invoke_element", target, error="stale_target")
                    require(MODE.read_text() == effect, "missing final lock check")
                else:
                    MODE.write_text("after-6-locked")
                    helper.request("invoke_element", target, error="indeterminate")
                    require(helper.process.wait(timeout=6) != 0, "uncertain session did not end")
                    until(lambda: state(app)["target"] == 1)
                    expect(app, 1)
                    MODE.write_text("normal")
                    return
                MODE.write_text("normal")
                helper.stop(close=False)
                expect(app)
                print("Confirmed refusal and zero effects", case)
                return
            elif case == "cancel":
                MODE.write_text("hold")
                helper.request("invoke_element", target, send_only=True)
                until(Path("/tmp/queried").exists)
                helper.process.stdin.close()
                MODE.write_text("normal")
                require(helper.process.wait(timeout=6) != 0, "withdrawal ignored")
                expect(app)
                return
            elif case == "lost":
                # Close the reading end only. The operation is admitted but
                # the helper cannot return a receipt. Never send it again.
                helper.process.stdout.close()
                helper.request("invoke_element", target, send_only=True)
                until(lambda: state(app)["target"] == 1)
                require(helper.process.wait(timeout=6) != 0, "unexpected receipt")
                with session(app) as recovered:
                    recovered.select()
                    recovered.observe()
                    recovered.stop()
                expect(app, 1)
                return
            else:
                state(app, case)
            helper.request("invoke_element", target, error="stale_target")
        helper.stop(close=False)
        if case != "exit":
            expect(app, int(case == "replay"))
    MODE.write_text("normal")


if __name__ == "__main__":
    if __file__ != "/fixture/driver.py" or not Path("/helper").is_file():
        raise SystemExit("Run verify.sh in a clean local checkout")
    with child([sys.executable, "-Bu", HERE / "login.py"]) as login:
        require(login.stdout.readline() == b"ready\n", "private login fixture unavailable")
        for name in ("success", "empty", "duplicate", "rename", "focus", "readonly", "disable"):
            native(name)
        happy()
        print("Button and Unicode edit passed")
        cases = ["last-label", "last-duplicate", "last-readonly", "last-dialog", "locksignal",
                 "seatsignal", "deny", "wrong", "visual", "relist", "reobserve", "replay", "duplicate",
                 "unsafe", "another", "protected", "masked", "focus", "rename", "disable",
                 "hide", "replace", "dialog", "locked", "inactive", "user", "seat",
                 "remote", "logout", "greeter", "tty", "session", "neighbor", "late-label",
                 "late-duplicate", "late-lock", "uncertain", "cancel",
                 "lost", "exit", "expired"]
        for case in cases:
            print("Checking", case)
            with surface() as app:
                refuse(app, case)
        print(len(cases), "additional cases passed")
