"""Verify only the four locally built I002 fixtures in a disposable Linux PTY."""

import argparse
from contextlib import ExitStack, closing
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import tempfile
import tomllib

from console import terminal
from lifecycle import (children, disconnect, io_totals, notifications, observe,
                       pause_browser, process, until)
from session import ORIGINS, compact, counters, require, select_frame, snapshot, unique

ARCHIVE = "talos-browser-0.1.0-x86_64-unknown-linux-musl.tbnd"
# Whole-file pins from the B5 receiving record. Never authorize a new
# package on the strength of a digest found beside that file.
PINS = {
    "normal": "3acdfc651254bed054868e5444893be3ca4b8c434533ccd2e1ea27d38dc637a7",
    "replace": "1134d3722cb051a222eea987f418d253aefb1e610c0f6e81a2bfea3e3334ef45",
    "origin": "a2e9316f97806619d70453d43574fd9924cc02793f4a8be58f93f7af9dac8937",
    "lost": "e8bbf003fe0a5efab7a77c3121cd8013bfb1584a4c1ba993977907ef14d189d8",
}
PROMPT = b"browser > "
LIST = dict(operation="tab-list")
READY = (b"Browser ready. Enter one v2 JSON request or quit. Each operation needs a new approval.\n"
         b'Start with {"protocolVersion":2,"operation":"tab-list"}\n')
REFUSED = b"Error: Browser helper refused the operation. Session ended\n"
INTERRUPTED = b"Error: Browser outcome unknown. Do not retry\n"
WITHDRAWN = b"Error: Browser requires a verified local talos-browser 0.1.0 static musl package\n"
ACCESS, MODIFY = 1, 2  # inotify IN_ACCESS, IN_MODIFY
DISPATCH = {(0, MODIFY), (0, ACCESS)}
EXCHANGE = DISPATCH | {(1, MODIFY), (1, ACCESS)}


def packages(directory):
    checked = {}
    for name, pin in PINS.items():
        base = directory if name == "normal" else directory / "qualification" / name
        path = base / ARCHIVE
        require(path.is_file() and not path.is_symlink(), "missing I002 package")
        with path.open("rb") as stream:
            data = stream.read(400001)
        require(len(data) <= 400000 and sha256(data).hexdigest() == pin, "unreviewed package")
        checked[name] = data
    return checked


def challenge(tty):
    details = tty.expect(b"decline > ")
    match = re.fullmatch(rb"(.+)\nType ([0-9a-f]{8}) to approve once, or press Enter to ",
                         details, re.DOTALL)
    require(match and details.count(b"Type ") == 1, "unexpected approval")
    return match.groups()


def setup(tty, image, digest, allow):
    details, answer = challenge(tty)
    expected = ("Run the selected native Browser helper with your account privileges for this session?\n"
                f"SHA-256 {digest}\nVerify the build independently. Setup grants no browser operation.")
    require(details == expected.encode() and not children(tty.pid), "incorrect setup or early launch")
    require(os.path.samefile(process(tty.pid) / "exe", image), "incorrect running CLI")
    tty.line(answer if allow else b"")


def inspect(tty, data, binary, observations):
    # The CLI unlinks its staged image immediately. Compare the live
    # executable to the entry inside the already pinned archive.
    owned = children(tty.pid)
    require(len(owned) == 1, "expected one helper and no browser")
    pid, = owned
    root = process(pid)
    observations.callback(until, lambda: not root.exists())
    length = int.from_bytes(data[8:12], "little")
    manifest = tomllib.loads(data[16:16 + length].decode())
    component, = manifest["components"]
    with (root / "exe").open("rb") as executable:
        digest = file_digest(executable, "sha256").hexdigest()
    require(component["digest"] == "sha256:" + digest, "unexpected running helper")
    stage = (root / "cwd").readlink()
    require(stage.parent == Path("/tmp") and stage.name.startswith("talos-browser-")
            and not stage.is_symlink() and stage.stat().st_uid == os.getuid()
            and stage.stat().st_mode & 0o777 == 0o700, "unexpected private staging")
    observations.callback(until, lambda: not os.path.lexists(stage))
    require(not list(stage.iterdir()), "unexpected staged file")
    args = (root / "cmdline").read_bytes().split(b"\0")
    require(args == [os.fsencode(stage / "helper"), b"--fixture", b"--chromium",
                     os.fsencode(binary), b""], "incorrect helper arguments")
    env = (root / "environ").read_bytes().split(b"\0")
    require(sorted(env) == [b"", b"HOME=" + os.fsencode(stage), b"TMPDIR=" + os.fsencode(stage)],
            "unexpected helper environment")
    require((root / "fd/2").readlink() == Path("/dev/null"), "helper stderr")
    return pid


def pipe_activity(events, expected):
    # Record directions, never bytes. A queued request still generates MODIFY,
    # even if the helper has not consumed it. A crash before the qualification
    # assertions finish cannot produce a reply write followed by a host read.
    observed = set()

    def complete():
        for channel, mask in events():
            observed.update((channel, flag) for flag in (MODIFY, ACCESS) if mask & flag)
        require(observed <= expected, "unexpected private pipe activity")
        return observed == expected

    until(complete)


def result(data, diagnostic=b""):
    # Never log prompt text, grants, references or unexpected bytes.
    line, newline, tail = data.partition(b"\n")
    require(newline and line.startswith(b"{") and line.endswith(b"}") and tail == diagnostic,
            "expected one receipt and matching diagnostic")

    def reject_number(_):
        raise ValueError("numeric field outside fixture output")

    return json.loads(line, object_pairs_hook=unique, parse_int=reject_number,
                      parse_float=reject_number, parse_constant=reject_number)


class Installed:
    def __init__(self, tty, data, binary, observations):
        self.tty = tty
        self.binary = binary
        self.observations = observations
        self.browser = None
        require(tty.expect(PROMPT) == READY, "session did not start")
        self.pid = inspect(tty, data, binary, observations)
        pipes = {fd: process(self.pid) / "fd" / str(fd) for fd in (0, 1)}
        require(all(str(p.readlink()).startswith("pipe:[") for p in pipes.values()), "pipes")
        self.events = observations.enter_context(notifications(pipes, ACCESS | MODIFY))

    def begin(self, command, *, rejection=None, decline=False):
        pipe_activity(self.events, set())
        before = io_totals(self.pid)
        self.tty.line(compact(dict(protocolVersion=2, **command)).encode())
        if rejection is None:
            details, code = challenge(self.tty)
            if command == LIST:
                expected = ("List tabs (tab-list). The first approval starts one isolated test tab "
                            f"at {ORIGINS[0]}.")
                require(details == expected.encode(), "tab scope")
            else:
                expected = command | dict(topOrigin=ORIGINS[0])
                if "frameRef" in command:
                    expected["frameOrigin"] = ORIGINS[self.ids.index(command["frameRef"])]
                if command["operation"] == "click":
                    expected["button"] = "Increment"
                require(details.startswith(b"Browser approval\n")
                        and json.loads(details.split(b"\n", 1)[1], object_pairs_hook=unique)
                        == expected, "incorrect permission scope")
            pipe_activity(self.events, set())
            require(io_totals(self.pid) == before, "premature dispatch")
            self.tty.line(b"" if decline else code)
        if rejection is not None or decline:
            failure = result(self.tty.expect(PROMPT))
            require(failure == dict(
                kind="Failure", outcome="notExecuted", operation=command["operation"],
                code="PermissionDenied" if decline else rejection), "unexpected host refusal")
            pipe_activity(self.events, set())
            require(io_totals(self.pid) == before, "host refusal reached the helper")
        return before

    def call(self, command, kind):
        received, written = self.begin(command)
        packet = self.tty.expect(PROMPT, seconds=33)
        if kind == "Tabs" and self.browser is None:
            self.browser, self.handle = self.observations.enter_context(observe(self.pid, self.binary))
        pipe_activity(self.events, EXCHANGE)
        output = result(packet)
        now = io_totals(self.pid)
        require(now[0] > received and now[1] > written and output["kind"] == kind,
                "missing approved exchange")
        if kind == "Frames":
            self.ids = [entry["frameRef"] for entry in output["entries"]]
        return output

    def stop(self):
        pipe_activity(self.events, set())
        self.tty.line(b"quit")
        require(self.tty.finish(0, launched=True) == b"Browser session stopped.\n",
                "incomplete shutdown")
        pipe_activity(self.events, EXCHANGE)

    def terminal_click(self, click, case):
        if case == "disconnect":
            disconnect(self.handle)
        if case == "cancel":
            pause_browser(self.browser, self.handle)
        received, written = self.begin(click)
        if case == "cancel":
            # Interrupt after the helper has consumed click payload bytes.
            until(lambda: io_totals(self.pid)[0] > received + 4)
            require(io_totals(self.pid)[1] == written, "unexpected early reply")
            require(os.write(self.tty.fd, b"\x03") == 1, "terminal interruption")
        end = self.tty.finish(1, launched=True)
        verify_terminal(case, end, self.events)


def verify_terminal(case, end, events):
    # Both lost and interrupted have an unknown outcome. Only the former
    # requires a helper response after its internal CDP assertions.
    require(case in ("cancel", "lost", "replace", "origin", "disconnect"), "unknown test")
    pipe_activity(events, DISPATCH if case == "cancel" else EXCHANGE)
    unknown = case in ("cancel", "lost")
    require(result(end, INTERRUPTED if unknown else REFUSED) == dict(
        kind="Failure", operation="click",
        code="IndeterminateExecution" if unknown else "ContextUnavailable",
        outcome="unknown" if unknown else "notExecuted"), "unexpected terminal result")


def unsupported(click):
    # Syntactically valid v2 operations outside the fixed five. Never
    # answer an approval prompt for these, including one for the fixture URL.
    tab = dict(tabRef=click["tabRef"])
    frame = dict(frameRef=click["frameRef"], **tab)
    for op in ("tab-new", "window-close"):
        yield dict(operation=op)
    yield dict(operation="wait-milliseconds", milliseconds=1)
    for op in ("tab-close", "tab-switch"):
        yield dict(operation=op, **tab)
    yield dict(operation="open", url=ORIGINS[0] + "/", **tab)
    yield dict(operation="press", key="Enter", **frame)
    yield dict(operation="scroll", direction="down", **frame)
    for op in ("current-url", "screenshot"):
        yield dict(operation=op, **frame)
    for op in ("hover", "check", "uncheck", "wait-for-element", "fill", "select"):
        extra = {"fill": dict(text="test-only"), "select": dict(option="test-only")}.get(op, {})
        yield click | dict(operation=op) | extra


def normal(host, targets, old):
    sibling = snapshot(host, targets, 1, public=True)
    _, click = select_frame(host, public=True, previous=targets)
    require(old["snapshotRef"] != click["snapshotRef"]
            and old["elementRef"] != click["elementRef"], "reused snapshot")
    for command in unsupported(click):
        host.begin(command, rejection="UnsupportedOperation")
    host.begin(old, rejection="InvalidReference")
    host.begin(click | targets[1], rejection="InvalidReference")
    host.begin(click, decline=True)
    counters(host, targets, [0, 0, 0])
    root = snapshot(host, targets, 0, public=True)
    for action, counts in [(click, [0, 0, 1]), (sibling, [0, 1, 1]), (root, [1, 1, 1])]:
        require(host.call(action, "Ack") == dict(kind="Ack", operation="click", status="ok"), "ack")
        host.begin(action, rejection="InvalidReference")
        counters(host, targets, counts)
    host.stop()


def exercise(cli, image, binary, checked):
    with tempfile.TemporaryDirectory() as directory:
        package = Path(directory) / ARCHIVE
        home = Path(directory) / "home"
        home.mkdir(mode=0o700)
        for case in ("decline", "normal", "withdraw", "restore", "replace", "origin", "lost",
                     "disconnect", "cancel"):
            name = case if case in PINS else "normal"
            digest, data = PINS[name], checked[name]
            # Only touch copies in this fresh directory. Keep the source packages intact.
            if case == "withdraw":
                package.unlink()
            else:
                package.write_bytes(data)
            command = [cli, "browser", "session", "--bundle", package, "--sha256", digest,
                       "--chromium", binary]
            # On assertion failure hang up the CLI first, then check resources
            # already identified. Browser observation starts at the first Tabs prompt.
            with closing(ExitStack()) as observations, terminal(command, image, home) as tty:
                setup(tty, image, digest, case != "decline")
                if case == "decline":
                    require(tty.finish(0, launched=False) == b"Browser setup declined.\n",
                            "unexpected setup acceptance")
                elif case == "withdraw":
                    require(tty.finish(1, launched=False) == WITHDRAWN, "withdrawn package selectable")
                else:
                    host = Installed(tty, data, binary, observations)
                    if name == "normal":
                        host.begin(LIST, decline=True)
                        require(not children(host.pid), "browser on denied tab-list")
                    targets, click = select_frame(host, public=True)
                    if case in ("normal", "restore"):
                        normal(host, targets, click)
                    else:
                        host.terminal_click(click, case)
            print("PASS installed Browser", case, digest, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", type=Path, help="local output of build_browser.py --with-qualification")
    parser.add_argument("--talos", required=True, type=Path, help="absolute path to trusted installed CLI")
    parser.add_argument("--talos-sha256", required=True, help="independently verified CLI digest")
    parser.add_argument("--chromium", required=True, type=Path)
    args = parser.parse_args()
    require(os.geteuid() != 0 and args.talos.is_absolute() and args.talos.is_file()
            and not args.talos.is_symlink(), "expected unprivileged local CLI")
    require(str(args.chromium) in ("/opt/google/chrome/chrome", "/usr/lib/chromium/chromium"),
            "unexpected system browser")
    with args.talos.open("rb") as executable:
        require(file_digest(executable, "sha256").hexdigest() == args.talos_sha256,
                "unexpected CLI digest")
        exercise(args.talos, executable.fileno(), args.chromium, packages(args.packages))


if __name__ == "__main__":
    main()
