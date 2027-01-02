"""Regression fixtures for the migration register. Run from a full checkout."""
from pathlib import Path, PureWindowsPath
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from governance import validate


class MigrationClaims(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in ("docs", ".agent-governance", ".github/workflows"):
            shutil.copytree(name, self.root / name)
        shutil.copyfile("AGENTS.md", self.root / "AGENTS.md")
        self.manifest = self.root / ".agent-governance/manifest.toml"
        self.owner = self.root / "docs/tasks/language-extraction.md"
        source = "https://github.com/wjhuang88/talos/issues/616"
        receiving = "https://github.com/wjhuang88/talos-plugins/issues/4"
        template = self.manifest.read_text()
        self.manifest.write_text(template.split("[[claims]]")[0] + f"""
[[claims]]
slice = "language"
owner = "docs/tasks/language-extraction.md"
source = "{source}"
receiving_issue = "{receiving}"
state = "Claimed"
actor = "Fixture"
claim_pr = "https://github.com/wjhuang88/talos-plugins/pull/6"
[indexes]
""" + template.split("[indexes]")[1])
        self.owner.write_text(f"[host]({source}) and [plugin]({receiving})\n")
        (self.root / "docs/migration.md").write_text(
            f"| [task](tasks/language-extraction.md) | [host]({source}) | [plugin]({receiving}) |\n"
        )
        validate(self.root, True)

    def change(self, path, before, after):
        text = path.read_text()
        self.assertIn(before, text)
        path.write_text(text.replace(before, after, 1))

    def test_markdown_links_use_forward_slashes_on_windows(self):
        with patch("governance.Path", PureWindowsPath):
            validate(self.root, False)
            self.change(self.root / "docs/README.md", "(tasks/README.md)", r"(tasks\README.md)")
            with self.assertRaisesRegex(ValueError, "tasks: missing documentation index link"):
                validate(self.root, False)

    def test_action_references_are_reviewed(self):
        import action_pins

        root = self.root
        workflow = root / ".github/workflows/future.yaml"
        good = next(pin for pin in action_pins.PINS if pin.startswith("actions/checkout@"))
        ref, version = good.split(" # ")
        target, sha = ref.split("@")
        prefix = "      - uses: "
        workflow.write_text("# uses: example/action@dev\n" + prefix + good + "\n")
        validate(root, False)
        for line in (target + "@main", target + "@v4", target + "@" + sha[:12],
                     target + "@" + "0" * 40 + " # " + version, good.replace("actions/", "fork/"),
                     ref, ref + " # v4.0.0", "docker://example", "./local", "*action", ">-\n          " + ref):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "future.yaml:1"):
                workflow.write_text(prefix + line + "\n")
                validate(root, False)
        for line in ("    uses: ./.github/workflows/absent.yml", "    uses: owner/repo/check.yml@main",
                     "    uses: ./.github/workflows/../outside.yml", "      - 'uses': " + ref,
                     "      - ? uses", "    uses: ./.github/workflows/pull-request.yml",
                     r'      - "\x75ses": owner/repo@v1', "      - {uses: owner/repo@v1}"):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "future.yaml:1"):
                workflow.write_text(line + "\n")
                validate(root, False)
        workflow.write_text(prefix + good + "\n")
        for extra in (good, "owner/repo@main # v1.0.0", "owner/repo@" + sha + " # v1.0.0"):
            with patch.object(action_pins, "PINS", (*action_pins.PINS, extra)), self.assertRaises(ValueError):
                validate(root, False)

    def test_inconsistent_register(self):
        self.change(self.root / "docs/migration.md", "talos/issues/616", "talos/issues/452")
        with self.assertRaisesRegex(ValueError, "language"):
            validate(self.root, True)

    def test_unrelated_owner(self):
        self.change(self.manifest, "language-extraction.md", "signed-candidates.md")
        with self.assertRaisesRegex(ValueError, "language"):
            validate(self.root, True)

    def test_missing_receiving_issue(self):
        self.change(self.manifest, 'receiving_issue = "https://github.com/wjhuang88/talos-plugins/issues/4"', "")
        with self.assertRaisesRegex(ValueError, "language"):
            validate(self.root, True)

    def test_malformed_claim_reference(self):
        self.change(self.manifest, "talos-plugins/pull/6", "talos/pull/6")
        with self.assertRaisesRegex(ValueError, "language"):
            validate(self.root, True)

    def test_unregistered_issue(self):
        path = self.root / "docs/migration.md"
        path.write_text(path.read_text() + "| [extra](https://github.com/wjhuang88/talos-plugins/issues/88) |\n")
        with self.assertRaisesRegex(ValueError, "register"):
            validate(self.root, True)

    def test_prose_link_is_not_an_assignment(self):
        path = self.root / "docs/migration.md"
        path.write_text(path.read_text() + "See [issue](https://github.com/wjhuang88/talos-plugins/issues/88).\n")
        validate(self.root, False)

    def test_stale_board(self):
        self.change(self.manifest, 'state = "Claimed"', 'state = "Released"')
        with self.assertRaisesRegex(ValueError, "board differs"):
            validate(self.root, False)
        validate(self.root, True)
        validate(self.root, False)

    def test_missing_owner(self):
        self.change(self.manifest, "language-extraction.md", "missing.md")
        with self.assertRaisesRegex(ValueError, "missing migration owner"):
            validate(self.root, True)

    def test_closeout_needs_existing_commit_on_base(self):
        def git(*args):
            return subprocess.check_output(
                ["git", *args], cwd=self.root, text=True, timeout=10
            ).strip()

        git("init", "-q")
        for label in ("implementation", "later"):
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "--allow-empty", "-qm", label)
        base, later = git("rev-parse", "HEAD^"), git("rev-parse", "HEAD")
        git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "tag", "-a", "example", "-m", "fixture", base)
        tag = git("rev-parse", "example")
        self.change(self.manifest, 'state = "Claimed"', 'state = "Closed"')
        original = self.owner.read_text()
        for invalid in ("", "Status: Complete", f"Completion Commit: {base}",
                        "Status: Complete\nCompletion Commit: " + "0" * 40,
                        f"Status: Complete\nCompletion Commit: {tag}",
                        f"Status: Review\nStatus: Complete\nCompletion Commit: {base}",
                        f"Status: Complete\nCompletion Commit: {later}"):
            with self.subTest(invalid=invalid):
                self.owner.write_text(original + "\n" + invalid + "\n")
                with self.assertRaisesRegex(ValueError, "language"):
                    validate(self.root, True, base)
        self.owner.write_text(original + f"\nStatus: Complete\nCompletion Commit: {base}\n")
        validate(self.root, True, base)
        validate(self.root, False, base)
        self.assertIn("| Closed |", (self.root / "docs/BOARD.md").read_text())


if __name__ == "__main__":
    unittest.main()
