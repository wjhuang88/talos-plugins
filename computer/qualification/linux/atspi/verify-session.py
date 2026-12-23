"""Acceptance only. Run through verify-session.sh, never on a user's bus."""
import ast
import hashlib
import json
import os
from pathlib import Path
import pty
import re
import select
import signal
import subprocess
import time

if not __debug__ or Path.home() != Path("/tmp/home") or os.environ["DISPLAY"] != ":37":
    raise SystemExit("use the disposable namespace runner")
digest = os.environ["COMPUTER_SHA256"]
assert hashlib.sha256(Path("/local.tbnd").read_bytes()).hexdigest() == digest

import gi
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib

reports = Path("/tmp/reports")
counts = Path("/tmp/counts")
record = Path.home() / ".talos/computer/pending"
session = ["/talos", "computer", "session", "--bundle", "/local.tbnd",
           "--sha256", digest, "--pid"]
recover = ["/talos", "computer", "recover"]


def until(probe):
    for _ in range(200):
        if result := probe():
            return result
        time.sleep(.02)
    raise TimeoutError(probe)


def windows():
    while GLib.MainContext.default().iteration(False):
        pass
    desktop = Atspi.get_desktop(0)
    for i in range(desktop.get_child_count()):
        app = desktop.get_child_at_index(i)
        if app.get_process_id() == fixture.pid:
            names = [app.get_child_at_index(k).get_name() for k in range(app.get_child_count())]
            if set(names) == {"Fixture-Empty", "Fixture-A", "Fixture-B"}:
                return names


def readback():
    before = reports.stat().st_size
    fixture.send_signal(signal.SIGUSR2)
    return until(lambda: last_report(before))


def last_report(offset):
    with reports.open() as stream:
        stream.seek(offset)
        line = stream.readline()
        if line.endswith("\n"):
            return json.loads(line)


def dispatches(n):
    # Count actual method calls on the disposable AT-SPI bus without logging text.
    assert monitor.poll() is None
    assert sum(line.endswith("\tSetTextContents") for line in counts.read_text().splitlines()) == n


class Console:
    """Drive a private terminal. Only the qualification runner enters test approvals."""
    def __init__(self, argv):
        self.child, self.fd = pty.fork()
        if not self.child:
            os.execve(argv[0], argv, dict(HOME=str(Path.home()), LANG="C.UTF-8",
                      PATH="/absent", DBUS_SESSION_BUS_ADDRESS=os.environ["DBUS_SESSION_BUS_ADDRESS"]))
        self.buffer = b""

    def expect(self, end=None):
        deadline = time.monotonic() + 15
        while end is None or end not in self.buffer:
            wait = deadline - time.monotonic()
            if wait <= 0 or not select.select([self.fd], [], [], wait)[0]:
                raise AssertionError(("timeout", self.buffer))
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                data = b""
            if not data:
                assert not end, ("unexpected EOF", self.buffer)
                break
            self.buffer += data
        idx = len(self.buffer) if not end else self.buffer.index(end) + len(end)
        text, self.buffer = self.buffer[:idx].decode(), self.buffer[idx:]
        return text

    def send(self, text):
        os.write(self.fd, (text + "\n").encode())

    def confirm(self, yes=True):
        data = self.expect(b"decline > ")
        nonce = re.search(r"Type ([a-f0-9]{6}) to approve once", data)[1]
        self.send(nonce if yes else "")
        return data

    def command(self, text):
        self.expect(b"computer> ")
        self.send(text)

    def op(self, text):
        self.command(text)
        self.confirm()
        return json.loads(self.expect(b"}\r\n").strip().splitlines()[-1])

    def end(self, success=True):
        text = self.expect()
        status = os.waitpid(self.child, 0)[1]
        os.close(self.fd)
        assert (status == 0) == success, (status, text)
        return text

    def open(self):
        self.confirm()
        return self.op("open")["session_opened"]

    def snapshot(self, name):
        names = until(windows)
        listed = self.op("windows")["windows"]
        assert len(listed) == 3
        return self.op(f"observe {names.index(name) + 1}")["semantic_observed"]


def raw(operation):
    return json.dumps(dict(version="talos.computer.executor/v1", operation=operation))


def write(snapshot):
    target = dict(observation=snapshot["observation"], element=snapshot["elements"][0])
    return raw(dict(set_value=dict(target=target, value="must never arrive")))


def helpers():
    found = []
    for p in Path("/proc").glob("[0-9]*/exe"):
        try:
            if os.readlink(p).startswith(str(record.parent / "run-")):
                found.append(p)
        except FileNotFoundError:
            continue  # A process may exit between listing and reading its link.
    return found


def model_turn(args, window_index):
    """Model responses are deterministic. This namespace has loopback only."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread

    requests = []

    class Model(BaseHTTPRequestHandler):
        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["content-length"])))
            assert [t["function"]["name"] for t in request["tools"]] == ["computer"]
            assert "Model 目标✓" not in json.dumps(request, ensure_ascii=False)
            results = [json.loads(m["content"]) for m in request["messages"] if m["role"] == "tool"]
            number = len(requests)
            assert len(results) == number
            requests.append(request)
            if number == 5:
                self.reply({"content": "Turn complete"}, "stop")
                return
            if number == 0:
                op = {"open_session": {}}
            elif number == 1:
                op = {"list_windows": {"session": results[0]["session_opened"]}}
            elif number == 2:
                op = {"observe_semantic": results[1]["windows"][window_index]}
            elif number == 3:
                snap = results[2]["semantic_observed"]
                target = dict(observation=snap["observation"], element=snap["elements"][0])
                op = {"set_value": dict(target=target, value="Model 目标✓")}
            else:
                assert results[-1] == {"completed": {}}
                op = {"close_session": {"session": results[0]["session_opened"]}}
            call = dict(index=0, id=f"step-{number}", type="function",
                        function=dict(name="computer", arguments=raw(op)))
            self.reply({"tool_calls": [call]}, "tool_calls")

        def reply(self, delta, reason):
            stream = ""
            for value, finish in [(delta, None), ({}, reason)]:
                choice = dict(index=0, delta=value, finish_reason=finish)
                stream += "data: " + json.dumps(dict(choices=[choice])) + "\n\n"
            data = (stream + "data: [DONE]\n\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    with HTTPServer(("127.0.0.1", 0), Model) as server:
        with (record.parents[1] / "config.toml").open("x") as config:
            config.write(f"""provider = "local"
model = "fixture"
[providers.local]
protocol = "openai-chat"
base_url = "http://127.0.0.1:{server.server_port}/v1"
api_key = "disposable-test-fixture"
""")
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            c = Console([*args, "--agent"])
            assert "provider local using model fixture" in c.confirm()
            c.expect(b"model > ")
            c.send("Run the disposable test.")
            for operation in ("open_session", "list_windows", "observe_semantic", "set_value", "close_session"):
                detail = c.confirm()
                assert operation in detail
                if operation == "set_value":
                    assert "Model 目标✓" in detail
            assert "Turn complete" in c.end() and len(requests) == 6
        finally:
            server.shutdown()
            thread.join(3)


def qualify():
    until(windows)
    address = ast.literal_eval(subprocess.check_output([
        "gdbus", "call", "--session", "--dest", "org.a11y.Bus",
        "--object-path", "/org/a11y/bus", "--method", "org.a11y.Bus.GetAddress"
    ], text=True))[0]
    global monitor
    monitor = subprocess.Popen(["dbus-monitor", "--address", address, "--profile",
        "type='method_call',interface='org.a11y.atspi.EditableText',member='SetTextContents'"],
        stdout=counts.open("w"))
    until(lambda: "NameAcquired" in counts.read_text())
    args = [*session, str(fixture.pid)]
    wrong = args.copy()
    wrong[wrong.index(digest)] = "0" * 64
    assert "SHA-256" in Console(wrong).end(False)
    c = Console(args)
    assert digest in c.confirm(False)
    assert "declined" in c.end(False)
    assert not helpers()
    c = Console(args)
    c.confirm()
    assert "already has" in Console(args).end(False)
    assert "already has" in Console(recover).end(False)
    c.command("open")
    c.confirm(False)
    c.expect(b"declined")
    assert not helpers()
    assert "set_value" in c.op("caps")["capabilities"]
    assert len(helpers()) == 1
    c.op("open")
    empty = c.snapshot("Fixture-Empty")
    assert empty["elements"] == []
    c.command(raw(dict(observe=empty["observation"]["window"])))
    c.expect(b"unsupported")
    snap = c.snapshot("Fixture-A")
    assert len(snap["elements"]) == 1
    c.command('set 1 "do not write"')
    c.confirm(False)
    assert readback() == dict(A="", B="")
    dispatches(0)
    assert c.op('set 1 "Talos 目标✓"') == {"completed": {}}
    assert readback() == dict(A="Talos 目标✓", B="")
    c.command(write(snap))
    c.confirm()
    assert "StaleTarget" in c.end(False)
    assert not helpers() and not record.read_bytes()
    dispatches(1)
    print("PASS selection, denial, locking, empty, no pixels, accepted Unicode and consumed control")

    c = Console(args)
    old = c.open()
    snap = c.snapshot("Fixture-B")
    c.command('set 1 "hold-目标"')
    before = reports.stat().st_size
    c.confirm()
    assert until(lambda: last_report(before)) == dict(A="Talos 目标✓", B="hold-目标")
    # The fixture stopped inside its change callback before delivering the reply.
    assert record.read_bytes() == bytes(1)
    peer, = helpers()
    parent = (peer.parent / "status").read_text().split("PPid:", 1)[1].split()[0]
    assert int(parent) == c.child
    os.kill(int(peer.parent.name), signal.SIGKILL)
    assert "previous write" in c.end(False)
    fixture.send_signal(signal.SIGCONT)
    assert not helpers()
    assert "previous write" in Console(args).end(False)
    assert readback() == dict(A="Talos 目标✓", B="hold-目标")
    dispatches(2)
    c = Console(recover)
    c.confirm(False)
    assert "unchanged" in c.end(False)
    assert "previous write" in Console(args).end(False)
    c = Console(recover)
    c.confirm()
    assert "Reconciled" in c.end()
    assert not record.read_bytes()
    c = Console(args)
    assert c.open() != old
    c.command(write(snap))
    c.confirm()
    assert "StaleTarget" in c.end(False)
    dispatches(2)
    print("PASS lost acknowledgement, independent readback, blocked restart, reconciliation, no replay")

    for sig in (signal.SIGUSR1, signal.SIGHUP):
        c = Console(args)
        c.open()
        snapshot = c.snapshot("Fixture-A")
        c.command(write(snapshot))
        fixture.send_signal(sig)
        expected = dict(A="", B="hold-目标") if sig == signal.SIGUSR1 else dict(A="hold-目标", B="")
        until(lambda: readback() == expected)
        c.confirm()
        assert "StaleTarget" in c.end(False)
        assert readback() == expected
        assert not record.read_bytes()
        dispatches(2)
    print("PASS destroyed window and reparented control, no additional dispatch")

    c = Console(args)
    c.open()
    snap = c.snapshot("Fixture-A")
    assert snap["elements"]
    assert c.op('set 1 "Fresh ✓"') == {"completed": {}}
    assert readback() == dict(A="Fresh ✓", B="")
    assert c.op("close") == {"completed": {}}
    c.end()
    assert not helpers() and not record.read_bytes()
    assert list(record.parent.iterdir()) == [record]
    dispatches(3)
    print("PASS fresh inventory, new grant, delivered receipt, shutdown and cleanup")

    index = until(windows).index("Fixture-B")
    subprocess.run(["/embedded", str(fixture.pid), str(index)], check=True, timeout=15,
                   env=dict(TALOS_DISPOSABLE_GTK="embedded-session", PATH="/absent",
                            DBUS_SESSION_BUS_ADDRESS=os.environ["DBUS_SESSION_BUS_ADDRESS"]))
    assert readback() == dict(A="Fresh ✓", B="Rust ✓")
    dispatches(4)
    print("PASS Rust embedding in one process and independent GTK readback", digest)

    c = Console(args)
    c.open()
    c.snapshot("Fixture-A")
    c.command('set 1 "cancel"')
    c.expect(b"decline > ")
    os.kill(c.child, signal.SIGINT)
    assert "interrupted" in c.end(False)
    assert not helpers() and not record.read_bytes()
    dispatches(4)
    print("PASS cancellation before approval with no input and confirmed cleanup")

    model_turn(args, until(windows).index("Fixture-B"))
    assert readback() == dict(A="Fresh ✓", B="Model 目标✓")
    assert not helpers() and not record.read_bytes()
    dispatches(5)
    print("PASS local HTTP provider, only Computer exposed, five approvals and one replacement")


with reports.open("w") as sink, subprocess.Popen(
    ["python3", "/fixture/same-app.py"], stdout=sink,
    env=os.environ | {"TALOS_DISPOSABLE_GTK": "hold-reply"},
) as fixture:
    monitor = None
    try:
        qualify()
    finally:
        if monitor:
            monitor.terminate()
            monitor.wait(timeout=3)
        fixture.terminate()
        fixture.send_signal(signal.SIGCONT)
        fixture.wait(timeout=3)
