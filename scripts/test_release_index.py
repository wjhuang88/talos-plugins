"""Offline checks for public version discovery and the reviewed input boundary."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import release_index as index
from check_computer_notices import TARGETS


def load(name):
    return json.loads((index.ROOT / name).read_bytes())


class Discovery(unittest.TestCase):
    def setUp(self):
        self.name = "languages-0.1.0"
        self.rev = "0.1.0"
        self.manifest = load("languages-0.1.0.json")
        self.verification = load("languages-0.1.0-verification.json")
        self.pin = index.STABLE[self.name][1]

    def test_current_packages(self):
        index.check(index.ROOT)
        feed = load("index.json")
        self.assertEqual((feed["schema_version"], feed["repository"]), (1, "wjhuang88/talos-plugins"))
        rows = feed["packages"]
        self.assertEqual(set(index.NATIVE), set(TARGETS))
        ids = "go javascript typescript c cpp java kotlin c-sharp dart swift bash powershell lua php ruby"
        ids += " json toml sql html css markdown rust python"
        expected = {("talos-language-" + lang, "portable", "stable") for lang in ids.split()}
        expected.update(("talos-language-" + lang, "portable", "preview") for lang in ("rust", "python"))
        expected.update(("talos-computer", triple, "preview") for triple in index.NATIVE)
        self.assertEqual([(p["id"], p["target"], p["channel"]) for p in rows], sorted(expected))
        self.assertEqual(len(rows), 30)
        self.assertEqual([p["target"] for p in rows if p["secondary_support"]], ["x86_64-apple-darwin"])
        for p in rows:
            component = p["component"]
            self.assertEqual(component["id"], p["id"])
            self.assertEqual(p["host_protocol"], {"min": 1, "max": 1})
            self.assertEqual(p["tbnd_version"], 1)
            self.assertEqual(p["url"], f"{index.BASE}/releases/download/{p['tag']}/{p['asset']}")
            profile = p["manifest_schema"], component["abi"], component["carrier"], p["symbol_protocol"]
            if p["id"] == "talos-computer":
                self.assertEqual(profile, (4, 1, "helper", None))
                self.assertEqual(component["capability"], "computer")
                self.assertNotIn("gnu", p["target"])
            else:
                self.assertEqual(profile, (3, 2, "wasm", 1))
                self.assertTrue(p["asset"].startswith(p["sha256"] + "."))
        for lang in ("rust", "python"):
            preview, stable = [p for p in rows if p["id"] == "talos-language-" + lang]
            self.assertEqual((preview["version"], stable["version"]), ("0.3.0", "0.3.2"))
            self.assertEqual(preview["component"], stable["component"])
            self.assertNotEqual(preview["sha256"], stable["sha256"])
            self.assertNotEqual(preview["tag_sha"], preview["source"])
            self.assertEqual(stable["tag_sha"], stable["source"])

    def test_windows_action_preview_replaces_only_the_legacy_lookup(self):
        old_batch = load("previews-2026-12-29.json")
        new_batch = load("previews-2026-12-30-windows.json")
        old = [index.package(p, "preview") for p in old_batch["packages"]]
        row, = new_batch["packages"]
        current = index.package(row, "preview")
        windows = "x86_64-pc-windows-msvc"
        previous, = (p for p in old if p["target"] == windows)
        self.assertEqual((previous["version"], current["version"]), ("0.1.0", "0.2.0"))
        self.assertEqual((current["id"], current["target"]), ("talos-computer", windows))
        self.assertNotEqual(previous["sha256"], current["sha256"])
        self.assertNotEqual(previous["component"]["sha256"], current["component"]["sha256"])
        expected = [current if p == previous else p for p in index.latest(old)]
        self.assertEqual(index.latest([current, *old]), expected)
        self.assertEqual(index.latest([*old, current]), expected)
        history = list(index.history(index.ROOT))
        self.assertIn(previous, history)
        self.assertIn(current, history)
        self.assertEqual([p for p in load("index.json")["packages"] if p["channel"] == "preview"], expected)

    def test_refuse_invalid_windows_preview_evidence(self):
        batch = load("previews-2026-12-30-windows.json")
        row, = batch["packages"]
        for change in (dict(draft=True), dict(immutable=False), dict(prerelease=False)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                index.public(batch | change, True)
        for change in (dict(version="0.1.0"), dict(target="aarch64-apple-darwin"),
                       dict(tag_sha="0" * 40), dict(asset_id=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                index.package(row | change, "preview")
        with self.assertRaises(ValueError):
            index.package(row, "stable")

    def test_latest_is_numeric_per_key_and_order_independent(self):
        base = self.manifest["packages"][0]

        def release(rev, number):
            p = dict(base, version=rev, target="portable", channel="stable", release_id=number,
                     asset_id=number, tag="v" + rev, source="a", tag_sha="a",
                     attested_payload_sha256="b", published_at="now")
            return p

        old, new = release("1.9.12", 1), release("1.10.2", 2)
        preview = dict(release("2.0.0", 3), channel="preview")
        for records in ([new, preview, old], [old, new, preview]):
            self.assertEqual(index.latest(records), [preview, new])
        for records in ([], [old, old], [old, dict(old, asset_id=4)], [old, dict(new, asset_id=1)],
                        [old, dict(new, release_id=1)], [old, dict(new, tag=old["tag"])]):
            with self.assertRaises(ValueError):
                index.latest(records)

    def test_separate_manifests_at_the_same_version(self):
        entries = []
        for i, name in enumerate(("go-0.1.0", "javascript-0.1.0")):
            doc = dict(self.manifest, packages=[self.manifest["packages"][i]])
            proof = dict(self.verification, results=[self.verification["results"][i]])
            pin = sha256(json.dumps(doc).encode()).hexdigest()
            proof["manifest_sha256"] = pin
            proof["manifest"] = f"{index.BASE}/blob/{proof['publisher_commit']}/docs/releases/{name}.json"
            entries.extend(index.languages(doc, proof, name, self.rev, pin))
        self.assertEqual([x["id"] for x in index.latest(entries)],
                         ["talos-language-go", "talos-language-javascript"])

    def test_bad_versions(self):
        for v in ("01.0.0", "1.0", "v1.0.1", "0.3.0-rc", "1.0.0+build", "2.0.-1", "1.0.０", "1.0.0\n",
                  "1000" * 20 + ".0.0", True, 1.0, None):
            with self.subTest(version=v), self.assertRaises(ValueError):
                index.version(v)

    def test_reject_mixed_public_evidence(self):
        for field, value in (("immutable", False), ("prerelease", True), ("draft", True),
                             ("source", "0" * 40), ("review", "requested"), ("source_ci", 1),
                             ("attestation_type", "unknown"), ("manifest_sha256", "0" * 64),
                             ("kit_versions", ["unknown", "unknown"]), ("publisher_commit", "main"),
                             ("publication_environment", "test")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(index.languages(self.manifest, self.verification | {field: value}, self.name, self.rev, self.pin))
        for field in ("download_sha256", "download_bytes", "release_id", "asset_id", "kits_passed"):
            proof = copy.deepcopy(self.verification)
            proof["results"][0][field] = 0
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(index.languages(self.manifest, proof, self.name, self.rev, self.pin))
        self.verification["results"].pop()
        with self.assertRaises(ValueError):
            list(index.languages(self.manifest, self.verification, self.name, self.rev, self.pin))

    def test_reject_incompatible_or_redirected_packages(self):
        for field, value in (("schema", 4), ("symbol_protocol", True), ("tbnd", 1.0), ("language_abi", 1),
                             ("host_protocol", 2), ("capability_version", "2.0.0"), ("target", "x86_64")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(index.languages(self.manifest | {field: value}, self.verification, self.name, self.rev, self.pin))
        for field, value in (("tag", "latest"), ("url", "https://example.org"), ("id", "talos-language-go/"),
                             ("asset", "other.tbnd"), ("capability", "language.yaml"), ("wasm_sha256", "A" * 64)):
            doc = copy.deepcopy(self.manifest)
            doc["packages"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                list(index.languages(doc, self.verification, self.name, self.rev, self.pin))
        p = load("previews-2026-12-29.json")["packages"][0]
        for change in (dict(target="x86_64-unknown-linux-gnu"), dict(sha256="abc"),
                       dict(published_at="2026-1-01T05:01:26Z"),
                       dict(tag="bundle-talos-computer-v0.1.0-windows"), dict(bytes=True)):
            with self.assertRaises(ValueError):
                index.package(p | change, "preview")
        with self.assertRaises(ValueError):
            index.package(p, "stable")

    def test_unreviewed_duplicate_or_oversized_input(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "sample.json"
            for raw in (b'{"repository":"wjhuang88/talos-plugins","x":{"key":0,"key":1}}',
                        b'{"repository":"wjhuang88/talos-plugins","x":NaN}',
                        b'{"repository":"wjhuang88/talos-plugins","x":1.0}',
                        b'{"repository":"elsewhere"}', b"\xff", b"", b" " * (index.BOUND + 1)):
                p.write_bytes(raw)
                with self.assertRaises(ValueError):
                    index.read(p, sha256(raw).hexdigest())
            p.write_bytes(b'{"repository":"wjhuang88/talos-plugins"}')
            with self.assertRaises(ValueError):
                index.read(p, "0" * 64)

    def test_distinct_artifacts_and_consistent_native_tags(self):
        rows = load("previews-2026-12-29.json")["packages"]
        old = next(p for p in rows if p["id"] == "talos-language-rust")
        with self.assertRaises(ValueError):
            index.package(dict(old, tag_sha=old["source"]), "preview")
        mac = [index.package(p, "preview") for p in rows if p["target"].endswith("darwin")]
        self.assertEqual(len(index.latest(mac)), 2)
        for change in (dict(asset_id=mac[0]["asset_id"]), dict(release_id=1),
                       dict(attested_payload_sha256="a" * 64), dict(source="a" * 40)):
            with self.assertRaises(ValueError):
                index.latest([mac[0], mac[1] | change])

    def test_stale_or_malformed_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for p in index.ROOT.glob("*.json"):
                (root / p.name).write_bytes(p.read_bytes())
            file = root / "index.json"
            raw = file.read_bytes()
            index.check(root)
            # Unregistered files do not grant an entry.
            (root / "draft.json").write_text("{}")
            index.check(root)
            for bad in (raw.replace(b'"schema_version": 1', b'"schema_version": 2'),
                        raw.replace(b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1'),
                        raw.replace(b'"abi": 2', b'"abi": 3'), raw[:-1], raw + b"\n", b"{}"):
                file.write_bytes(bad)
                with self.assertRaises(ValueError):
                    index.check(root)
            file.write_bytes(raw)
            (root / "languages-0.1.0-verification.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                index.check(root)


if __name__ == "__main__":
    unittest.main()
