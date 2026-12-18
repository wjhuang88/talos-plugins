"""Publication checks must stop before a wrong host or build is used."""
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import tarfile
import unittest
from unittest.mock import patch
import zipfile

from check_computer_host import build_record, unpack
from test_computer_fixture import COMPUTER, recordings


def sha(data):
    return hashlib.sha256(data).hexdigest()


class LocalReplies(unittest.TestCase):
    def test_changed_simulator_output_stops_recording(self):
        success = (COMPUTER / "v1/success.json").read_bytes()
        stale = (COMPUTER / "v1/error.json").read_bytes()
        for first, second in [(success.rstrip(), stale), (success, stale + b"x"),
                              (success, success), (stale, success)]:
            replies = [subprocess.CompletedProcess([], 0, data, b"") for data in (first, second)]
            with self.subTest(first=first, second=second), patch("subprocess.run", side_effect=replies):
                with self.assertRaisesRegex(ValueError, "unexpected Computer reply"):
                    recordings(Path("unused"), "test")


class PublishedHosts(unittest.TestCase):
    def test_wrong_run_attempt_target_or_source(self):
        expected = ("x86_64-unknown-linux-musl", "a" * 40, "42", "2")
        target, source, run, attempt = expected
        row = f"{source} {run} {attempt} {target} {'b' * 64} 99 {'c' * 64} 124"
        self.assertEqual(build_record(target, row, source, run, attempt), ("c" * 64, 124))
        for wrong in ("", row.replace(source, "d" * 40), row.replace("42", "43"),
                      row.replace(" 2 ", " 1 "), row.replace("musl", "gnu"), row + " extra"):
            with self.subTest(row=wrong), self.assertRaises(ValueError):
                build_record(target, wrong, source, run, attempt)

    def test_only_the_pinned_regular_executable_is_created(self):
        data = b"test executable"
        for kind in ("tar.gz", "zip"):
            name = "talos.exe" if kind == "zip" else "talos"
            for variant in ("valid", "wrong archive", "wrong binary", "extra", "link", "path"):
                with self.subTest(kind=kind, case=variant), TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    archive = root / ("host." + kind)
                    entry = "../" + name if variant == "path" else name
                    if kind == "zip":
                        with zipfile.ZipFile(archive, "w") as z:
                            member = zipfile.ZipInfo(entry)
                            if variant == "link":
                                member.external_attr = 0o120777 << 16
                            z.writestr(member, data)
                            if variant == "extra":
                                z.writestr("other", b"")
                    else:
                        with tarfile.open(archive, "w:gz") as t:
                            item = tarfile.TarInfo(entry)
                            item.size = len(data)
                            if variant == "link":
                                item.type = tarfile.SYMTYPE
                                item.linkname = "other"
                            t.addfile(item, io.BytesIO(data))
                            if variant == "extra":
                                t.addfile(tarfile.TarInfo("other"))
                    pin = dict(archive_bytes=archive.stat().st_size, binary=name, bytes=len(data),
                               archive_sha256=sha(archive.read_bytes()), sha256=sha(data))
                    if variant == "wrong archive":
                        pin["archive_sha256"] = "0" * 64
                    if variant == "wrong binary":
                        pin["sha256"] = "0" * 64
                    output = root / "output"
                    output.mkdir()
                    if variant == "valid":
                        self.assertEqual(unpack(archive, pin, output).read_bytes(), data)
                    else:
                        with self.assertRaises(ValueError):
                            unpack(archive, pin, output)
                        self.assertFalse((root / name).exists())
                        self.assertFalse((output / name).exists())


if __name__ == "__main__":
    unittest.main()
