"""Offline checks for the terminal driver. No Talos binary, helper or browser."""

from contextlib import nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from console import Console, terminal
import installed
import lifecycle
from lifecycle import notifications, process
from session import ORIGINS, select_frame


class InstalledTests(unittest.TestCase):
    def test_private_terminal(self):
        program = r"""
test -t 0 && test -t 1 && test -t 2 && test "$PWD" = "$HOME" && test "$PWD" = "$TMPDIR" || exit 2
printf 'Test scope\nType 0a1b2c3d to approve once, or press Enter to decline > '
read -r response
test "$response" = 0a1b2c3d && printf 'accepted\n'
"""
        with open("/bin/sh", "rb") as image, terminal(["sh", "-c", program], image.fileno()) as tty:
            scope, answer = installed.challenge(tty)
            self.assertEqual(scope, b"Test scope")
            tty.line(answer)
            self.assertEqual(tty.finish(0, launched=False), b"accepted\n")

    def test_short_lived_child(self):
        with open("/bin/sh", "rb") as image:
            with terminal(["sh", "-c", "/bin/true && exit 0"], image.fileno()) as tty:
                with self.assertRaisesRegex(ValueError, "child activity"):
                    tty.finish(0, launched=False)

    def test_unexpected_prompt_bytes(self):
        for extra in [b"bad\rprompt", b"\x1b[31mprompt", b"promptprompt", b"promptmore"]:
            tty = object.__new__(Console)
            tty.fd, tty.buffer = 1, b""
            with patch("console.select.select", return_value=([1], [], [])), \
                    patch("console.os.read", return_value=extra), self.assertRaises(ValueError):
                tty.expect(b"prompt")

    def test_private_pipe_activity(self):
        read, write = os.pipe()
        try:
            paths = {0: process(os.getpid()) / "fd" / str(read)}
            with notifications(paths, installed.ACCESS | installed.MODIFY) as events:
                installed.pipe_activity(events, set())
                os.write(write, b"queued")
                with self.assertRaisesRegex(ValueError, "pipe activity"):
                    installed.pipe_activity(events, set())
                self.assertEqual(os.read(read, 6), b"queued")
                installed.pipe_activity(events, {(0, installed.ACCESS)})
                os.write(write, b"request")
                os.read(read, 7)
                # No reply after an early exit must never qualify as a lost effect.
                with patch("installed.until", lambda ready: self.assertFalse(ready())):
                    installed.pipe_activity(events, installed.EXCHANGE)
        finally:
            os.close(read)
            os.close(write)

    def test_refuse_before_next_grant(self):
        ref = "a" * 32
        for tab, ids in [("other", []), (ref + "_1", ["_2", "_2", "_3"]),
                         (ref + "_1", ["_1", "_2", "_3"])]:
            client = Mock()
            frames = [dict(frameRef=ref + suffix, parentFrameRef=ref + ids[0] if i else None,
                           origin=ORIGINS[i], readiness="Ready") for i, suffix in enumerate(ids)]
            client.call.side_effect = [
                dict(kind="Tabs", entries=[dict(tabRef=tab, origin=ORIGINS[0])], truncated=False),
                dict(kind="Frames", entries=frames, truncated=False),
            ]
            with self.assertRaisesRegex(ValueError, "reference format"):
                select_frame(client, public=True)
            self.assertEqual(client.call.call_count, 2 if ids else 1)

    def test_stable_refs_before_approval(self):
        ref = "a" * 32 + "_"
        entries = [dict(frameRef=ref + str(i + 2), parentFrameRef=ref + "2" if i else None,
                        origin=origin, readiness="Ready") for i, origin in enumerate(ORIGINS)]
        targets = [dict(tabRef=ref + "1", frameRef=e["frameRef"]) for e in entries]
        for changed_tab in (True, False):
            client = Mock()
            tab = ref + ("7" if changed_tab else "1")
            client.call.side_effect = [
                dict(kind="Tabs", entries=[dict(tabRef=tab, origin=ORIGINS[0])], truncated=False),
                dict(kind="Frames", entries=[*entries[:2], entries[2] | dict(frameRef=ref + "7")],
                     truncated=False),
            ]
            with self.assertRaisesRegex(ValueError, "changed tab" if changed_tab else "changed frames"):
                select_frame(client, public=True, previous=targets)
            self.assertEqual(client.call.call_count, 1 if changed_tab else 2)

    def test_terminal_receipts(self):
        for case in ["lost", "cancel", "replace", "origin", "disconnect"]:
            unknown = case in ["lost", "cancel"]
            reason = installed.INTERRUPTED if unknown else installed.REFUSED
            wrong = installed.REFUSED if unknown else installed.INTERRUPTED
            output = dict(kind="Failure", operation="click",
                          code="IndeterminateExecution" if unknown else "ContextUnavailable",
                          outcome="unknown" if unknown else "notExecuted")
            line = json.dumps(output).encode() + b"\n"
            events = installed.DISPATCH if case == "cancel" else installed.EXCHANGE
            installed.verify_terminal(case, line + reason, lambda: events)
            with self.assertRaises(ValueError):
                installed.verify_terminal(case, line + wrong, lambda: events)
            for change in (dict(kind="Ack"), dict(operation="read"), dict(code="InvalidRequest"),
                           dict(outcome="notExecuted" if unknown else "unknown")):
                other = json.dumps(output | change).encode() + b"\n"
                with self.assertRaisesRegex(ValueError, "unexpected terminal result"):
                    installed.verify_terminal(case, other + reason, lambda: events)

    def test_lost_requires_response_and_cancel_forbids_one(self):
        def once(ready):
            if not ready():
                raise ValueError("missing response")

        line = (b'{"kind":"Failure","code":"IndeterminateExecution","operation":"click",'
                b'"outcome":"unknown"}\n' + installed.INTERRUPTED)
        with patch("installed.until", once), self.assertRaisesRegex(ValueError, "missing response"):
            installed.verify_terminal("lost", line, lambda: installed.DISPATCH)
        with self.assertRaisesRegex(ValueError, "pipe activity"):
            installed.verify_terminal("cancel", line, lambda: installed.EXCHANGE)

    def test_unsupported_operations_never_receive_a_grant(self):
        click = dict(tabRef="t", frameRef="f", snapshotRef="s", elementRef="e", operation="click")
        cases = list(installed.unsupported(click))
        self.assertEqual(len(cases), 16)
        ops = {case["operation"] for case in cases}
        self.assertEqual(ops, {
            "tab-new", "window-close", "wait-milliseconds", "tab-close", "tab-switch", "open",
            "press", "scroll", "current-url", "screenshot", "hover", "check", "uncheck",
            "wait-for-element", "fill", "select",
        })
        for command in cases:
            host = object.__new__(installed.Installed)
            host.tty, host.pid, host.events = Mock(), 1, lambda: []
            receipt = dict(kind="Failure", outcome="notExecuted", code="UnsupportedOperation",
                           operation=command["operation"])
            wrong = [dict(code="PermissionDenied"), dict(operation="read"), dict(outcome="unknown")]
            for response in [b"unexpected approval",
                             *(json.dumps(receipt | change).encode() + b"\n" for change in wrong)]:
                host.tty.reset_mock()
                host.tty.expect.return_value = response
                with patch("installed.io_totals", return_value=(0, 0)), self.assertRaises(ValueError):
                    host.begin(command, rejection="UnsupportedOperation")
                self.assertEqual(host.tty.line.call_count, 1)
                host.tty.expect.assert_called_once_with(installed.PROMPT)

    def test_observer_setup_failure_leaves_shutdown_to_owner(self):
        with (
            patch("lifecycle.children", return_value={9}),
            patch("lifecycle.fixture_browser", return_value=9),
            patch("lifecycle.pidfd", return_value=nullcontext(8)),
            patch("lifecycle.isolation", return_value="mount"),
            patch("lifecycle.watch_unmount", side_effect=OSError("no watch")),
            patch("lifecycle.select.select", return_value=([], [], [])) as poll,
            patch("lifecycle.disconnect") as disconnect,
            self.assertRaisesRegex(OSError, "no watch"),
            lifecycle.observe(7, "browser"),
        ):
            self.fail("ran a test before monitoring was active")
        poll.assert_not_called()
        disconnect.assert_not_called()

    def test_package_substitution(self):
        with TemporaryDirectory() as home:
            base = Path(home)
            for name in installed.PINS:
                path = base if name == "normal" else base / "qualification" / name
                path.mkdir(parents=True, exist_ok=True)
                (path / installed.ARCHIVE).write_bytes(name.encode())
            pins = {name: sha256(name.encode()).hexdigest() for name in installed.PINS}
            with patch.object(installed, "PINS", pins):
                self.assertEqual(set(installed.packages(base)), set(pins))
                (base / installed.ARCHIVE).write_bytes(b"lost")
                with self.assertRaisesRegex(ValueError, "unreviewed package"):
                    installed.packages(base)

    def test_no_answer_to_wrong_setup_or_challenge(self):
        for prompt in [b"Wrong digest\nType 0a1b2c3d", b"Test\nType ABCDABCD",
                       b"Test\nType 00000000\nType 12345678"]:
            tty = Mock()
            tty.expect.return_value = prompt + b" to approve once, or press Enter to "
            with self.assertRaises(ValueError):
                installed.setup(tty, 3, installed.PINS["normal"], True)
            tty.line.assert_not_called()

    def test_no_setup_on_different_image(self):
        digest = installed.PINS["normal"]
        tty = Mock()
        tty.pid = os.getpid()
        tty.expect.return_value = (
            b"Run the selected native Browser helper with your account privileges for this session?\n"
            b"SHA-256 " + digest.encode() + b"\nVerify the build independently. Setup grants no "
            b"browser operation.\nType 00000000 to approve once, or press Enter to "
        )
        with open("/bin/sh", "rb") as image, self.assertRaisesRegex(ValueError, "running CLI"):
            installed.setup(tty, image.fileno(), digest, True)
        tty.line.assert_not_called()

    def test_grant_requires_exact_scope_and_idle_helper(self):
        target = dict(tabRef="t", frameRef="f", snapshotRef="s", elementRef="e", operation="click")
        scope = target | dict(topOrigin=ORIGINS[0], frameOrigin=ORIGINS[2], button="Increment")
        for change in [dict(frameOrigin=ORIGINS[0]), dict(elementRef="other"),
                       dict(frameRef="other"), dict(operation="read"), dict(extra="other"), {}]:
            tty = Mock()
            details = json.dumps(scope | change).encode()
            tty.expect.return_value = (b"Browser approval\n" + details
                                       + b"\nType 01234567 to approve once, or press Enter to ")
            host = object.__new__(installed.Installed)
            host.tty, host.pid, host.ids = tty, 1, ["r", "s", "f"]
            host.events = lambda: []
            with patch.object(installed, "io_totals", side_effect=[(1, 2), (2, 2)]):
                with self.assertRaisesRegex(ValueError, "incorrect permission scope" if change
                                            else "premature dispatch"):
                    host.begin(target)
            self.assertEqual(tty.line.call_count, 1)

    def test_one_receipt(self):
        receipt = b'{"kind":"Ack"}\n'
        self.assertEqual(installed.result(receipt), dict(kind="Ack"))
        self.assertEqual(installed.result(receipt + installed.REFUSED, installed.REFUSED),
                         dict(kind="Ack"))
        for extra in [b"", installed.INTERRUPTED, installed.REFUSED * 2, b"Error: Cleanup\n"]:
            with self.assertRaises(ValueError):
                installed.result(receipt + extra, installed.REFUSED)
        for value in [b"", receipt * 2, b'{"kind":"Ack","ki\\u006ed":"Read"}\n',
                      b'{"kind":"Read","truncated":0}\n',
                      receipt + b"other\n", b"Type x to approve once\n" + receipt]:
            with self.assertRaises(ValueError):
                installed.result(value)


if __name__ == "__main__":
    unittest.main()
