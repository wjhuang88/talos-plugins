"""Check publication controls against offline GitHub responses without credentials."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import check_release_protection as guard

REPO = "wjhuang88/talos-plugins"
MAIN = "rulesets/29980493"
CREATE = "rulesets/29980488"
RETAIN = "rulesets/29980490"
EFFECTIVE = "rules/branches/main?per_page=100"
ENV = "environments/language-release"
POLICIES = ENV + "/deployment-branch-policies?per_page=100"


def responses():
    def rule(number, target, refs, *rules):
        return {"id": number, "source": REPO, "source_type": "Repository", "target": target,
                "enforcement": "active", "bypass_actors": [], "rules": list(rules),
                "conditions": {"ref_name": {"include": refs.copy(), "exclude": []}}}

    pr = {"required_review_thread_resolution": True, "allowed_merge_methods": ["merge"],
          "require_code_owner_review": False, "require_last_push_approval": False,
          "required_reviewers": [], "required_approving_review_count": 0}
    checks = {"do_not_enforce_on_create": False, "strict_required_status_checks_policy": False,
              "required_status_checks": [{"integration_id": 15368, "context": "Language delivery"}]}
    main = rule(29980493, "branch", ["refs/heads/main"], {"type": "non_fast_forward"},
                {"type": "deletion"}, {"type": "pull_request", "parameters": pr},
                {"type": "required_status_checks", "parameters": checks})
    effective = [dict(deepcopy(entry), ruleset_id=29980493, ruleset_source=REPO,
                      ruleset_source_type="Repository") for entry in main["rules"]]
    refs = ["refs/tags/bundle-talos-language-python-v*", "refs/tags/bundle-talos-language-rust-v*"]
    creation = rule(29980488, "tag", refs, {"type": "creation"})
    creation["bypass_actors"] = [{"actor_type": "User", "actor_id": 6157210, "bypass_mode": "always"}]
    env = {"id": 31395755764, "name": "language-release", "can_admins_bypass": False,
           "deployment_branch_policy": {"protected_branches": False, "custom_branch_policies": True},
           "protection_rules": [{"type": "branch_policy"}, {
               "type": "required_reviewers", "prevent_self_review": False,
               "reviewers": [{"type": "User", "reviewer": {"id": 6157210}}]}]}
    return {
        "": {"id": 1492908369, "owner": {"id": 6157210}, "full_name": REPO,
             "archived": False, "default_branch": "main", "allow_merge_commit": True},
        "branches/main": {"name": "main", "protected": True, "commit": {"sha": "a" * 40}},
        MAIN: main, EFFECTIVE: effective, CREATE: creation,
        RETAIN: rule(29980490, "tag", refs, {"type": "deletion"}, {"type": "update"}),
        ENV: env, POLICIES: {"total_count": 1, "branch_policies": [{"type": "branch", "name": "main"}]},
        "immutable-releases": {"enabled": True},
        "actions/permissions/workflow": {"default_workflow_permissions": "read",
                                         "can_approve_pull_request_reviews": False},
    }


class Protection(unittest.TestCase):
    def test_only_known_gets_and_no_authorization(self):
        records = responses()
        endpoints = {f"repos/{REPO}" + ("/" + path if path else ""): value
                     for path, value in records.items()}
        seen = set()

        def invoke(command, limit):
            self.assertEqual(command[:-1], ["gh", "api", "--hostname", "github.com", "--method", "GET"])
            self.assertEqual(limit, 1024 * 1024)
            seen.add(command[-1])
            return json.dumps(endpoints[command[-1]]).encode()

        with patch.object(guard, "run", invoke):
            result = guard.check()
        self.assertEqual(seen, endpoints.keys())
        self.assertEqual(result["main"], "a" * 40)
        self.assertIs(result["settings_verified"], True)
        self.assertIs(result["publication_authorized"], False)

    def test_incomplete_or_changed_controls(self):
        cases = [
            ("", lambda r: r.update(id=1)),
            ("branches/main", lambda r: r.update(protected=False)),
            (MAIN, lambda r: r.update(enforcement="evaluate")),
            (MAIN, lambda r: r.update(target="tag")),
            (MAIN, lambda r: r.update(id=0)),
            (MAIN, lambda r: r["rules"][2]["parameters"].update(required_approving_review_count=False)),
            (MAIN, lambda r: r["bypass_actors"].append({"actor_type": "RepositoryRole"})),
            (MAIN, lambda r: r["rules"][2]["parameters"].update(required_review_thread_resolution=False)),
            (MAIN, lambda r: r["rules"][3]["parameters"]["required_status_checks"][0].update(integration_id=1)),
            (EFFECTIVE, lambda r: r.pop()),
            (EFFECTIVE, lambda r: r[0].update(ruleset_source="other")),
            (EFFECTIVE, lambda r: r.append(r[1])),
            (CREATE, lambda r: r["bypass_actors"][0].update(actor_id=1)),
            (CREATE, lambda r: r["bypass_actors"][0].update(actor_type="Team")),
            (CREATE, lambda r: r["conditions"]["ref_name"]["include"].pop()),
            (RETAIN, lambda r: r["conditions"]["ref_name"].update(exclude=["refs/tags/*"])),
            (RETAIN, lambda r: r["rules"].pop()),
            (RETAIN, lambda r: r["conditions"]["ref_name"]["include"].remove("refs/tags/bundle-talos-language-python-v*")),
            (RETAIN, lambda r: r.update(bypass_actors=[{"actor_type": "DeployKey"}])),
            (RETAIN, lambda r: r.pop("bypass_actors")),
            (ENV, lambda r: r.pop("can_admins_bypass")),
            (ENV, lambda r: r.update(can_admins_bypass=True)),
            (ENV, lambda r: r.update(can_admins_bypass=0)),
            (ENV, lambda r: r["protection_rules"][1]["reviewers"][0]["reviewer"].update(id=1)),
            (ENV, lambda r: r["protection_rules"][1]["reviewers"].append({"type": "Team"})),
            (ENV, lambda r: r["deployment_branch_policy"].update(custom_branch_policies=False)),
            (POLICIES, lambda r: r["branch_policies"][0].update(type="tag")),
            (POLICIES, lambda r: r["branch_policies"][0].update(name="*")),
            (POLICIES, lambda r: r.update(total_count=2)),
            ("immutable-releases", lambda r: r.update(enabled=False)),
            ("actions/permissions/workflow", lambda r: r.update(can_approve_pull_request_reviews=True)),
            ("actions/permissions/workflow", lambda r: r.update(default_workflow_permissions="write")),
        ]
        for index, (path, change) in enumerate(cases):
            with self.subTest(path=path, case=index):
                data = responses()
                change(data[path])
                with patch.object(guard, "read", data.__getitem__):
                    with self.assertRaises((ValueError, KeyError)):
                        guard.check()

    def test_moving_source(self):
        data = responses()

        def get(path):
            if path == "immutable-releases":
                data["branches/main"]["commit"]["sha"] = "b" * 40
            return data[path]

        with patch.object(guard, "read", get):
            with self.assertRaisesRegex(ValueError, "main changed"):
                guard.check()

    def test_no_report_on_read_error(self):
        for response in [OSError("private text"), b'{"id":1,"id":2}', b"private text"]:
            with patch.object(guard, "run", side_effect=[response]):
                with self.assertRaisesRegex(ValueError, f"^could not read repos/{REPO}$"):
                    guard.check()


if __name__ == "__main__":
    unittest.main()
