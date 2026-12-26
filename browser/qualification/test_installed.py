"""Offline checks for the terminal driver. No Talos binary, helper or browser."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from console import terminal
import installed
from session import ORIGINS


class InstalledTests(unittest.TestCase):
    def test_private_terminal(self):
        program = """
import os, termios
assert os.isatty(0) and os.isatty(1) and os.isatty(2)
assert not termios.tcgetattr(0)[3] & termios.ECHO
assert os.getcwd() == os.environ['HOME'] == os.environ['TMPDIR']
code = input('Test scope\\nType 0a1b2c3d to approve once, or press Enter to decline > ')
print('accepted' if code == '0a1b2c3d' else 'invalid')
"""
        with terminal([sys.executable, "-I", "-B", "-c", program]) as tty:
            scope, answer = installed.challenge(tty)
            self.assertEqual(scope, b"Test scope")
            tty.line(answer)
            self.assertEqual(tty.finish(0), b"accepted\n")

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
                installed.setup(tty, installed.PINS["normal"], True)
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
            host.tty, host.pid, host.origins = tty, 1, {"f": ORIGINS[2]}
            with patch.object(installed, "io_totals", side_effect=[(1, 2), (2, 2)]):
                with self.assertRaisesRegex(ValueError, "incorrect permission scope" if change
                                            else "premature dispatch"):
                    host.begin(target)
            self.assertEqual(tty.line.call_count, 1)

    def test_one_receipt(self):
        receipt = b'{"kind":"Ack"}\n'
        self.assertEqual(installed.result(receipt), dict(kind="Ack"))
        for value in [b"", receipt * 2, b'{"kind":"Ack","ki\\u006ed":"Read"}\n',
                      b'{"kind":"Read","truncated":0}\n',
                      receipt + b"other\n", b"Type x to approve once\n" + receipt]:
            with self.assertRaises(ValueError):
                installed.result(value)


if __name__ == "__main__":
    unittest.main()
