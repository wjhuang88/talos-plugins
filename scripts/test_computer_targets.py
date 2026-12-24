"""Fail closed on target drift, including a second Linux ABI on the same CPU."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import unittest

from check_computer_targets import ROOT, WORKFLOWS, check, jobs


class TargetTests(unittest.TestCase):
    def setUp(self):
        self.pins = json.loads((ROOT / ".github/computer-hosts.json").read_text())["targets"]
        self.computer = jobs(WORKFLOWS / "computer.yml")
        self.musl = jobs(WORKFLOWS / "qualify-computer-musl.yml")
        self.desktop = jobs(WORKFLOWS / "qualify-computer-desktop.yml")
        self.kit = {"build": deepcopy(self.computer["helper"])}
        self.release = {}
        for target, pin in self.pins.items():
            windows = target.endswith("-msvc")
            command = "cargo build --locked --release -p talos-cli"
            self.release[target] = {
                "runs-on": "windows-latest" if windows else "native",
                "steps": [{"with": {"key": target}},
                          {"run": command if windows else f"{command} --target {target}"},
                          {"uses": "actions/upload-artifact@v4", "with": {"path": pin["archive"]}}],
            }

    def compare(self):
        with redirect_stdout(io.StringIO()):
            check(self.release, self.kit, self.computer, self.musl, self.desktop, self.pins)

    def test_matching(self):
        self.compare()

    def test_abi_or_cpu_changes(self):
        for job in [self.computer["published"], self.computer["helper"],
                    self.kit["build"], self.musl["qualify"], self.desktop["qualify"]]:
            rows = job["strategy"]["matrix"]["include"]
            original = deepcopy(rows)
            for other in ["x86_64-unknown-linux-gnu", rows[1]["target"]]:
                rows[0]["target"] = other
                with self.assertRaises(ValueError):
                    self.compare()
            rows[:] = original
            rows.pop()
            with self.assertRaises(ValueError):
                self.compare()
            rows[:] = original

    def test_mislabelled_host(self):
        self.pins["aarch64-unknown-linux-musl"]["archive"] = "talos-x86_64-linux.tar.gz"
        with self.assertRaisesRegex(ValueError, "archives"):
            self.compare()

    def test_explicit_windows_target_must_match(self):
        build = self.release["x86_64-pc-windows-msvc"]["steps"][1]
        command = build["run"]
        build["run"] = command + " --target=x86_64-pc-windows-msvc"
        self.compare()
        for flags in ["--target=aarch64-pc-windows-msvc", "--target",
                      "--target=x86_64-pc-windows-msvc --target x86_64-pc-windows-msvc"]:
            build["run"] = f"{command} {flags}"
            with self.assertRaises(ValueError):
                self.compare()

    def test_extra_archive(self):
        self.release["additional"] = {"steps": [
            {"run": "cargo build --release -p talos-cli --target x86_64-unknown-linux-gnu"},
            {"uses": "actions/upload-artifact@v4", "with": {"path": "extra.tar.gz"}}]}
        with self.assertRaisesRegex(ValueError, "archives"):
            self.compare()


if __name__ == "__main__":
    unittest.main()
