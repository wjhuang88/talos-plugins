"""Opt-in, source-only Windows x64 test. Never accept an external PID or helper."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory
import threading
import uuid

from check_computer_session import ACTION_CAPABILITIES, decode, digest, exchange, require
from check_language_set import REPO
from test_computer_fixture import COMPUTER, WINDOWS, check_session, check

APP = COMPUTER / "qualification/windows/uia/actions-app.cs"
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


def line(app):
    answer = app.stdout.readline(128)
    require(answer.endswith(b"\n"), "missing application event")
    return answer.decode("ascii").rstrip("\r\n")


def change(app, event):
    app.stdin.write((event + "\n").encode("ascii"))
    app.stdin.flush()
    require(line(app) == "CHANGED " + event, "application mutation failed")


def finish(app, clicks, edits):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    status, _, events = line(app).rpartition(" ")
    require(status == f"READBACK {clicks} {edits} 0 0 True" and events.isdecimal()
            and (int(events) >= edits if edits else events == "0"), "independent readback mismatch")
    require(app.wait(timeout=5) == 0 and not app.stdout.read(1) and not app.stderr.read(1),
            "test application did not exit cleanly")
    return int(events)


class Session:
    def __init__(self, child):
        self.child = child
        self.nonce = uuid.uuid4().hex
        self.count = 0
        ready = exchange(child, self.nonce, dict(type="hello", **HELLO))
        require(ready == dict(type="ready", session=self.nonce, **HELLO), "unexpected handshake")
        caps = self.call({"capabilities": {}})
        require(caps == {"capabilities": ACTION_CAPABILITIES}, "unexpected capabilities")
        self.session = self.call({"open_session": {}})["session_opened"]
        windows = self.call({"list_windows": {"session": self.session}})["windows"]
        require(len(windows) == 1 and windows[0]["session"] == self.session, "no unique eligible window")
        self.window = windows[0]

    def call(self, operation, *, error=False):
        self.count += 1
        payload = json.dumps(dict(version=VERSION, operation=operation), separators=(",", ":"))
        reply = exchange(self.child, self.nonce,
                         dict(type="request", id=self.count, timeout_ms=15000, payload=payload))
        raw = reply.pop("payload", None)
        kind = "error" if error else "result"
        require(reply == dict(type=kind, session=self.nonce, id=self.count) and isinstance(raw, str)
                and 1 <= len(raw.encode()) <= 16384, f"unexpected reply at request {self.count}")
        response = decode(raw)
        if error:
            require(response == "stale_target", "unexpected refusal")
        return response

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
                and set(obs) == {"window", "observation"} and uuid.UUID(obs["observation"]).version == 4,
                "unbound observation")
        children = view["elements"]
        require(len(children) == 3, "unexpected eligible control count")
        refs = {}
        for child in children:
            token = child.pop("element")
            require(uuid.UUID(token).version == 4, "invalid element token")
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


def exercise(app_binary, helper, case):
    print("Running", case, flush=True)
    with local_child(app_binary, "--isolated") as app:
        ready = line(app).split()
        require(len(ready) == 5 and ready[:2] == ["READY", str(app.pid)] and int(ready[2]) > 0
                and 48 <= int(ready[3]) <= 768 and ready[4] == "True", "no foreground fixture")
        clicks = edits = 0
        with local_child(helper, "--actions", str(app.pid)) as child:
            client = Session(child)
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
                raw = json.dumps(dict(version=VERSION, operation=invoke))
                body = json.dumps(dict(type="request", session=client.nonce, id=client.count + 1,
                                       timeout_ms=15000, payload=raw)).encode()
                child.stdin.write(len(body).to_bytes(4, "big") + body)
                child.stdin.flush()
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


def qualify(output):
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
            exercise(binary, helper, case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--isolated-windows-desktop", action="store_true", required=True)
    parser.add_argument("--output", type=Path, required=True, help="new private candidate directory")
    args = parser.parse_args()
    qualify(args.output.resolve())
