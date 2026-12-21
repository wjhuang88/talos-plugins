"""Offline checks for the two immutable GitHub previews. Never contact GitHub here."""
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_published_languages as live
from test_language_sessions import report


def first_offer(language):
    pin = live.PREVIEWS[language]
    name = "talos-language-" + language
    url = f"https://github.com/wjhuang88/talos-plugins/releases/download/bundle-{name}-v0.3.0/"
    chain = [dict(role=role, version=1, sha256=pin[role],
                  expires="2027-12-20T14:10:19Z" if role == "root" else live.EXPIRES,
                  signers=[role, role + "2"] if role in {"root", "targets"} else [role])
             for role in ("root", "timestamp", "snapshot", "targets")]
    release = dict(custom=dict(schema_version=2, bundle_id=name, version="0.3.0", target="portable"),
                   hashes=dict(sha256=pin["archive"]), length=pin["size"])
    current = dict(schema_version=3, https_source=url, pin=pin["root"], release=release,
                   root_sha256=pin["root"], root_version=1, signers=["targets", "targets2"])
    return dict(schema_version=3, source=url, destination="store", bundle_id=name,
                download=dict(domain="talos.language-download.v1", language=language, abi=2, target="portable",
                              component_id=name, carrier="wasm", capability="language." + language,
                              file=f"targets/{pin['archive']}.{name}-0.3.0-portable.tbnd"),
                earliest_expiry=live.EXPIRES, initial_root_sha256=pin["root"], operation=dict(install="0.3.0"),
                final_root=chain[0].copy(), prior_selection=None, prior_trust_sha256=None, blocked=None,
                proposed_selection=dict(schema_version=3, current=current, previous=None), verified_chain=chain)


class PublishedLanguages(unittest.TestCase):
    def test_expired_grant_stops_before_downloading_anything(self):
        with patch.object(live, "datetime") as clock, patch.object(live, "published_cli") as cli:
            clock.now.return_value = live.GRANT_END
            with self.assertRaisesRegex(ValueError, "expired"):
                live.verify("x86_64-unknown-linux-musl")
            cli.assert_not_called()
            clock.now.return_value -= timedelta(seconds=1)
            live.check_deadline()

    @patch.object(live, "check_deadline")
    def test_mixed_offers_fail_even_with_a_fresh_digest(self, _):
        for language in ("rust", "python"):
            def check(value, verified=False):
                return live.download_approval(dict(report(value), archive_verified=verified), language, "store")

            good = first_offer(language)
            self.assertEqual(check(good), report(good)["approval_sha256"])
            with self.assertRaises(ValueError):
                check(good, True)
            other = live.PREVIEWS["rust" if language == "python" else "python"]
            for path, wrong in [
                (("source",), "https://example.org/"), (("destination",), "another"),
                (("initial_root_sha256",), other["root"]), (("blocked",), "excluded"),
                (("prior_trust_sha256",), "0" * 64), (("prior_selection",), {}),
                (("download", "language"), "go"), (("download", "file"), "targets/other.tbnd"),
                (("verified_chain", 2, "sha256"), other["snapshot"]),
                (("verified_chain", 3, "signers"), ["a", "a"]),
                (("verified_chain", 0, "version"), 2), (("earliest_expiry",), "2028-01-01T00:00:00Z"),
                (("proposed_selection", "current", "https_source"), "https://example.org/"),
                (("proposed_selection", "current", "release", "hashes", "sha256"), other["archive"]),
                (("proposed_selection", "current", "release", "length"), other["size"]),
                (("proposed_selection", "current", "release", "custom", "version"), "0.3.1"),
                (("proposed_selection", "saved_choice"), True),
            ]:
                changed = deepcopy(good)
                cursor = changed
                for key in path[:-1]:
                    cursor = cursor[key]
                cursor[path[-1]] = wrong
                with self.subTest(language=language, path=path), self.assertRaises(ValueError):
                    check(changed)

    @patch.object(live, "check_deadline")
    def test_wrong_archive_stops_before_session_selection(self, _):
        with TemporaryDirectory() as directory:
            store = Path(directory)
            version = store / "talos-language-rust/versions/0.3.0"
            version.mkdir(parents=True)
            (version / "bundle.tbnd").write_bytes(bytes(live.PREVIEWS["rust"]["size"]))
            with self.assertRaisesRegex(ValueError, "digest"):
                live.session_choice({}, {}, {}, "rust", store)

    def test_workflow_keeps_online_checks_opt_in_and_read_only(self):
        text = Path(".github/workflows/language.yml").read_text(encoding="utf-8")
        self.assertIn("      public_previews:\n", text)
        self.assertIn("        default: false\n        type: boolean", text)
        self.assertIn("permissions:\n  contents: read", text)
        self.assertNotIn(": write", text)
        self.assertNotIn("language-release", text)
        self.assertEqual(text.count("if: github.event_name == 'workflow_dispatch' && inputs.public_previews"), 2)
        self.assertEqual(text.count("python -B scripts/check_published_languages.py"), 2)


if __name__ == "__main__":
    unittest.main()
