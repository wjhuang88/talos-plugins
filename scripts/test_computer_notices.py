"""Device-free negative controls for native dependency review."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from check_computer_notices import (
    ACTION_FEATURES, VISUAL_ADDITIONS, check, evidence, inventory, notice_path,
    render, runtime_dependencies, visual_inventory,
)


class NoticeTests(unittest.TestCase):
    def setUp(self):
        self.row = ("example v1.0.0", "a" * 64, "MIT", "LICENSE:" + "b" * 64)
        self.targets = ["aarch64-apple-darwin", "x86_64-apple-darwin"]
        self.rows = {self.row: self.targets}
        self.expected = render(self.rows)

    def test_matching(self):
        check(self.rows, self.expected, strict=True)

    @patch("check_computer_notices.graph")
    def test_actions_share_only_identical_notice_evidence(self, graph):
        key, *data = self.row
        graph.return_value = {key: tuple(data)}
        self.assertIn(self.row, inventory())
        for field in range(3):
            other = data.copy()
            other[field] = "drift"
            for platform, profile in ACTION_FEATURES.items():
                graph.side_effect = lambda target, feature, checksums: {
                    key: tuple(other if (target, feature) == (platform, profile) else data)
                }
                with self.assertRaisesRegex(ValueError, "action dependencies"):
                    inventory()

    @patch("check_computer_notices.graph")
    def test_visual_additions_preserve_the_linux_graph_on_both_cpus(self, graph):
        original = {self.row[0]: self.row[1:]}
        additions = {key: ("a" * 64, license_id, filename + ":" + "b" * 64)
                     for key, (license_id, filename) in VISUAL_ADDITIONS.items()}
        current = original | additions
        graph.side_effect = lambda target, feature, checksums: current if feature == "linux-visual" else original
        rows = visual_inventory()
        targets = {"x86_64-unknown-linux-musl", "aarch64-unknown-linux-musl"}
        self.assertEqual({key for key, *_ in rows}, set(additions))
        for record in rows.values():
            self.assertEqual(set(record), targets)
        extra = next(iter(additions))
        for target in targets:
            self.assertNotEqual(notice_path(target), notice_path(target, visual=True))
            for bad in (additions, original, current | {"unknown": self.row[1:]},
                        current | {extra: ("a" * 64, "other", "file")},
                        current | {extra: ("c" * 64, *additions[extra][1:])}):
                def changed(cpu, feature, checksums):
                    if feature != "linux-visual":
                        return original
                    return bad if cpu == target else current

                graph.side_effect = changed
                with self.subTest(target=target, bad=bad), self.assertRaisesRegex(ValueError, "Linux visual"):
                    visual_inventory()

    @patch("check_computer_notices.cargo")
    def test_tree_collapses_only_plain_duplicate_markers(self, cargo):
        cargo.return_value = ("root v1\nwindows-core v0.62.2\nwindows-core v0.62.2 (*)\n"
                              "windows-core v0.62.1\nother v1 (*) extra\n")
        flags = ("--locked", "--target", "x86_64-pc-windows-msvc", "--features", "windows-uia")
        self.assertEqual(runtime_dependencies(*flags),
                         {"windows-core v0.62.2", "windows-core v0.62.1", "other v1 (*) extra"})
        cargo.assert_called_once_with("tree", "--color", "never", *flags, "--prefix", "none",
                                      "--edges", "normal,no-proc-macro")

    def test_dependency_drift(self):
        extra = ("other v1.0.0", *self.row[1:])
        for rows in [{}, {**self.rows, extra: self.targets}, {self.row: self.targets[:1]}]:
            with self.subTest(rows=rows), self.assertRaisesRegex(ValueError, "inventory changed"):
                check(rows, self.expected)

    def test_changed_record(self):
        for index, change in enumerate(["example v1.0.1", "c" * 64, "Apache-2.0", "LICENSE:new"]):
            row = list(self.row)
            row[index] = change
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "inventory changed"):
                check({tuple(row): self.targets}, self.expected)

    def test_missing_evidence(self):
        pending = {(*self.row[:3], "UNRESOLVED"): self.targets}
        with redirect_stderr(io.StringIO()) as warnings:
            with self.assertRaisesRegex(ValueError, "inventory changed"):
                check(pending, self.expected)
            warnings.seek(0)
            warnings.truncate()
            check(pending, render(pending))
            self.assertIn(self.row[0], warnings.getvalue())
            with self.assertRaisesRegex(ValueError, "incomplete"):
                check(pending, render(pending), strict=True)

    def test_reviewed_notice_is_version_and_revision_specific(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = {"name": "accessibility", "version": "0.2.0",
                       "manifest_path": str(root / "Cargo.toml")}
            vcs = root / ".cargo_vcs_info.json"
            vcs.write_text(json.dumps({"git": {"sha1": "63a4a9c4ecdc143bed1d65b989aa18bbc5fd8129"}}))
            self.assertEqual(evidence(package), "reviewed/accessibility-MIT.txt:"
                             "d1c601ed68df4536b2edf7b9934a2c4a205b3515411b1a4e212abe91c5cee212")
            vcs.write_text('{"git":{"sha1":"other"}}')
            with self.assertRaisesRegex(ValueError, "revision"):
                evidence(package)
            package["version"] = "0.2.1"
            self.assertEqual(evidence(package), "UNRESOLVED")

    def test_embedded_notice_must_match(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = {"name": "macos-accessibility-client", "version": "0.0.2",
                       "manifest_path": str(root / "Cargo.toml")}
            (root / ".cargo_vcs_info.json").write_text(
                '{"git":{"sha1":"6f9ccbaf60a4682da92c5b63c76e9ad8017e20c9"}}')
            (root / "README.md").write_text("missing")
            with self.assertRaisesRegex(ValueError, "README"):
                evidence(package)

    def test_notice_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = {"name": "example", "version": "1", "manifest_path": str(root / "Cargo.toml")}
            self.assertEqual(evidence(package), "UNRESOLVED")
            license_file = root / "license-mit"
            license_file.write_bytes(b"first")
            original = evidence(package)
            license_file.write_bytes(b"second")
            self.assertNotEqual(original, evidence(package))
            (root / "NOTICE").write_bytes(b"third party")
            self.assertIn("NOTICE:", evidence(package))
            license_file.write_bytes(b" ")
            with self.assertRaisesRegex(ValueError, "empty notice"):
                evidence(package)


if __name__ == "__main__":
    unittest.main()
