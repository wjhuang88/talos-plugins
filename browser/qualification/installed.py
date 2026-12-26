"""Verify only the four locally built I002 fixtures in a disposable Linux PTY."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import tempfile
import tomllib

from console import terminal
from lifecycle import children, disconnect, io_totals, observe, pause_browser, process, until
from session import ORIGINS, compact, counters, require, select_frame, unique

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


def setup(tty, digest, allow):
    details, answer = challenge(tty)
    expected = ("Run the selected native Browser helper with your account privileges for this session?\n"
                f"SHA-256 {digest}\nVerify the build independently. Setup grants no browser operation.")
    require(details == expected.encode() and not children(tty.pid), "incorrect setup or early launch")
    tty.line(answer if allow else b"")


def inspect(tty, data, binary):
    # The CLI unlinks its staged image immediately. Compare the live
    # executable to the entry inside the already pinned archive.
    owned = children(tty.pid)
    require(len(owned) == 1, "expected one helper and no browser")
    pid, = owned
    root = process(pid)
    length = int.from_bytes(data[8:12], "little")
    manifest = tomllib.loads(data[16:16 + length].decode())
    component, = manifest["components"]
    with (root / "exe").open("rb") as executable:
        digest = file_digest(executable, "sha256").hexdigest()
    require(component["digest"] == "sha256:" + digest, "unexpected running helper")
    stage = (root / "cwd").readlink()
    require(stage.parent == Path("/tmp") and stage.name.startswith("talos-browser-")
            and stage.stat().st_uid == os.getuid() and stage.stat().st_mode & 0o777 == 0o700
            and not list(stage.iterdir()), "unexpected private staging")
    args = (root / "cmdline").read_bytes().split(b"\0")
    require(args == [os.fsencode(stage / "helper"), b"--fixture", b"--chromium",
                     os.fsencode(binary), b""], "incorrect helper arguments")
    env = (root / "environ").read_bytes().split(b"\0")
    require(sorted(env) == [b"", b"HOME=" + os.fsencode(stage), b"TMPDIR=" + os.fsencode(stage)],
            "unexpected helper environment")
    require((root / "fd/2").readlink() == Path("/dev/null"), "helper stderr")
    return pid, stage


def result(data, *, terminal_failure=False):
    # Never log prompt text, grants, references or unexpected bytes.
    require(b"to approve once" not in data, "unexpected extra grant")
    lines = data.splitlines()
    require(lines and lines[0].startswith(b"{") and (len(lines) == 1 or terminal_failure)
            and not any(row.strip().startswith(b"{") for row in lines[1:]), "expected one receipt")
    def reject_number(_):
        raise ValueError("numeric field outside fixture output")

    return json.loads(lines[0], object_pairs_hook=unique, parse_int=reject_number,
                      parse_float=reject_number, parse_constant=reject_number)


class Installed:
    def __init__(self, tty, data, binary):
        self.tty = tty
        require(b"Browser ready." in tty.expect(PROMPT), "session did not start")
        self.pid, self.stage = inspect(tty, data, binary)
        self.origins = {}

    def begin(self, command, *, refused=False, decline=False):
        # An idle helper has no other input. Require unchanged I/O counters
        # while awaiting a grant and after every host-side refusal.
        before = io_totals(self.pid)
        self.tty.line(compact(dict(protocolVersion=2, **command)).encode())
        if not refused:
            details, code = challenge(self.tty)
            if command == LIST:
                expected = ("List tabs (tab-list). The first approval starts one isolated test tab "
                            f"at {ORIGINS[0]}.")
                require(details == expected.encode(), "tab scope")
            else:
                expected = command | dict(topOrigin=ORIGINS[0])
                if "frameRef" in command:
                    expected["frameOrigin"] = self.origins[command["frameRef"]]
                if command["operation"] == "click":
                    expected["button"] = "Increment"
                require(details.startswith(b"Browser approval\n")
                        and json.loads(details.split(b"\n", 1)[1], object_pairs_hook=unique)
                        == expected, "incorrect permission scope")
            require(io_totals(self.pid) == before, "premature dispatch")
            self.tty.line(b"" if decline else code)
        if refused or decline:
            failure = result(self.tty.expect(PROMPT))
            allowed = {"PermissionDenied"} if decline else {
                "InvalidReference", "StaleElementReference", "UnsupportedOperation",
            }
            require(failure["code"] in allowed and failure == dict(
                kind="Failure", outcome="notExecuted", operation=command["operation"],
                code=failure["code"]), "unexpected host refusal")
            require(io_totals(self.pid) == before, "host refusal reached the helper")
        return before

    def call(self, command, kind):
        received, written = self.begin(command)
        output = result(self.tty.expect(PROMPT, seconds=33))
        now = io_totals(self.pid)
        require(now[0] > received and now[1] > written and output["kind"] == kind,
                "missing approved exchange")
        if kind == "Frames":
            self.origins = {entry["frameRef"]: entry["origin"] for entry in output["entries"]}
        return output

    def stop(self):
        self.tty.line(b"quit")
        require(b"Browser session stopped." in self.tty.finish(0), "incomplete shutdown")

    def terminal_click(self, click, case, browser, handle):
        if case == "disconnect":
            disconnect(handle)
        if case == "cancel":
            pause_browser(browser, handle)
        received, written = self.begin(click)
        if case == "cancel":
            # Interrupt after the helper has consumed click payload bytes.
            until(lambda: io_totals(self.pid)[0] > received + 4)
            require(io_totals(self.pid)[1] == written, "unexpected early reply")
            require(os.write(self.tty.fd, b"\x03") == 1, "terminal interruption")
        end = self.tty.finish(1)
        unknown = case in ("cancel", "lost")
        require(PROMPT not in end and result(end, terminal_failure=True) == dict(
            kind="Failure", operation="click",
            code="IndeterminateExecution" if unknown else "ContextUnavailable",
            outcome="unknown" if unknown else "notExecuted"), "unexpected terminal result")


def normal(host, targets, old):
    renewed, click = select_frame(host, public=True)
    require(targets == renewed and old["snapshotRef"] != click["snapshotRef"]
            and old["elementRef"] != click["elementRef"], "unstable inventory or reused snapshot")
    host.begin(old, refused=True)
    host.begin(click | targets[1], refused=True)
    host.begin(click, decline=True)
    counters(host, targets, [0, 0, 0])
    require(host.call(click, "Ack") == dict(kind="Ack", operation="click", status="ok"), "ack")
    host.begin(click, refused=True)
    counters(host, targets, [0, 0, 1])
    host.stop()


def exercise(cli, binary, checked):
    with tempfile.TemporaryDirectory() as directory:
        package = Path(directory) / ARCHIVE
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
            with terminal(command) as tty:
                setup(tty, digest, case != "decline")
                if case == "decline":
                    require(b"setup declined" in tty.finish(0), "unexpected setup acceptance")
                elif case == "withdraw":
                    end = tty.finish(1)
                    require(PROMPT not in end and b"verified local talos-browser" in end,
                            "withdrawn package selectable")
                else:
                    host = Installed(tty, data, binary)
                    if name == "normal":
                        host.begin(LIST, decline=True)
                        require(not children(host.pid), "browser on denied tab-list")
                    targets, click = select_frame(host, public=True)
                    with observe(host.pid, binary) as (browser, handle):
                        if case in ("normal", "restore"):
                            normal(host, targets, click)
                        else:
                            host.terminal_click(click, case, browser, handle)
                    require(not host.stage.exists(), "staging directory remained")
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
    exercise(args.talos, args.chromium, packages(args.packages))


if __name__ == "__main__":
    main()
