"""Exercise shutdown of an explicitly built private Linux fixture. Requires pidfds."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import select
import signal
import time

from session import SESSION, frame, helper, request, require, select_frame


def process(pid):
    return Path("/proc") / str(pid)


def children(pid):
    # Linux lists children per thread. A short-lived renderer can disappear
    # between the directory scan and the read.
    pending = [pid]
    seen = set()
    while pending:
        parent = pending.pop()
        for file in (process(parent) / "task").glob("*/children"):
            try:
                found = set(map(int, file.read_text().split()))
            except FileNotFoundError:
                continue
            pending.extend(found - seen)
            seen.update(found)
    return seen


def until(condition):
    end = time.monotonic() + 5
    while not condition():
        require(time.monotonic() < end, "fixture state deadline")
        time.sleep(0.01)


def io_totals(pid):
    fields = dict(line.split(": ") for line in (process(pid) / "io").read_text().splitlines())
    return int(fields["rchar"]), int(fields["wchar"])


def fixture_browser(owned, binary):
    candidates = []
    for child in owned:
        try:
            args = (process(child) / "cmdline").read_bytes().split(b"\0")
        except FileNotFoundError:
            continue
        if (args[0] == os.fsencode(binary) and b"--remote-debugging-pipe" in args
                and not any(arg.startswith(b"--type=") for arg in args)):
            require(b"--no-sandbox" not in args and b"--user-data-dir=/tmp/profile" in args,
                    "unexpected browser flags")
            candidates.append(child)
    require(len(candidates) == 1, "expected one owned Chromium browser")
    return candidates[0]


def isolation(owner, browser):
    require(os.getpgid(owner) == owner and os.getsid(owner) == owner, "expected a private session")
    root = process(browser)
    profile = root / "root/tmp/profile"
    require(profile.is_dir() and profile.stat().st_dev != Path("/tmp").stat().st_dev,
            "expected an isolated profile")
    for name in ["net", "pid", "mnt"]:
        require(os.readlink(root / "ns" / name) != os.readlink(process(owner) / "ns" / name),
                "unexpected shared namespace")
    pipes = {os.readlink(process(owner) / "fd" / fd) for fd in ("0", "1")}
    require(len(pipes) == 2 and all(p.startswith("pipe:[") for p in pipes), "expected private pipes")
    for fd in (root / "fd").iterdir():
        try:
            require(os.readlink(fd) not in pipes, "browser inherited a host pipe")
        except FileNotFoundError:
            continue
    for name in ["tcp", "tcp6"]:
        path = root / "net" / name
        if name == "tcp6" and not path.exists():
            continue
        require(not any(row.split()[3] == "0A" for row in path.read_text().splitlines()[1:]),
                "unexpected browser listener")
    return profile


@contextmanager
def observe(owner, binary):
    owned = children(owner)
    browser = fixture_browser(owned, binary)
    # Address only this owned browser. A PID reused after termination cannot
    # receive a signal via the original pidfd.
    handle = os.pidfd_open(browser)
    try:
        require(browser in children(owner), "browser outside owned subtree")
        profile = isolation(owner, browser)
        yield browser, handle
        until(lambda: not any(process(pid).exists() for pid in owned | {owner}))
        require(not profile.exists(), "private profile still visible")
    finally:
        os.close(handle)


def pause_browser(browser, handle):
    signal.pidfd_send_signal(handle, signal.SIGSTOP)
    until(lambda: "\nState:\tT" in (process(browser) / "status").read_text())


def disconnect(handle):
    signal.pidfd_send_signal(handle, signal.SIGKILL)
    require(select.select([handle], [], [], 5)[0], "browser did not exit")


def interrupt(h, click, browser, handle, case):
    # Hold a real request's pre-dispatch document recheck. Verify consumption
    # of the entire input and absence of an answer before interrupting it.
    pause_browser(browser, handle)
    start, output = io_totals(h.p.pid)
    message = frame(request(h.sequence + 1, click, 500 if case == "timeout" else 5000))
    h.send(message)
    until(lambda: io_totals(h.p.pid)[0] >= start + len(message))
    require(io_totals(h.p.pid)[1] == output, "unexpected early output")
    if case == "cancel":
        h.send(frame(dict(type="cancel", session=SESSION, id=h.sequence + 1, reason="cancelled")))
    elif case == "pipelined":
        h.send(frame(request(h.sequence + 2, dict(operation="tab-list"))))
    elif case == "writer-closed":
        h.p.stdin.close()
    elif case == "reader-closed":
        h.p.stdout.close()
        require(h.p.wait(timeout=5) == 1 and not h.p.stderr.read(1), "unexpected reader loss")
        return
    else:
        require(case == "timeout", "unexpected interruption")
    h.finish()


def exercise(path, binary):
    cases = ("stop", "disconnect", "helper-death", "cancel", "pipelined",
             "writer-closed", "reader-closed", "timeout")
    for case in cases:
        with helper(path, binary) as h:
            h.ready()
            _, click = select_frame(h)
            with observe(h.p.pid, binary) as (browser, handle):
                if case == "stop":
                    h.call(click, "Ack")
                    h.stop(eof=True)
                elif case == "disconnect":
                    disconnect(handle)
                    require(h.call(click, "Failure") == dict(
                        kind="Failure", code="ContextUnavailable", operation="click",
                        outcome="notExecuted"), "disconnected click")
                    h.finish()
                elif case == "helper-death":
                    h.p.kill()
                    require(h.p.wait(timeout=5) == -signal.SIGKILL, "unexpected helper exit")
                else:
                    interrupt(h, click, browser, handle, case)
        print("PASS private fixture cleanup", case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("helper", type=Path)
    parser.add_argument("--chromium", required=True, type=Path)
    args = parser.parse_args()
    exercise(args.helper.absolute(), args.chromium)
