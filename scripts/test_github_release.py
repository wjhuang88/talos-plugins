"""Exercise offline GitHub staging against actual disposable language candidates."""
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from check_language_set import LANGUAGES, METADATA, bundle_version, candidate_versions
from stage_github_release import stage


class Staging(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.source = self.work / "input"
        for directory in ("bundles", "signed"):
            shutil.copytree(Path("target") / directory, self.source / directory)
        self.record = self.work / "record.txt"
        shutil.copyfile("target/language-files.txt", self.record)
        self.dest = self.work / "out"
        self.dest.mkdir()
        self.repo = self.source / "signed/talos-language-rust"
        self.timestamp = self.repo / "metadata/timestamp.json"
        self.output = self.candidate("rust")

    def candidate(self, language):
        _, upgrade = candidate_versions(bundle_version(language))
        return self.dest / f"bundle-talos-language-{language}-v{upgrade}"

    def run_stage(self, language="rust", path=None):
        with redirect_stdout(io.StringIO()):
            stage(language, self.record, self.source, path or self.output)

    def rejected(self, path=None):
        with self.assertRaises((OSError, ValueError)):
            self.run_stage(path=path)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_exact_round_trip(self):
        for language in LANGUAGES:
            output = self.candidate(language)
            self.run_stage(language, output)
            source = self.source / f"signed/talos-language-{language}"
            restored = self.work / language
            self.assertEqual(len(list(output.iterdir())), 6)
            for asset in output.iterdir():
                folder = "metadata" if asset.name in METADATA else "targets"
                original = source / folder / asset.name
                self.assertFalse(asset.is_symlink() or asset.samefile(original))
                entry = restored / folder / asset.name
                entry.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(asset, entry)
            for tree in (source, restored):
                self.assertEqual(len(list(tree.glob("*/*"))), 6)
            for original in source.glob("*/*"):
                self.assertEqual((restored / original.relative_to(source)).read_bytes(),
                                 original.read_bytes())

    def test_wrong_tag_or_occupied_destination(self):
        self.rejected(self.candidate("python"))
        self.rejected(self.dest / f"bundle-talos-language-rust-v{bundle_version('rust')}")
        self.rejected(self.dest / "latest")
        self.output.mkdir()
        with self.assertRaises((ValueError, OSError)):
            self.run_stage()
        marker = self.output / "keep"
        marker.write_bytes(b"existing")
        with self.assertRaises((ValueError, OSError)):
            self.run_stage()
        self.assertEqual(list(self.output.iterdir()), [marker])
        self.assertEqual(marker.read_bytes(), b"existing")

    def test_missing_extra_or_changed(self):
        extra = self.repo / "metadata/extra.json"
        extra.touch()
        self.rejected()
        extra.unlink()
        data = self.timestamp.read_bytes()
        self.timestamp.unlink()
        self.rejected()
        self.timestamp.write_bytes(data[::-1])
        self.rejected()

    def test_mixed_metadata_even_if_list_matches(self):
        original = self.timestamp.read_bytes()
        mixed = (self.source / "signed/talos-language-python/metadata/timestamp.json").read_bytes()
        self.timestamp.write_bytes(mixed)
        self.rejected()
        record = self.record.read_text()

        def pair(data):
            path = "target/signed/talos-language-rust/metadata/timestamp.json"
            return f"{hashlib.sha256(data).hexdigest()}  {path}\n{len(data)} bytes  {path}"

        self.assertIn(pair(original), record)
        self.record.write_text(record.replace(pair(original), pair(mixed)))
        with self.assertRaisesRegex(ValueError, "inconsistent candidate role keys"):
            self.run_stage()
        self.assertFalse(self.output.exists())

    def test_unsafe_and_duplicate_record(self):
        lines = self.record.read_bytes().splitlines(keepends=True)
        self.record.write_bytes(b"".join(lines[:-2] + lines[:2]))
        self.rejected()
        self.record.write_bytes(b"".join(lines).replace(b"target/signed/", b"target/../", 2))
        self.rejected()

    def test_links_and_overlapping_paths(self):
        self.rejected(self.repo / self.output.name)
        linked = self.work / "linked"
        linked.symlink_to(self.dest, target_is_directory=True)
        self.rejected(linked / self.output.name)
        copy = self.work / "timestamp"
        self.timestamp.rename(copy)
        self.timestamp.symlink_to(copy)
        self.rejected()
        self.timestamp.unlink()
        self.timestamp.hardlink_to(copy)
        self.rejected()

    def test_failed_or_incomplete_copy(self):
        def interrupt(src, dst):
            dst.write_bytes(src.read_bytes()[:1])
            raise OSError("interrupted")

        with patch("stage_github_release.shutil.copyfile", side_effect=interrupt):
            self.rejected()
        with patch("stage_github_release.shutil.copyfile", side_effect=lambda src, dst: dst.touch()):
            self.rejected()


if __name__ == "__main__":
    unittest.main()
