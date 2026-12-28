"""Run the manual prerelease job against the transfer fixture without network access."""
from contextlib import redirect_stdout
from copy import deepcopy
import http.client
import io
import json
import os
from pathlib import Path
import sys
from textwrap import dedent
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_language_draft as draft
import test_language_transfer as fixture

WORKFLOW = Path(".github/workflows/publish-language.yml")
PACKAGER = Path("target/debug/talos-plugin-package").resolve()


class Publisher(fixture.GitHub):
    def __init__(self, tag, commit, release_id):
        super().__init__(tag, commit, release_id)
        self.details = dict(target_commitish=commit, name=tag, body="Reviewed notes", prerelease=True)
        self.run = dict(id=73, workflow_id=450684647, path=".github/workflows/language.yml",
                        repository={"id": 1492908369}, head_repository={"id": 1492908369},
                        event="push", head_branch="main", head_sha=commit, run_attempt=1,
                        status="completed", conclusion="success")
        self.jobs = [dict(name=name, id=i, run_id=73, run_attempt=1, head_sha=commit,
                          status="completed", conclusion="success")
                     for i, name in enumerate(sorted(draft.JOBS), 1)]
        self.main = commit
        self.sent = []
        self.status = 200
        self.closed = False

    def read(self, path):
        return {"actions/runs/73": self.run,
                "actions/runs/73/jobs?per_page=100": dict(total_count=9, jobs=self.jobs),
                "branches/main": dict(name="main", protected=True, commit={"sha": self.main})}[path]

    def invoke(self, command, limit):
        if command == ["git", "rev-parse", "HEAD"]:
            return self.commit.encode()
        data = super().invoke(command, limit)
        if command[-1] == self.url:
            return fixture.encode(dict(json.loads(data), **self.details))
        return data

    def request(self, method, path, *, body, headers):
        self.sent.append((method, path, json.loads(body)))
        assert self.draft and headers["Authorization"] == "Bearer disposable"
        self.draft = False

    def getresponse(self):
        if self.fail == "no reply":
            raise TimeoutError()
        response = self.invoke(["gh", "api", "--hostname", "github.com", self.url], 2**21)
        if self.fail == "wrong reply":
            response = fixture.encode(dict(json.loads(response), id=1))
        if self.fail == "stable reply":
            response = fixture.encode(dict(json.loads(response), prerelease=False))
        if self.fail == "stable after reply":
            self.details["prerelease"] = False
        if self.fail == "changed after reply":
            self.details["body"] = "new notes"
        return SimpleNamespace(status=self.status, read=lambda n: response[:n])

    def close(self):
        self.closed = True


def prepare(service, values, receipt, packager=PACKAGER):
    with (patch.object(draft.controls, "read", service.read),
          patch.object(draft.transfer, "run", service.invoke)):
        report = draft.prepare(values, receipt, packager)
    assert report["publication_authorized"] is False and not service.sent
    return dict(zip(draft.FIELDS, values, strict=True), review=report["review"])


def exercise(service, values, **override):
    env = dict(GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY=draft.REPO,
               GITHUB_REPOSITORY_ID="1492908369", GITHUB_ACTOR_ID="6157210",
               GITHUB_TRIGGERING_ACTOR="wjhuang88", GITHUB_RUN_ATTEMPT="1",
               GITHUB_REF="refs/heads/main", GITHUB_REF_PROTECTED="true",
               GITHUB_SHA=service.commit, GITHUB_WORKFLOW_SHA=service.commit,
               GITHUB_WORKFLOW_REF=draft.REPO + "/.github/workflows/publish-language.yml@refs/heads/main",
               GH_TOKEN="disposable", REVIEW_INPUTS=json.dumps(values))
    env.update(override)
    code = dedent(WORKFLOW.read_text().split("        run: |\n")[1])
    with (patch.dict(os.environ, env, clear=True), patch.object(sys, "path", sys.path.copy()),
          patch.object(draft.controls, "read", service.read),
          patch.object(draft.transfer, "run", service.invoke),
          patch.object(http.client, "HTTPSConnection", return_value=service) as connection,
          redirect_stdout(io.StringIO())):
        exec(compile(code, str(WORKFLOW), "exec"), {})
        connection.assert_called_once_with("api.github.com", timeout=60)
    assert service.closed and service.sent == [
        ("PATCH", f"/repos/wjhuang88/talos-plugins/releases/{service.release_id}",
         {"draft": False, "prerelease": True, "make_latest": "false"})]


class Publication(unittest.TestCase):
    def setUp(self):
        self.case = fixture.Transfer()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.setup_language("rust")

    def setup_language(self, language):
        if language != "rust":
            self.case.source = self.case.work / language
            self.case.source.mkdir()
            self.case.load(language)
        initial = self.case.service
        self.service = self.case.service = Publisher(initial.tag, initial.commit, initial.release_id)
        self.case.call()
        self.case.call("check-draft")
        self.values = prepare(self.service, self.case.values + ["73"], self.case.out)

    def test_both_languages(self):
        for language in ("rust", "python"):
            if language == "python":
                self.setup_language(language)
            exercise(self.service, self.values)
            self.assertEqual(self.case.call("check-public")["phase"], "public")
            with self.assertRaises(ValueError):
                exercise(self.service, self.values)
            self.assertEqual(len(self.service.sent), 1)

    def test_operator_rechecks_downloads(self):
        (self.case.out / "downloaded/timestamp.json").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            prepare(self.service, self.case.values + ["73"], self.case.out)

    def test_wrong_workflow_or_review(self):
        for key in ("ACTOR_ID", "TRIGGERING_ACTOR", "REPOSITORY_ID", "REPOSITORY", "REF",
                    "REF_PROTECTED", "EVENT_NAME", "RUN_ATTEMPT", "WORKFLOW_REF", "WORKFLOW_SHA", "SHA"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                exercise(self.service, self.values, **{"GITHUB_" + key: "other"})
        for key, value in (("review", "9" * 64), ("inventory", "a" * 64), ("root", "c" * 64),
                           ("snapshot", "0.3.3"), ("language", "python"), ("build", "073"),
                           ("release_id", "854/../other"), ("snapshot", "1.00.0")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                exercise(self.service, dict(self.values, **{key: value}))
        self.assertFalse(self.service.sent)

    def test_changed_build(self):
        for field in ("event", "path", "head_branch", "head_sha", "conclusion", "workflow_id"):
            with (self.subTest(field=field), patch.dict(self.service.run, {field: "different"}),
                  self.assertRaises(ValueError)):
                exercise(self.service, self.values)
        for jobs in (self.service.jobs[:-1], [self.service.jobs[1], *self.service.jobs[1:]],
                     [dict(j, conclusion="skipped") for j in self.service.jobs]):
            with patch.object(self.service, "jobs", jobs), self.assertRaises(ValueError):
                exercise(self.service, self.values)
        self.service.run["run_attempt"] = 2
        for job in self.service.jobs:
            job["run_attempt"] = 2
        with self.assertRaises(ValueError):
            exercise(self.service, self.values)
        self.assertFalse(self.service.sent)

    def test_draft_drift(self):
        for change in (dict(name="changed"), dict(body="changed"), dict(prerelease=False), dict(prerelease=1),
                       dict(target_commitish="main"), dict(immutable=True)):
            with patch.dict(self.service.details, change), self.assertRaises(ValueError):
                exercise(self.service, self.values)
        replaced = self.service.assets()
        replaced[0].update(id=800, url=draft.API + "/assets/800")
        for assets in (replaced, self.service.assets()[:-1]):
            with patch.object(self.service, "assets", return_value=assets), self.assertRaises(ValueError):
                exercise(self.service, self.values)
        self.service.fail = "changed after timestamp"
        with self.assertRaises(ValueError):
            exercise(self.service, self.values)
        self.service.fail = ""
        self.service.main = "b" * 40
        with self.assertRaises(ValueError):
            exercise(self.service, self.values)
        self.assertFalse(self.service.sent)

    def test_uncertain_result_stops(self):
        for status, failure in ((302, ""), (503, ""), (200, "no reply"), (200, "wrong reply"),
                                (200, "mutable"), (200, "changed after reply"),
                                (200, "stable reply"), (200, "stable after reply")):
            service = deepcopy(self.service)
            service.status, service.fail = status, failure
            with self.subTest(status=status, failure=failure), self.assertRaises((ValueError, TimeoutError)):
                exercise(service, self.values)
            self.assertTrue(service.closed)
            self.assertEqual(len(service.sent), 1)

    def test_only_manual_protected_job(self):
        self.assertFalse(Path("docs/releases/publish-language.yml").exists())
        workflow = WORKFLOW.read_text()
        self.assertEqual([line for line in workflow.split("\non:\n", 1)[1].split("permissions:", 1)[0].splitlines()
                          if line.startswith("  ") and not line.startswith("   ")], ["  workflow_dispatch:"])
        for condition in ("github.event_name == 'workflow_dispatch'", "github.triggering_actor == 'wjhuang88'",
                          "github.repository_id == '1492908369'", "github.ref == 'refs/heads/main'",
                          "github.ref_protected", "github.actor_id == '6157210'", "github.run_attempt == '1'"):
            self.assertIn(condition, workflow)
        self.assertIn("permissions: {}", workflow)
        self.assertIn("concurrency:\n  group: language-release\n  cancel-in-progress: false\n", workflow)
        self.assertIn("    permissions:\n      contents: write\n      actions: read\n", workflow)
        self.assertIn("      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 ", workflow)
        self.assertIn("          ref: ${{ github.sha }}\n", workflow)
        self.assertEqual(workflow.count("uses:"), 1)
        self.assertIn("    environment: language-release\n", workflow)
        self.assertIn("          persist-credentials: false\n", workflow)
        self.assertEqual(workflow.count("write"), 1)
        self.assertEqual(workflow.count("        run: |"), 1)


if __name__ == "__main__":
    # Run the temporary direct publisher simulations in the same read-only CI step.
    from test_publish_i004 import DirectPublication

    unittest.main()
