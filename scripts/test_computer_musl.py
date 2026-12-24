"""The CPU, static link and consumer receipt must match a real Linux target."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qualify_computer_musl import GROUPS, check_executable, inspect, verified_groups

X86 = "x86_64-unknown-linux-musl"
ARM = "aarch64-unknown-linux-musl"


class MuslTests(unittest.TestCase):
    def test_native_static_only(self):
        with TemporaryDirectory() as root, patch("qualify_computer_musl.capture") as readelf:
            binary = Path(root) / "helper"
            for triple, machine, other in [(X86, 62, ARM), (ARM, 183, X86)]:
                binary.write_bytes(b"\x7fELF\x02\x01" + bytes(12) + machine.to_bytes(2, "little"))
                readelf.return_value = "LOAD"
                check_executable(binary, triple)
                with self.assertRaisesRegex(ValueError, "CPU"):
                    check_executable(binary, other)
                for field in ["INTERP", "NEEDED"]:
                    readelf.return_value = field
                    with self.assertRaisesRegex(ValueError, "dynamic"):
                        check_executable(binary, triple)

    def test_every_group_once_for_this_digest(self):
        rows = ["PASS " + item.format(sha="a" * 64) for item in GROUPS]
        self.assertEqual(verified_groups("\n".join(rows), "a" * 64), rows)
        for missing in [rows[:-1], [rows[4]] * 7, rows[::-1], rows + [rows[-1]]]:
            with self.assertRaisesRegex(ValueError, "incomplete"):
                verified_groups("\n".join(missing), "a" * 64)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            verified_groups("\n".join(rows), "b" * 64)

    def test_both_consumers_and_expected_bytes(self):
        with TemporaryDirectory() as root, patch("qualify_computer_musl.capture") as report:
            path = Path(root) / "input"
            path.write_bytes(b"data")
            report.side_effect = ["expected", "different"]
            with self.assertRaisesRegex(ValueError, "disagree"):
                inspect("cli", "kit", path, X86, "0" * 64, path)
            report.side_effect = ["wrong", "wrong"]
            with self.assertRaisesRegex(ValueError, "unexpected"):
                inspect("cli", "kit", path, X86, "0" * 64, path)


if __name__ == "__main__":
    unittest.main()
