"""Exercise the published Kit consumer without downloading or running a Kit."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from check_testkit_release import check
from verify_published_kit import verify


class TestKitRelease(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.binary = self.root / "talos-plugin-testkit-x86_64-unknown-linux-musl"
        self.metadata = self.binary.with_suffix(".json")
        self.binary.write_bytes(b"test executable")
        self.digest = hashlib.sha256(self.binary.read_bytes()).hexdigest()
        self.record = {
            "file": self.binary.name,
            "version": "1.2.3-rc.1",
            "source_commit": "a" * 40,
            "target": "x86_64-unknown-linux-musl",
            "bytes": 15,
            "sha256": self.digest,
            "bundle_schemas": {"directory": 1, "tbnd": 1, "manifest": 3, "native_manifest": 4},
            "language_abi": [1, 2],
            "commands": ["validate", "test", "verify", "inspect-native"],
        }
        self.metadata.write_text(json.dumps(self.record, indent=2) + "\n", encoding="utf-8")
        self.inputs = self.root, self.record["version"], self.digest, self.record["source_commit"]

    def test_record_digest_covers_downloaded_bytes(self):
        expected = hashlib.sha256(self.metadata.read_bytes()).hexdigest()
        self.assertEqual(check(*self.inputs), ("a" * 40, expected))

    def test_protocol_candidate_requires_explicit_selection_and_exact_commands(self):
        with self.assertRaisesRegex(ValueError, "commands"):
            check(*self.inputs, protocol_candidate=True)
        expected = [*self.record["commands"], "check-protocol"]
        self.metadata.write_text(json.dumps(self.record | {"commands": expected}), encoding="utf-8")
        checksum = hashlib.sha256(self.metadata.read_bytes()).hexdigest()
        self.assertEqual(check(*self.inputs, protocol_candidate=True), ("a" * 40, checksum))
        with self.assertRaisesRegex(ValueError, "commands"):
            check(*self.inputs)
        for commands in (expected[::-1], expected + ["check-protocol"], expected + ["run"]):
            self.metadata.write_text(json.dumps(self.record | {"commands": commands}), encoding="utf-8")
            with self.subTest(commands=commands), self.assertRaisesRegex(ValueError, "commands"):
                check(*self.inputs, protocol_candidate=True)

    def test_native_reports_follow_the_complete_runner_inventory(self):
        from test_computer_fixture import PLUGIN, TARGETS, inspect_signed

        directory = self.root / "targets"
        directory.mkdir()
        record = self.root / "fixture-record.txt"
        lines = []
        for target in TARGETS:
            for version in ("0.1.0", "0.1.1"):
                data = f"{target}/{version}".encode()
                digest = hashlib.sha256(data).hexdigest()
                archive = directory / f"{digest}.{PLUGIN}-{version}-{target}.tbnd"
                archive.write_bytes(data)
                if version == "0.1.0":
                    lines.append(f"{'a' * 40} 100 1 {target} {'b' * 64} 10 {digest} {len(data)}\n")
        record.write_bytes("".join(lines).encode("ascii"))

        with patch("verify_language_bundles.require_output") as report, patch("sys.stderr"):
            inspect_signed(self.binary, record, self.root)
            self.assertEqual(len(TARGETS), 5)
            self.assertEqual(report.call_count, 2 * len(TARGETS))
            for call in report.call_args_list:
                command, expected, _ = call.args
                self.assertEqual(command[:3], [self.binary, "inspect-native", "--target"])
                self.assertIn(command[3], command[4].name)
                self.assertIn("sha256:" + command[4].name.split(".")[0], expected)
                self.assertIn("10 sha256:" + "b" * 64, expected)
            report.side_effect = ValueError("bad component digest")
            with self.assertRaisesRegex(ValueError, "bad component digest"):
                inspect_signed(self.binary, record, self.root)
            report.side_effect = None
            for bad in [lines[:-1], lines[::-1], lines + lines[:1],
                        [lines[0].replace(lines[0].split()[6], "0" * 64), *lines[1:]]]:
                record.write_bytes("".join(bad).encode("ascii"))
                with self.assertRaises(ValueError):
                    inspect_signed(self.binary, record, self.root)
            for invalid in (b"x" * 2049, b"".join(line.encode() for line in lines).rstrip()):
                record.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    inspect_signed(self.binary, record, self.root)
            record.write_bytes("".join(lines).encode("ascii"))
            archive.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "differs"):
                inspect_signed(self.binary, record, self.root)
            archive.unlink()
            with self.assertRaisesRegex(ValueError, "number of Computer"):
                inspect_signed(self.binary, record, self.root)

    def test_input_pins(self):
        for version, digest in (("v1.2.3-rc.1", self.digest), ("1.2.3", "x" * 64)):
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "invalid Test Kit"):
                check(self.root, version, digest, self.record["source_commit"])

    def test_same_executable_from_another_revision(self):
        with self.assertRaisesRegex(ValueError, "record mismatch for source_commit"):
            check(self.root, self.record["version"], self.digest, "b" * 40)

    def test_invalid_release_commit(self):
        for commit in ("", "a" * 39, "x" * 40, "a" * 40 + "\n"):
            with self.subTest(commit=commit), self.assertRaisesRegex(ValueError, "invalid Test Kit source commit"):
                check(self.root, self.record["version"], self.digest, commit)

    def test_incompatible_record(self):
        for key, bad in (
            ("file", "kit.zip"), ("target", "aarch64-unknown-linux-musl"),
            ("bytes", 16), ("bytes", 15.0), ("sha256", "b" * 64), ("version", "1.2.3"),
            ("source_commit", None), ("source_commit", "a" * 39 + "\n"),
            ("bundle_schemas", {"directory": 1, "portable_zip": 2}),
            ("bundle_schemas", {"directory": 1, "tbnd": 1, "manifest": 3}),
            ("bundle_schemas", dict(self.record["bundle_schemas"], tbnd=True)),
            ("bundle_schemas", dict(self.record["bundle_schemas"], manifest=2)),
            ("bundle_schemas", dict(self.record["bundle_schemas"], native_manifest=3)),
            ("bundle_schemas", dict(self.record["bundle_schemas"], native_manifest=4.0)),
            ("commands", ["validate", "test", "verify"]),
            ("commands", ["inspect-native", "validate", "test", "verify"]),
            ("commands", ["validate", "test", "verify", "inspect-native", "run"]),
            ("language_abi", [1]),
        ):
            with self.subTest(key=key, value=bad), self.assertRaises(ValueError):
                self.metadata.write_text(json.dumps(self.record | {key: bad}), encoding="utf-8")
                check(*self.inputs)

    def test_missing_or_malformed_record(self):
        self.metadata.unlink()
        with self.assertRaises(ValueError):
            check(*self.inputs)
        original = json.dumps(self.record)
        for text in ("[]", "{", " " * 65536 + original,
                     json.dumps(self.record | {"unknown": 1}),
                     json.dumps({k: v for k, v in self.record.items() if k != "target"}),
                     '{"sha256":"wrong",' + original[1:],
                     original.replace('"tbnd": 1', '"tbnd": 2, "tbnd": 1')):
            with self.subTest(prefix=text[:25]), self.assertRaises(ValueError):
                self.metadata.write_text(text, encoding="utf-8")
                check(*self.inputs)

    def test_missing_or_changed_executable(self):
        self.binary.unlink()
        with self.assertRaises(ValueError):
            check(*self.inputs)
        self.binary.write_bytes(b"fake executable")
        with self.assertRaisesRegex(ValueError, "executable SHA-256 mismatch"):
            check(*self.inputs)
        self.record["sha256"] = hashlib.sha256(self.binary.read_bytes()).hexdigest()
        self.metadata.write_text(json.dumps(self.record), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "record mismatch for sha256"):
            check(*self.inputs)

    def simulate(self, *, manual=None, tag=None, record=None, program=None, fail_probe=False,
                 local_guests=None):
        version = self.record["version"]
        tag = tag if tag is not None else f"{'a' * 40}\trefs/tags/v{version}^{{}}\n"
        self.fetched = []
        self.probes = []

        def download(directory, name, requested, limit):
            self.assertEqual(requested, version)
            self.fetched.append(name)
            if name == self.metadata.name:
                data = record if record is not None else self.metadata.read_bytes()
            else:
                self.assertEqual(name, self.binary.name)
                data = program if program is not None else self.binary.read_bytes()
            (directory / name).write_bytes(data)

        def probe(command, **kwargs):
            self.probes.append(command)
            if local_guests is None:
                self.assertEqual(Path(command[1]).read_bytes(), self.binary.read_bytes())
                self.assertEqual(command[2:], [version, self.digest, "target/bundles", "target/signed"])
            else:
                self.assertEqual(command[1:3], ["-B", "scripts/test_local_languages.py"])
                self.assertEqual(Path(command[3]).read_bytes(), self.binary.read_bytes())
                self.assertEqual(command[4:], [local_guests])
            if fail_probe:
                raise subprocess.CalledProcessError(1, command)

        with patch("verify_published_kit.subprocess.check_output", return_value=tag), \
                patch("verify_published_kit.download", side_effect=download), \
                patch("verify_published_kit.subprocess.run", side_effect=probe):
            return verify(self.metadata, manual, local_guests=local_guests)

    def test_local_guests_require_the_reviewed_kit_and_a_successful_run(self):
        output = self.root / "local"
        self.assertIn(self.digest, self.simulate(local_guests=output))
        self.assertEqual(len(self.probes), 1)
        with self.assertRaises(subprocess.CalledProcessError):
            self.simulate(local_guests=output, fail_probe=True)
        with self.assertRaisesRegex(ValueError, "pinned Kit"):
            self.simulate(local_guests=output, manual=(self.record["version"], self.digest))
        self.assertFalse(self.fetched)
        self.metadata.write_bytes(b"null\n")
        with self.assertRaisesRegex(ValueError, "published Kit"):
            self.simulate(local_guests=output)
        self.assertFalse(self.probes)

    def test_new_candidate_cannot_replace_a_published_release(self):
        candidate = self.record | {"commands": [*self.record["commands"], "check-protocol"]}
        self.metadata.write_text(json.dumps(candidate), encoding="utf-8")
        for manual in (None, (self.record["version"], self.digest)):
            with self.subTest(manual=manual), self.assertRaisesRegex(ValueError, "commands"):
                self.simulate(manual=manual)
            self.assertEqual(self.fetched, [self.metadata.name])
            self.assertFalse(self.probes)

    def test_pinned_and_manual_release(self):
        for manual in (None, (self.record["version"], self.digest)):
            with self.subTest(manual=manual):
                result = self.simulate(manual=manual)
                self.assertEqual(self.fetched, [self.metadata.name, self.binary.name])
                self.assertEqual(len(self.probes), 1)
                self.assertIn(self.digest, result)
                self.assertIn(hashlib.sha256(self.metadata.read_bytes()).hexdigest(), result)
                self.assertIn(self.record["source_commit"], result)

    def test_only_explicit_pending_state_skips_automatic_download(self):
        with patch("verify_published_kit.subprocess.check_output") as lookup:
            self.metadata.write_bytes(b"null\n")
            self.assertIn("pending", verify(self.metadata))
            with self.assertRaisesRegex(ValueError, "published Kit"):
                verify(self.metadata, computer=(self.root / "record", self.root / "signed"))
            for data in (b"", b"{}", b"[]", b"false", b"null" + b" " * 65536):
                self.metadata.write_bytes(data)
                with self.assertRaises(ValueError):
                    verify(self.metadata)
            self.metadata.unlink()
            with self.assertRaises(ValueError):
                verify(self.metadata)
            lookup.assert_not_called()
        with self.assertRaises(ValueError):
            self.simulate(manual=("", ""))

    def test_reject_linked_pending_file(self):
        other = self.root / "other.json"
        other.write_bytes(b"null")
        self.metadata.unlink()
        self.metadata.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "regular Test Kit record"):
            verify(self.metadata)

    def test_bad_tag_stops_before_download(self):
        ref = "refs/tags/v1.2.3-rc.1"
        for tag in ("", "a" * 40 + "\t" + ref + "\n", "x" * 40 + "\t" + ref + "^{}\n",
                    ("a" * 40 + "\t" + ref + "^{}\n") * 2):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                self.simulate(tag=tag)
            self.assertFalse(self.fetched)
            self.assertFalse(self.probes)

    def test_tag_source_and_raw_pin_before_executable_download(self):
        for case in ({"record": self.metadata.read_bytes() + b" "},
                     {"tag": "b" * 40 + "\trefs/tags/v1.2.3-rc.1^{}\n"},
                     {"record": json.dumps(self.record | {"sha256": "0" * 64}).encode()},
                     {"record": json.dumps(self.record | {"bytes": 0}).encode()}):
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.simulate(**case)
            self.assertEqual(self.fetched, [self.metadata.name])
            self.assertFalse(self.probes)

    def test_tampered_program_and_failed_bundle_probe(self):
        for program in (b"", b"fake executable"):
            with self.assertRaises(ValueError):
                self.simulate(program=program)
            self.assertFalse(self.probes)
        with self.assertRaises(subprocess.CalledProcessError):
            self.simulate(fail_probe=True)


if __name__ == "__main__":
    unittest.main()
