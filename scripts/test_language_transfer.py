"""Exercise the operator procedure offline with the real packager and disposable files."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
from types import SimpleNamespace
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import transfer_language_release as operator


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


class GitHub:
    """Simulate GitHub reads and writes. The Rust packager runs locally."""

    def __init__(self, tag, commit, release_id):
        self.tag = tag
        self.commit = commit
        self.url = f"https://api.github.com/repos/wjhuang88/talos-plugins/releases/{release_id}"
        self.upload = f"https://uploads.github.com/repos/wjhuang88/talos-plugins/releases/{release_id}/assets"
        self.draft = True
        self.prerelease = True
        self.target = commit
        self.uploaded = []
        self.contents = {}
        self.release_id = release_id
        self.fail = ""
        self.reads = 0
        self.pages = []
        self.execute = operator.run

    def invoke(self, command, limit):
        if command[0] == "git":
            ref = "refs/tags/" + self.tag
            assert command == ["git", "ls-remote", "--tags", "--exit-code",
                               "https://github.com/wjhuang88/talos-plugins.git", ref, ref + "^{}"]
            return f"{'a' * 40}\t{ref}\n{self.commit}\t{ref}^{{}}\n".encode("ascii")
        if command[0] != "gh":
            assert command[1] in ("release-restore", "release-check-download")
            return self.execute(command, limit)
        assert command[:4] == ["gh", "api", "--hostname", "github.com"]
        url = command[-1]
        if "--method" in command:
            assert self.draft and command[4:7] == ["--method", "POST", "--input"]
            source = command[7]
            assert source.parent.parent.name == "verified"
            assert command[8:10] == ["-H", "Content-Type: application/octet-stream"]
            assert url == self.upload + "?name=" + source.name
            assert source.name not in self.contents
            self.uploaded.append(source.name)
            self.contents[source.name] = source.read_bytes()
            if self.fail == "lost reply":
                raise OSError("interrupted after write")
            item = self.assets()[-1]
            if self.fail == "ack":
                item["id"] = True
            if self.fail == "digest":
                item["digest"] = "sha256:" + "a" * 64
            return encode(item)
        if url.startswith(self.url.rsplit("/", 1)[0] + "/assets/"):
            assert command[4:6] == ["-H", "Accept: application/octet-stream"]
            asset, = [a for a in self.assets() if a["url"] == url]
            assert limit == asset["size"]
            value = self.contents[asset["name"]]
            self.reads += 1
            return value[::-1] if self.fail == "download" else value
        assert len(command) == 5
        assets = self.assets()
        if url == self.url:
            return encode(dict(id=self.release_id, url=self.url, draft=self.draft,
                               tag_name=self.tag, prerelease=self.prerelease, target_commitish=self.target,
                               immutable=not self.draft and self.fail != "mutable",
                               assets=assets, assets_url=self.url + "/assets",
                               upload_url=self.upload + ("bad" if self.fail == "host" else "{?name,label}"),
                               published_at=None if self.draft else "2026-12-19T00:00:00Z"))
        page = f"{self.url}/assets?per_page=100&page="
        assert url.startswith(page)
        first = (int(url.removeprefix(page)) - 1) * 100
        self.pages.append(first // 100 + 1)
        if self.fail == "extra page" and first == len(assets):
            return encode(assets[:1])
        if self.fail == "changed before timestamp" and assets:
            assets[0]["size"] += 1
        if self.fail == "changed after timestamp" and "timestamp.json" in self.contents:
            assets.pop()
        return encode(list(reversed(assets))[first:first + 100])

    def assets(self):
        slug = "untagged-123" if self.draft else self.tag
        browser = f"https://github.com/wjhuang88/talos-plugins/releases/download/{slug}"
        return [dict(id=i, state="uploaded", size=len(data), digest="sha256:" + sha256(data).hexdigest(),
                     url=f"{self.url.rsplit('/', 1)[0]}/assets/{i}", name=name,
                     browser_download_url=f"{browser}/{name}") for i, (name, data)
                in enumerate(self.contents.items(), 500)]


class Transfer(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.source = self.work / "files"
        self.source.mkdir()
        self.load("rust")
        self.checks = 0

    def load(self, language):
        bundle = f"talos-language-{language}"
        for item in (Path("target/signed") / bundle).glob("*/*"):
            shutil.copyfile(item, self.source / item.name)
        self.service = GitHub(f"bundle-{bundle}-v0.3.2", "1" * 40, 854)
        files = {p.name: dict(length=p.stat().st_size, sha256=sha256(p.read_bytes()).hexdigest())
                 for p in self.source.iterdir()}
        pin = sha256(encode(dict(bundle_id=bundle, files=files, schema_version=1))).hexdigest()
        self.values = [language, "0.3.2", "854", self.service.commit,
                       files["1.root.json"]["sha256"], pin]

    def call(self, action="upload-draft"):
        self.checks += 1
        self.out = self.work / f"check {self.checks}"
        args = operator.parse([action, *self.values, str(self.source), str(self.out),
                               "--packager", str(Path("target/debug/talos-plugin-package").resolve())])
        with patch.object(operator, "run", self.service.invoke):
            return json.loads(operator.transfer(args))

    def log(self):
        return [json.loads(row) for row in (self.out / "transfer.jsonl").read_text().splitlines()]

    def test_both_languages(self):
        for language in ("rust", "python"):
            if language == "python":
                self.source = self.work / "python"
                self.source.mkdir()
                self.load(language)
            order = sorted(p.name for p in self.source.iterdir() if p.name != "timestamp.json")
            order.append("timestamp.json")
            expected = self.call()
            self.assertEqual(self.service.uploaded, order)
            self.assertEqual(self.service.reads, len(order))
            rows = self.log()
            self.assertEqual([r["event"] for r in rows],
                             ["start"] + ["attempt", "acknowledged"] * len(order) + ["verified"])
            self.assertEqual([r["name"] for r in rows[2:-1:2]], order)
            self.assertEqual(rows[-1]["report"], expected)
            self.assertEqual(self.call("check-draft"), expected)
            self.service.draft = False
            self.assertEqual(self.call("check-public"), dict(expected, phase="public"))
            self.assertEqual(self.service.uploaded, order)
            self.assertEqual(self.service.reads, 3 * len(order))
            for name in order:
                self.assertEqual((self.source / name).read_bytes(), (self.out / "downloaded" / name).read_bytes())

    def test_refuse_branch_target_before_upload(self):
        self.service.target = "main"
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse(self.service.uploaded)

    def test_refuse_stable_draft_and_public_release(self):
        self.service.prerelease = False
        with self.assertRaises(ValueError):
            self.call()
        self.assertFalse(self.service.uploaded)
        self.service.prerelease = True
        self.call()
        self.service.prerelease = False
        with self.assertRaises(ValueError):
            self.call("check-draft")
        self.service.draft = False
        with self.assertRaises(ValueError):
            self.call("check-public")

    def test_stop_before_first_write(self):
        for i, bad in enumerate(["python", "1.0.0", "0854", "2" * 40, "3" * 64, "4" * 64]):
            with self.subTest(field=i):
                old = self.values[i]
                self.values[i] = bad
                with self.assertRaises(ValueError):
                    self.call()
                self.values[i] = old
        self.service.fail = "host"
        with self.assertRaises(ValueError):
            self.call()
        self.service.fail = ""
        self.service.contents["existing"] = b"saved"
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(self.service.uploaded, [])
        self.assertEqual(self.service.contents, {"existing": b"saved"})

    def test_writes_stop_on_errors(self):
        for failure, count in [("ack", 1), ("digest", 1), ("lost reply", 1),
                               ("changed before timestamp", 5), ("changed after timestamp", 6),
                               ("download", 6)]:
            with self.subTest(failure=failure):
                self.service.contents.clear()
                self.service.uploaded.clear()
                self.service.fail = failure
                with self.assertRaises((ValueError, OSError)):
                    self.call()
                self.assertEqual(len(self.service.uploaded), count)
                self.assertEqual("timestamp.json" in self.service.uploaded, count == 6)
                self.assertNotIn("verified", [row["event"] for row in self.log()])
                if count == 1:
                    self.assertEqual(self.log()[-1]["event"], "attempt")
                with self.assertRaises(ValueError):
                    self.call()
                self.assertEqual(len(self.service.uploaded), count)

    def test_reject_mutable_and_wrong_phase(self):
        self.call()
        self.service.draft = False
        self.service.fail = "mutable"
        for action in ["check-public", "check-draft", "upload-draft"]:
            with self.assertRaises(ValueError):
                self.call(action)
        self.assertEqual(len(self.service.uploaded), 6)

    def test_page_boundary(self):
        args = SimpleNamespace(action="check-draft", release_id="854", commit=self.service.commit)
        for count in (99, 100, 101, 200):
            with self.subTest(count=count), patch.object(operator, "run", self.service.invoke):
                self.service.contents = {str(i): b"file" for i in range(count)}
                expected = {name: dict(length=4, sha256=sha256(b"file").hexdigest())
                            for name in self.service.contents}
                self.service.pages.clear()
                self.service.fail = ""
                entries, evidence = operator.capture(args, expected, self.service.tag, True)
                self.assertEqual(entries.keys(), expected.keys())
                self.assertEqual(self.service.pages, list(range(1, count // 100 + 2)))
                self.assertEqual(len(json.loads(evidence["assets.json"])), (count + 99) // 100)
                if count % 100 == 0:
                    self.service.fail = "extra page"
                    with self.assertRaises(ValueError):
                        operator.capture(args, expected, self.service.tag, True)

    def test_stalled_child_fails(self):
        with patch.object(operator, "TIMEOUT", 0.25), self.assertRaises(ValueError):
            operator.run([sys.executable, "-c", "import time; time.sleep(15)"], 1024)

    def test_reject_unbounded_or_malformed_data(self):
        with self.assertRaises(ValueError):
            operator.run([sys.executable, "-c", "print('x'*65537)"], 1024)
        with self.assertRaises(ValueError):
            operator.decode(b'{"id":1,"id":1}')


if __name__ == "__main__":
    unittest.main()
