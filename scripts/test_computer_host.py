"""Publication checks must stop before a wrong host or build is used."""
import hashlib
import io
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import tarfile
import unittest
from unittest.mock import call, patch
import zipfile

from check_computer_host import build_record, remove_windows_cli, unpack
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
    def test_only_temporary_sharing_violations_retry_unlink(self):
        root = Path("private")
        locked = PermissionError()
        locked.winerror = 32
        denied = PermissionError()
        denied.winerror = 5
        with patch("check_computer_host.time.sleep") as pause:
            with patch.object(Path, "unlink", autospec=True, side_effect=[locked, locked, None]) as remove:
                remove_windows_cli(root)
                self.assertEqual(remove.call_args_list, [call(root / "talos.exe")] * 3)
                self.assertEqual(pause.call_args_list, [call(0.025), call(0.05)])
            for error in (denied, PermissionError(), FileNotFoundError()):
                pause.reset_mock()
                with patch.object(Path, "unlink", side_effect=error) as remove:
                    with self.assertRaises(type(error)):
                        remove_windows_cli(root)
                    remove.assert_called_once()
                    pause.assert_not_called()
            with patch.object(Path, "unlink", side_effect=locked) as remove:
                with self.assertRaises(PermissionError):
                    remove_windows_cli(root)
                self.assertEqual(remove.call_count, 7)
                self.assertEqual(pause.call_count, 6)
                self.assertLess(sum(args[0][0] for args in pause.call_args_list), 2)

    @unittest.skipUnless(os.name == "nt", "requires Windows file sharing")
    def test_windows_closes_a_held_fixture_before_deletion(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            cli = root / "talos.exe"
            cli.write_bytes(b"inert fixture")
            with cli.open("rb") as reader, patch("check_computer_host.time.sleep",
                                                side_effect=lambda _: reader.close()) as pause:
                remove_windows_cli(root)
                pause.assert_called_once_with(0.025)
                self.assertFalse(cli.exists())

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
