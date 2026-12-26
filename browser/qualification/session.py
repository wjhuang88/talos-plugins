"""Exercise a locally built helper on private pipes. Browser use requires --chromium."""

import argparse
from array import array
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import re
import select
import subprocess
import tempfile
import termios
import time

DOMAIN = "talos.browser.executor/v2"
SESSION = "123456789abcdef0123456789abcdef0"
MAX = 16384
HELLO = dict(type="hello", session=SESSION, major=1, minor=0, capability="browser", max_frame=MAX)
STOP = dict(type="stop", session=SESSION)
DISABLED = dict(operation="tab-new")
VARIANTS = ("replace", "origin", "lost")
ORIGINS = ("http://127.0.0.1:18080", "http://127.0.0.1:18080", "http://127.0.0.1:18081")


def require(condition, what):
    if not condition:
        raise ValueError(what)


def compact(value):
    return json.dumps(value, separators=(",", ":"))


def frame(value, size=None):
    data = value if isinstance(value, bytes) else compact(value).encode()
    if size is not None:
        require(len(data) <= size, "incorrect test frame size")
        data = data.ljust(size)
    return len(data).to_bytes(4, "big") + data


def request(index, command, timeout=30000):
    return dict(type="request", session=SESSION, id=index, timeout_ms=timeout,
                payload=compact(dict(domain=DOMAIN, command=command)))


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate response field")
    return dict(pairs)


def require_eof(stream):
    require(select.select([stream], [], [], 1)[0], "helper pipe still open")
    require(not os.read(stream.fileno(), 1), "trailing output")


class Session:
    def __init__(self, process):
        self.p = process
        self.sequence = 0

    def send(self, data):
        self.p.stdin.write(data)
        self.p.stdin.flush()

    def receive(self, limit=MAX, seconds=31):
        end = time.monotonic() + seconds

        def read(size):
            data = b""
            while len(data) < size:
                require(select.select([self.p.stdout], [], [], max(0, end - time.monotonic()))[0],
                        "helper timeout")
                part = os.read(self.p.stdout.fileno(), size - len(data))
                require(part, "early end of helper output")
                data += part
            return data

        size = int.from_bytes(read(4), "big")
        require(0 < size <= limit, "unexpected response length")
        return json.loads(read(size).decode(), object_pairs_hook=unique)

    def no_browser(self):
        path = Path(f"/proc/{self.p.pid}/task/{self.p.pid}/children")
        require(not path.read_bytes().strip(), "unexpected child process")

    def ready(self):
        self.send(frame(HELLO, 1024))
        require(self.receive(1024, 4) == HELLO | {"type": "ready"}, "wrong handshake")
        self.no_browser()

    def finish(self, success=False):
        code = self.p.wait(timeout=5)
        require(code == (0 if success else 1), "unexpected process outcome")
        require_eof(self.p.stderr)
        require_eof(self.p.stdout)

    def stop(self, eof=False):
        self.send(frame(STOP))
        if eof:
            self.p.stdin.close()
        require(self.receive(seconds=4) == STOP | {"type": "stopped"}, "wrong shutdown")
        self.finish(True)

    def call(self, command, kind, *, raw=None, size=None):
        self.sequence += 1
        message = request(self.sequence, command)
        if raw is not None:
            message["payload"] = raw
        self.send(frame(message, size))
        response = self.receive()
        payload = response.pop("payload")
        require(response == dict(type="error" if kind == "Failure" else "result",
                                 id=self.sequence, session=SESSION), "wrong reply envelope")
        require(0 < len(payload.encode()) <= MAX, "incorrect reply length")
        body = json.loads(payload, object_pairs_hook=unique)
        result = body.pop("output")
        require(body == dict(domain=DOMAIN) and result["kind"] == kind, "unexpected reply")
        return result


@contextmanager
def helper(path, binary="/usr/lib/chromium/chromium", *, extra=(), env=None, group=True):
    with tempfile.TemporaryDirectory() as home:
        with subprocess.Popen(
            [path, "--fixture", "--chromium", binary, *extra],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=home, start_new_session=group, env=dict(HOME=home, TMPDIR=home) | (env or {}),
        ) as proc:
            try:
                yield Session(proc)
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait(timeout=5)
        require(not list(Path(home).iterdir()), "helper left temporary files")


def offline(path):
    """All decoded requests are refusals. No admitted tab-list on this path."""
    for options in [dict(extra=["--anything"]), dict(binary="/bin/sh"),
                    dict(env={"OTHER": "1"}), dict(env={"TMPDIR": "/tmp"}), dict(group=False)]:
        with helper(path, **options) as h:
            h.finish()
    for eof in [False, True]:
        with helper(path) as h:
            h.ready()
            h.stop(eof)
    for invalid in [
        frame(HELLO, 1025), frame(b""), frame(b"\xff"), frame(b"[]"),
        frame(compact(HELLO).replace("{", '{"m\\u0061jor":1,').encode()),
        frame(compact(HELLO).encode() + b"{}"), frame(STOP), frame(HELLO) + frame(STOP),
        *(frame(HELLO | change) for change in [
            dict(session="0" * 32), dict(session="A" * 32), dict(session="a" * 31),
            dict(minor=1), dict(major=True), dict(capability="computer"),
            dict(max_frame=65536), dict(max_frame=1024), dict(extra=0),
        ]),
    ]:
        with helper(path) as h:
            h.send(invalid)
            h.finish()

    first = request(1, DISABLED)
    for invalid in [
        frame(HELLO), frame(first) + frame(request(2, DISABLED)),
        frame(first) + frame(dict(type="cancel", session=SESSION, id=1, reason="cancelled")),
        frame(STOP) + b"x", frame(STOP | dict(session="a" * 32)), frame(b"{}"),
        (MAX + 1).to_bytes(4, "big"), frame(b""), frame(b"\xff"), frame(b"[]"),
        *(frame(first | change) for change in [
            dict(id=0), dict(id=2), dict(id=-1), dict(id=1.0), dict(id=True), dict(timeout_ms=0),
            dict(timeout_ms=30001), dict(session="a" * 32), dict(payload={}), dict(payload=""),
        ]),
    ]:
        with helper(path) as h:
            h.ready()
            h.send(invalid)
            h.finish()

    for invalid in [b"", b"\x00\x00", frame(first)[:-1]]:
        with helper(path) as h:
            h.ready()
            h.send(invalid)
            h.p.stdin.close()
            h.finish()
    with helper(path) as h:
        h.ready()
        h.p.stdout.close()
        require(h.p.wait(timeout=5) == 1, "ignored output loss")
        require_eof(h.p.stderr)
    with helper(path) as h:
        h.ready()
        raw = first["payload"].replace('"operation":', '"oper\\u0061tion":"tab-new","operation":')
        require(h.call(None, "Failure", raw=raw)["code"] == "InvalidRequest", "duplicate command")
        for i in range(31):
            require(h.call(DISABLED, "Failure", size=MAX if i == 0 else None) ==
                    dict(kind="Failure", operation="tab-new", code="UnsupportedOperation",
                         outcome="notExecuted"), "unexpected command admission")
        h.no_browser()
        h.send(frame(request(33, DISABLED)))
        h.finish()
    with helper(path) as h:
        h.ready()
        h.call(DISABLED, "Failure")
        h.send(frame(first))
        h.finish()
    with helper(path) as h:
        h.ready()
        slow = frame(request(1, DISABLED, timeout=1))
        h.send(slow[:-1])
        # Establish that the peer has consumed the prefix. Withhold the
        # last byte until the request's 1 ms deadline has definitely passed.
        queued = array("i", [1])
        end = time.monotonic() + 2
        while queued[0]:
            require(time.monotonic() < end, "helper did not read the prefix")
            fcntl.ioctl(h.p.stdin, termios.FIONREAD, queued, True)
        time.sleep(0.01)
        h.send(slow[-1:])
        h.finish()
    print("PASS offline invocation, framing, bounds, ordering, cancellation, EOF and idle shutdown")


def validate_refs(refs, public):
    # The public shape is a check on the particular I420 consumer under test.
    # Internal calls carry only the separate 32-hex helper identifiers.
    pattern = r"[a-f0-9]{32}_[1-9][0-9]*" if public else r"[a-f0-9]{32}"
    require(all(isinstance(r, str) and re.fullmatch(pattern, r) and int(r[:32], 16)
                for r in refs) and len(set(refs)) == len(refs), "reference format")


def select_frame(h, *, public=False, previous=None):
    tabs = h.call(dict(operation="tab-list"), "Tabs")
    tab = tabs["entries"][0]["tabRef"]
    require(tabs == dict(kind="Tabs", entries=[dict(tabRef=tab, origin=ORIGINS[0])],
                         truncated=False), "unexpected tab inventory")
    validate_refs([tab], public)
    require(previous is None or previous[0]["tabRef"] == tab, "changed tab")
    frames = h.call(dict(operation="frame-tree", tabRef=tab), "Frames")
    ids = [e["frameRef"] for e in frames["entries"]]
    require(len(ids) == 3, "frame set")
    expected = [dict(frameRef=f, parentFrameRef=ids[0] if i else None, origin=ORIGINS[i],
                     readiness="Ready") for i, f in enumerate(ids)]
    require(frames == dict(kind="Frames", entries=expected, truncated=False), "frame inventory")
    validate_refs([tab, *ids], public)
    targets = [dict(tabRef=tab, frameRef=f) for f in ids]
    require(previous is None or targets == previous, "changed frames")
    return targets, snapshot(h, targets, 2, public=public)


def snapshot(h, targets, index, *, public):
    target = targets[index]
    snap = h.call(dict(operation="snapshot", **target), "Snapshot")
    node = snap["nodes"][0]
    button = dict(role="button", name="Increment", states=[], parentElementRef=None,
                  elementRef=node["elementRef"])
    require(snap == dict(kind="Snapshot", snapshotRef=snap["snapshotRef"], nodes=[button],
                         truncated=False), "unexpected projection")
    validate_refs([target["tabRef"], *(t["frameRef"] for t in targets),
                   snap["snapshotRef"], node["elementRef"]], public)
    return dict(operation="click", snapshotRef=snap["snapshotRef"],
                elementRef=node["elementRef"], **target)


def counters(h, targets, expected):
    for target, count in zip(targets, expected, strict=True):
        require(h.call(dict(operation="read", **target), "Read") ==
                dict(kind="Read", text=f"Counter: {count}", truncated=False), "counter mismatch")


def live(path, binary, variant):
    with helper(path, binary) as h:
        h.ready()
        targets, click = select_frame(h)
        if variant:
            lost = variant == "lost"
            require(h.call(click, "Failure") == dict(
                kind="Failure", operation="click",
                code="IndeterminateExecution" if lost else "ContextUnavailable",
                outcome="unknown" if lost else "notExecuted"), "expected terminal refusal")
            h.finish()
            print(f"PASS qualification-only {variant} after cross-origin snapshot")
            return

        counters(h, targets, [0, 0, 0])
        require(h.call(click | targets[1], "Failure")["outcome"] == "notExecuted", "wrong frame")
        counters(h, targets, [0, 0, 0])
        require(h.call(click, "Ack") == dict(kind="Ack", operation="click", status="ok"), "click")
        require(h.call(click, "Failure")["outcome"] == "notExecuted", "replay")
        counters(h, targets, [0, 0, 1])
        h.stop()
    print("PASS normal three-frame session, one increment, no replay and clean stop")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("helper", type=Path)
    parser.add_argument("--chromium", type=Path)
    parser.add_argument("--variant", choices=VARIANTS)
    opts = parser.parse_args()
    if opts.variant and not opts.chromium:
        parser.error("the test variant requires an explicit Chromium")
    if opts.chromium:
        live(opts.helper.absolute(), opts.chromium, opts.variant)
    else:
        offline(opts.helper.absolute())
