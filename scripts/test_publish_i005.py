"""Offline adversarial and happy paths for the one I005 dispatch."""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch

import publish_i005 as job


HEAD = "a" * 40
INPUTS = dict(main=HEAD, build="64", inventory=job.PIN)
CONTEXT = dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY=job.REPO,
               GITHUB_REPOSITORY_ID="1492908369", GITHUB_ACTOR_ID="6157210",
               GITHUB_ACTOR="wjhuang88", GITHUB_TRIGGERING_ACTOR="wjhuang88",
               GITHUB_RUN_ATTEMPT="1", GITHUB_REF="refs/heads/main", GITHUB_REF_PROTECTED="true",
               GITHUB_WORKFLOW_REF=f"{job.REPO}/.github/workflows/publish-i005.yml@refs/heads/main",
               GITHUB_SHA=HEAD, GITHUB_WORKFLOW_SHA=HEAD, REVIEW_INPUTS=json.dumps(INPUTS))


class DirectPublication(TestCase):
    def setUp(self):
        self.rows = job.reviewed_packages()
        self.p = self.rows[0]
        self.p["bytes"] = 3
        self.p["sha256"] = sha256(b"abc").hexdigest()
        self.p["notes_sha256"] = sha256(b"Notes").hexdigest()
        self.base = f"releases/{self.p['release_id']}"
        self.url = f"{job.API}/{self.p['release_id']}"
        self.asset = dict(name=self.p["asset"], id=self.p["asset_id"], size=3, state="uploaded",
                          digest="sha256:" + self.p["sha256"], uploader=dict(id=job.OWNER),
                          browser_download_url=self.p["url"], content_type="application/octet-stream",
                          label="", url=f"{job.API}/assets/{self.p['asset_id']}")
        self.public = dict(id=self.p["release_id"], url=self.url, assets_url=self.url + "/assets",
                           author=dict(id=job.OWNER), tag_name=self.p["tag"], name=self.p["title"],
                           body="Notes", target_commitish=job.SOURCE, prerelease=False, draft=False,
                           immutable=True, published_at="2026-12-28T00:00:00Z", assets=[self.asset],
                           html_url=f"https://github.com/{job.REPO}/releases/tag/{self.p['tag']}")
        self.draft = dict(self.public, draft=True, immutable=False, published_at=None)
        self.tag = dict(ref="refs/tags/" + self.p["tag"], object=dict(type="commit", sha=job.SOURCE))
        self.calls = {self.base: self.draft, self.base + "/assets?per_page=100": [self.asset],
                      "git/ref/tags/" + self.p["tag"]: self.tag}
        self.enterContext(patch.dict(os.environ, {**CONTEXT, "GH_TOKEN": "test"}, clear=True))
        self.enterContext(patch.object(job, "read", side_effect=self.calls.__getitem__))
        self.api = self.enterContext(patch.object(job, "api", return_value=b"abc"))
        self.head = self.enterContext(patch.object(job, "protected_head", return_value=HEAD))
        self.git = self.enterContext(patch.object(job, "run", return_value=HEAD.encode()))
        self.build = self.enterContext(patch.object(job, "confirm_build", return_value=1))
        self.connect = self.enterContext(patch.object(job.http.client, "HTTPSConnection"))
        self.client = self.connect.return_value
        self.reply = self.client.getresponse.return_value
        self.reply.status = 200
        self.reply.read.return_value = json.dumps(self.public).encode()
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_pinned_inventory_and_job(self):
        rows = job.reviewed_packages()
        self.assertEqual([r["language"] for r in rows], ["rust", "python"])
        self.assertEqual(sum(p["bytes"] for p in rows), 966864)
        self.assertEqual(job.SOURCE, "b81af3dbbcce7f91bb842a6152cbb1a33c065913")
        with patch.object(job, "PIN", "0" * 64), self.assertRaises(ValueError):
            job.reviewed_packages()
        text = Path(".github/workflows/publish-i005.yml").read_text()
        self.assertEqual(text.count("uses:"), 1)
        self.assertEqual(text.count("write"), 1)
        self.assertEqual(text.count("run:"), 1)
        triggers = text.split("\non:\n")[1].split("\npermissions:")[0].splitlines()
        self.assertEqual([x for x in triggers if not x.startswith("    ") and x], ["  workflow_dispatch:"])
        for guard in ("permissions: {}", "contents: write\n      actions: read",
                      "environment: language-release", "group: language-release\n  cancel-in-progress: false",
                      "github.sha == inputs.main", "github.ref_protected", "github.actor_id == '6157210'",
                      "github.triggering_actor == 'wjhuang88'", "github.run_attempt == '1'",
                      "github.repository_id == '1492908369'", "github.ref == 'refs/heads/main'",
                      "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                      "persist-credentials: false", "run: python3 -B scripts/publish_i005.py"):
            self.assertIn(guard, text)

    def test_two_successful_builds_and_exact_dispatch(self):
        self.assertEqual(job.check_dispatch(), HEAD)
        self.assertEqual([(a.args[0].commit, a.args[0].build) for a in self.build.call_args_list],
                         [(job.SOURCE, str(job.BUILD)), (HEAD, "64")])
        for key in CONTEXT:
            with self.subTest(key=key), patch.dict(os.environ, {key: "x"}), self.assertRaises(ValueError):
                job.check_dispatch()
        for change in (dict(main=job.SOURCE), dict(inventory="0" * 64), dict(build="06"), dict(extra="1")):
            with self.subTest(change=change), patch.dict(os.environ, REVIEW_INPUTS=json.dumps(INPUTS | change)), \
                    self.assertRaises(ValueError):
                job.check_dispatch()
        for attempts in ([2], [1, 2]):
            self.build.side_effect = attempts
            with self.assertRaises(ValueError):
                job.check_dispatch()
        self.git.return_value = job.SOURCE.encode()
        with self.assertRaises(ValueError):
            job.check_dispatch()
        self.connect.assert_not_called()

    def test_draft_and_public_metadata(self):
        job.ready(self.p, HEAD)
        self.api.assert_called_once_with(self.asset["url"], size=3)
        for key, value in dict(id=11, name="Other", body="changed", author=dict(id=1), tag_name="t",
                               target_commitish=HEAD, prerelease=True, draft=False, immutable=True,
                               published_at="now", assets=[], url="elsewhere", assets_url="elsewhere").items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                job.check_release(self.p, self.draft | {key: value}, True)
        for key, value in dict(id=17, size=2, state="new", url="elsewhere", name="x",
                               digest="sha256:" + "0" * 64, uploader=dict(id=1), label="other",
                               content_type="text/plain", browser_download_url="elsewhere").items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                job.check_assets(self.p, [self.asset | {key: value}], True)
        self.connect.assert_not_called()

    def test_both_inventories_and_final_reread(self):
        for extra in ([], [self.asset, self.asset], [dict(self.asset, id=99)],
                      [dict(self.asset, browser_download_url=f"{job.WEB}/untagged-x/{self.p['asset']}")]):
            with patch.dict(self.calls, {self.base + "/assets?per_page=100": extra}), self.assertRaises(ValueError):
                job.ready(self.p, HEAD)
        self.head.return_value = job.SOURCE
        with self.assertRaises(ValueError):
            job.ready(self.p, HEAD)
        self.head.return_value = HEAD
        for bad in (b"abd", b"ab"):
            self.api.return_value = bad
            with self.assertRaises(ValueError):
                job.ready(self.p, HEAD)
        self.api.return_value = b"abc"
        with patch.object(job, "read", side_effect=[self.draft, [self.asset], self.public]), \
                self.assertRaises(ValueError):
            job.ready(self.p, HEAD)
        self.connect.assert_not_called()

    def test_both_protected_tags_required_before_each_write(self):
        expected = [dict(ref="refs/tags/" + p["tag"], object=dict(type="commit", sha=job.SOURCE))
                    for p in self.rows]
        for index in range(6):
            for error in (dict(ref="another"), dict(object=dict(type="tag", sha=job.SOURCE)),
                          dict(object=dict(type="commit", sha=HEAD))):
                replies = expected * 3
                replies[index] = dict(replies[index], **error)
                with self.subTest(index=index, error=error), patch.object(job, "read", side_effect=replies), \
                        patch.object(job, "ready"), patch.object(job, "publish_once") as write:
                    with self.assertRaises(ValueError):
                        job.publish()
                    self.assertEqual(write.call_count, int(index >= 4))
        self.connect.assert_not_called()

    def test_changed_build_or_main_stops_publication(self):
        for i in range(3):
            with self.subTest(i=i), patch.object(job, "check_tags"), patch.object(job, "ready"), \
                    patch.object(job, "publish_once") as write:
                self.build.side_effect = [1, 1] * i + [1, 2]
                with self.assertRaises(ValueError):
                    job.publish()
                self.assertEqual(write.call_count, int(i == 2))
                self.build.side_effect = None
                self.head.side_effect = [HEAD] * i + [job.SOURCE]
                with self.assertRaises(ValueError):
                    job.publish()
                self.assertEqual(write.call_count, 2 * int(i == 2))
                self.head.side_effect = None

    def test_whole_batch_and_interruption(self):
        with patch.object(job, "ready") as check, patch.object(job, "publish_once") as write, \
                patch.object(job, "check_tags") as tags:
            job.publish()
            self.assertEqual(tags.call_count, 3)
            self.assertEqual(self.build.call_count, 6)
            self.assertEqual([x.args[0]["language"] for x in check.call_args_list], job.LANGUAGES * 2)
            self.assertEqual([x.args[0]["language"] for x in write.call_args_list], job.LANGUAGES)
            for index, sent in [(0, 0), (1, 0), (2, 0), (3, 1)]:
                write.reset_mock()
                check.side_effect = [None] * index + [ValueError("changed")]
                with self.assertRaises(ValueError):
                    job.publish()
                self.assertEqual(write.call_count, sent)
            write.reset_mock()
            check.side_effect = None
            write.side_effect = [None, TimeoutError("lost")]
            with self.assertRaises(TimeoutError):
                job.publish()
            self.assertEqual(write.call_count, 2)

    def test_only_reviewed_patch(self):
        self.calls[self.base] = self.public
        job.publish_once(self.p)
        self.connect.assert_called_once_with("api.github.com", timeout=60)
        self.client.request.assert_called_once()
        call = self.client.request.call_args
        self.assertEqual(call.args, ("PATCH", f"/repos/{job.REPO}/{self.base}"))
        self.assertEqual(json.loads(call.kwargs["body"]),
                         dict(draft=False, prerelease=False, make_latest="false"))
        self.client.close.assert_called_once()

    def test_no_retry_on_uncertain_write(self):
        self.calls[self.base] = self.public
        for status, body in [(302, b""), (403, b""), (502, b""), (200, b"x" * (2 * job.MIB + 1)),
                             (200, TimeoutError()), (200, b"{"), (200, b'{"id":1,"id":2}'),
                             (200, json.dumps(dict(self.public, immutable=False)).encode())]:
            self.connect.reset_mock()
            self.reply.status = status
            self.reply.read.side_effect = [body]
            with self.subTest(status=status), self.assertRaises((ValueError, TimeoutError)):
                job.publish_once(self.p)
            self.client.close.assert_called_once()
            self.client.request.assert_called_once()

    def test_mismatched_public_reread_and_tag(self):
        for change in (dict(immutable=False), dict(html_url="elsewhere"), dict(prerelease=True)):
            self.calls[self.base] = self.public | change
            with self.assertRaises(ValueError):
                job.publish_once(self.p)
        self.calls[self.base] = self.public
        for item in (dict(type="tag", sha=job.SOURCE), dict(type="commit", sha=HEAD)):
            self.tag["object"] = item
            with self.assertRaises(ValueError):
                job.publish_once(self.p)
        self.assertEqual(self.client.request.call_count, 5)


if __name__ == "__main__":
    main()
