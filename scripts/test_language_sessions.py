"""Reject plausible output without the matching language routes and preview."""
import hashlib
import json
import unittest

from check_language_sessions import approval, check_result, check_roots


def report(preview):
    data = json.dumps(preview, sort_keys=True, separators=(",", ":")).encode()
    return {"preview": preview, "approval_sha256": hashlib.sha256(data).hexdigest()}


class LanguageSession(unittest.TestCase):
    def test_signing_receipts_must_match_each_language_once(self):
        pins = {"rust": "a" * 64, "python": "b" * 64}
        rows = {f"signed/talos-language-{lang}/metadata/1.root.json": (pin, 100)
                for lang, pin in pins.items()}
        log = "".join(f"{lang} disposable test root SHA-256 {pin} expires tomorrow\n"
                      for lang, pin in pins.items())
        check_roots(rows, log)
        for wrong in ("", log + log, log.replace(pins["rust"], pins["python"])):
            with self.assertRaises(ValueError):
                check_roots(rows, wrong)
        rows["signed/talos-language-python/metadata/1.root.json"] = (pins["rust"], 100)
        with self.assertRaises(ValueError):
            check_roots(rows, log.replace(pins["python"], pins["rust"]))

    def test_rejects_wrong_binding_even_with_a_consistent_digest(self):
        expected = {"module_sha256": "a" * 64, "initial_root_sha256": "b" * 64,
                    "bundle_id": "talos-language-rust", "abi": 2}
        correct = report(expected)
        self.assertEqual(approval(correct, expected), correct["approval_sha256"])
        for key, replacement in (("module_sha256", "b" * 64), ("initial_root_sha256", "a" * 64),
                                 ("bundle_id", "talos-language-python"), ("abi", 1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                approval(report({**expected, key: replacement}), expected)
        with self.assertRaises(ValueError):
            approval({**correct, "approval_sha256": "c" * 64}, expected)

    def test_requires_guest_dispatch_and_the_correct_symbols(self):
        languages = ["rust", "python", "go"]
        results = ["rust_sample", "python_sample", "go_sample"]

        def trace(*names):
            return "".join(f'language dispatch provider: "{name}", operation: "list_symbols"\n'
                           for name in names)

        good = trace("rust", "python")
        check_result(languages, results, good, active=True)
        check_result(languages, results, "", active=False)
        for events, replies, active in [
                ("", results, True), (good, results, False), (trace("python", "rust"), results, True),
                (good + trace("go"), results, True), (good, results[:-1], True),
                (good, ["not_rust_sample", *results[1:]], True), (good, results[::-1], True)]:
            with self.subTest(events=events, replies=replies, active=active), self.assertRaises(ValueError):
                check_result(languages, replies, events, active=active)


if __name__ == "__main__":
    unittest.main()
