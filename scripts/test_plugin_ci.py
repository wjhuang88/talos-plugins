"""Exercise the PR router, its actual result gate and the release evidence contract."""
from contextlib import redirect_stdout
import io
import itertools
import json
import os
from pathlib import Path
import subprocess
import tempfile
from textwrap import dedent
import unittest
from unittest.mock import patch

import check_language_draft
from plugin_ci_scope import changes, COMPONENTS, select

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"
PR = (WORKFLOWS / "pull-request.yml").read_text(encoding="utf-8")
ALL = set(COMPONENTS)


def diff(*paths):
    return b"".join(b":100644 100644 abc1234 def5678 M\0" + p.encode() + b"\0" for p in paths)


class Routing(unittest.TestCase):
    def test_component_inputs(self):
        docs = ["docs/one two.md", "docs/deep/path.md", "README.md", "AGENTS.md"]
        self.assertEqual(select(diff(*docs)), set())
        for path, component in [("computer/src/main.rs", "computer"), ("browser/src/button.js", "browser"),
                                ("languages/guest/src/lib.rs", "language"), ("examples/a.wat", "language")]:
            self.assertEqual(select(diff(path, *docs)), {component})
        self.assertEqual(select(diff("computer/v1/a", "browser/Cargo.lock")), {"browser", "computer"})

    def test_shared_package_versions(self):
        for workflow in ("computer.yml", "browser.yml"):
            push = (WORKFLOWS / workflow).read_text(encoding="utf-8").split("  workflow_call:")[0]
            self.assertIn("      - 'languages/*/BUNDLE_VERSION'", push)
        for version in (WORKFLOWS.parents[1] / "languages").glob("*/BUNDLE_VERSION"):
            self.assertEqual(select(diff(version.relative_to(WORKFLOWS.parents[1]).as_posix())), ALL)

    def test_shared_unknown_and_malformed(self):
        for path in ["browser/THIRD-PARTY-NOTICES.txt", "languages/python/BUNDLE_VERSION",
                     "languages/rust/BUNDLE_VERSION", "languages/c-sharp/BUNDLE_VERSION",
                     "languages/future/BUNDLE_VERSION", "package/src/main.rs", "Cargo.toml", "Cargo.lock",
                     "scripts/check_computer_host.py", ".github/workflows/computer.yml", "docs/file.json",
                     "docs/../a.md", "docs/file\n.md", "unrecognized"]:
            self.assertEqual(select(diff(path)), ALL)
        record = diff("docs/file.md")
        for data in [b"", b"bad\0", record[:-1], record.replace(b"100644", b"120000"),
                     record.replace(b" M", b" D"), record.replace(b"file", b"\xff")]:
            self.assertEqual(select(data), ALL)
        self.assertEqual(changes(""), ALL)
        with patch("subprocess.check_output", side_effect=subprocess.TimeoutExpired("git", 30)):
            self.assertEqual(changes("a" * 40), ALL)

    def test_real_git_rename_and_deletion(self):
        with tempfile.TemporaryDirectory() as folder:
            old = Path.cwd()
            try:
                os.chdir(folder)

                def git(*args):
                    return subprocess.check_output(["git", "-c", "user.name=Test", "-c",
                                                    "user.email=test@example.org", *args], text=True).strip()

                git("init", "-q")
                Path("README.md").write_text("hello")
                git("add", ".")
                git("commit", "-qm", "base")
                base = git("rev-parse", "HEAD")
                Path("docs").mkdir()
                Path("docs/new.md").write_text("new")
                git("add", ".")
                git("commit", "-qm", "add")
                self.assertEqual(changes(base), set())
                git("mv", "README.md", "AGENTS.md")
                git("commit", "-qm", "rename")
                self.assertEqual(changes(base), ALL)
                git("rm", "-q", "AGENTS.md")
                git("commit", "-qm", "delete")
                self.assertEqual(changes(base), ALL)
            finally:
                os.chdir(old)

    def test_only_one_pr_entry_and_intact_main_evidence(self):
        self.assertEqual({p.name for p in WORKFLOWS.glob("*.y*ml")
                          if "pull_request:" in p.read_text() or "on: pull_request" in p.read_text()},
                         {"pull-request.yml"})
        for name in COMPONENTS:
            self.assertIn(f"if: needs.governance.outputs.{name} == 'true'", PR)
            self.assertEqual(PR.count(f"uses: ./.github/workflows/{name}.yml"), 1)
            content = (WORKFLOWS / f"{name}.yml").read_text()
            self.assertIn("  workflow_call:\n    outputs:\n      verified:", content)
            if name == "computer":
                for record in ("linux_musl_record", "linux_arm_musl_record", "windows_record",
                               "macos_arm_record", "macos_intel_record"):
                    self.assertIn(f"jobs.published.outputs.{record} == 'true'", content)
                    self.assertIn(f"steps.verify.outputs.{record}", content)
            else:
                self.assertIn("steps.verify.outcome == 'success'", content)
            self.assertIn("  push:\n    branches: [main]", content)
        self.assertIn("    needs: [governance, language, computer, browser]\n    if: always()", PR)
        self.assertIn("    name: Language delivery\n", PR)
        self.assertEqual(len(check_language_draft.JOBS), 9)
        self.assertIn("Language delivery", check_language_draft.JOBS)

    def test_selected_results_must_be_verified(self):
        gate = compile(dedent(PR.split("        run: |\n")[1]), "pull-request.yml", "exec")

        def passes():
            with patch.dict(os.environ, RESULTS=json.dumps(jobs)), redirect_stdout(io.StringIO()):
                try:
                    exec(gate, {})
                except (SystemExit, KeyError):
                    return False
                return True

        for flags in itertools.product(("true", "false"), repeat=3):
            scope = dict(zip(COMPONENTS, flags))
            jobs = {"governance": dict(result="success", outputs=scope)}
            for name, enabled in scope.items():
                jobs[name] = (dict(result="success", outputs={"verified": "true"}) if enabled == "true"
                              else dict(result="skipped", outputs={}))
            self.assertTrue(passes())
            for name in jobs:
                for result in ("success", "skipped", "failure", "cancelled", ""):
                    if jobs[name]["result"] != result:
                        with patch.dict(jobs[name], result=result):
                            self.assertFalse(passes())
            for name in COMPONENTS:
                with patch.dict(scope, {name: ""}):
                    self.assertFalse(passes())
                with patch.dict(jobs[name], outputs={"verified": "false"}):
                    self.assertFalse(passes())
                if scope[name] == "true":
                    with patch.dict(jobs[name], outputs={}):
                        self.assertFalse(passes())


if __name__ == "__main__":
    unittest.main()
