"""No-device controls for the hosted candidate handoff."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from check_computer_notices import TARGETS, WORKSPACE, notice_path
from check_computer_session import EXCHANGE, RUST, digest, exchange, inspect_candidate, inspect_candidates


class SessionTests(unittest.TestCase):
    def test_unbound_and_truncated_replies(self):
        def read(data, kind="stop"):
            child = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data))
            return exchange(child, "correct", {"type": kind})

        for body in (b"{}", b"[]", b'{"session":"wrong"}'):
            with self.assertRaisesRegex(ValueError, "wrong Computer session"):
                read(len(body).to_bytes(4, "big") + body)
        for wire in (b"", b"\x00" * 4, b"\xff" * 4, b"\0\0\0\5{}"):
            with self.assertRaises(ValueError):
                read(wire)
        for extra in ('"session":"correct"', '"type":"ready","type":"ready"', '"id":true',
                      '"major":true', '"minor":false', '"max_frame":65536.0', '"id":NaN'):
            body = ('{"session":"correct",' + extra + '}').encode()
            with self.assertRaises(ValueError):
                read(len(body).to_bytes(4, "big") + body)
        with self.assertRaisesRegex(ValueError, "length"):
            read((1025).to_bytes(4, "big"), "hello")

    def test_require_complete_matrix(self):
        with TemporaryDirectory() as temp, patch.dict("os.environ", GITHUB_RUN_ATTEMPT="1"):
            with self.assertRaisesRegex(ValueError, "missing or extra"):
                inspect_candidates("kit", Path(temp))

    def test_require_exact_source_kit_report_and_no_device_claim(self):
        for target, feature in TARGETS.items():
            if feature == "atspi":
                continue
            with self.subTest(target=target), TemporaryDirectory() as temp:
                root = Path(temp)
                archive = root / f"talos-computer-0.1.0-{target}.tbnd"
                archive.write_bytes(b"test")
                receipt = root / f"{target}.json"
                data = dict(source="a" * 40, target=target, feature=feature, run="9", attempt="1",
                            lock_sha256=digest(WORKSPACE / "Cargo.lock"), asset=archive.name,
                            bytes=4, sha256=digest(archive), helper_sha256="b" * 64,
                            helper_bytes=8, rust=RUST, notices_sha256=digest(notice_path(target)),
                            exchange=EXCHANGE, device=False, installed_host=False)
                args = ("kit", root, target, data["source"], "9", "1")
                receipt.write_text(json.dumps(data))
                with patch("verify_language_bundles.require_output") as report, patch("sys.stdout"):
                    inspect_candidate(*args)
                    command, expected, _ = report.call_args.args
                    self.assertEqual(command, ["kit", "inspect-native", "--target", target, archive])
                    suffix = ".exe" if feature == "windows-uia" else ""
                    self.assertIn(f"plugins/talos-computer/helper{suffix} 8 sha256:", expected)
                    self.assertIn(data["notices_sha256"], expected)
                    report.side_effect = ValueError("wrong static inspection")
                    with self.assertRaisesRegex(ValueError, "wrong static"):
                        inspect_candidate(*args)
                for changed in [dict(source="f" * 40), dict(run="8"), dict(attempt="2"),
                                dict(device=True), dict(installed_host=0), dict(exchange=EXCHANGE[:-1]),
                                dict(sha256="0" * 64), dict(notices_sha256="1" * 64),
                                dict(helper_bytes=True), dict(rust="other"), dict(extra="x")]:
                    receipt.write_text(json.dumps(data | changed))
                    with self.assertRaises(ValueError):
                        inspect_candidate(*args)


if __name__ == "__main__":
    unittest.main()
