"""Device-free negative controls for native dependency review."""
from contextlib import redirect_stderr
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_computer_notices import check, evidence, render


class NoticeTests(unittest.TestCase):
    def setUp(self):
        self.row = ("example v1.0.0", "a" * 64, "MIT", "LICENSE:" + "b" * 64)
        self.targets = ["aarch64-apple-darwin", "x86_64-apple-darwin"]
        self.rows = {self.row: self.targets}
        self.expected = render(self.rows)

    def test_matching(self):
        check(self.rows, self.expected, strict=True)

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

    def test_notice_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            package = {"manifest_path": str(root / "Cargo.toml")}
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
