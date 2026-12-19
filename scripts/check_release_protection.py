"""Read the approved GitHub controls for official language publication. Never publish."""
import argparse
import json
import re
import subprocess
import sys

from transfer_language_release import MIB, REPO, decode, run

OWNER = 6157210
MAIN = 29980493
CREATE = 29980488
RETAIN = 29980490
ENVIRONMENT = "environments/language-release"
TAGS = ["refs/tags/bundle-talos-language-rust-v*", "refs/tags/bundle-talos-language-python-v*"]


def read(path):
    url = f"repos/{REPO}" + (f"/{path}" if path else "")
    try:
        return decode(run(["gh", "api", "--hostname", "github.com", "--method", "GET", url], MIB))
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        raise ValueError(f"could not read {url}") from None


def expect(condition, control):
    if not condition:
        raise ValueError(f"check {control}")


def by_type(rules, expected):
    expect(isinstance(rules, list), "rule list")
    index = {rule["type"]: rule for rule in rules}
    expect(len(index) == len(rules) and index.keys() == set(expected), "rule types")
    return index


def ruleset(number, target, refs, bypass):
    rule = read(f"rulesets/{number}")
    expect(rule["id"] == number and rule["source_type"] == "Repository" and rule["source"] == REPO
           and rule["target"] == target and rule["enforcement"] == "active"
           and rule["bypass_actors"] == bypass, f"ruleset {number} and exceptions")
    patterns = rule["conditions"]["ref_name"]
    expect(patterns["exclude"] == [] and isinstance(patterns["include"], list)
           and sorted(patterns["include"]) == sorted(refs)
           and set(rule["conditions"]) == {"ref_name"}, f"refs for ruleset {number}")
    return rule["rules"]


def main_rules(rules):
    index = by_type(rules, {"deletion", "non_fast_forward", "pull_request", "required_status_checks"})
    pr = index["pull_request"]["parameters"]
    expect(pr["required_review_thread_resolution"] is True and pr["allowed_merge_methods"] == ["merge"]
           and pr["require_code_owner_review"] is False and pr["require_last_push_approval"] is False
           and pr["required_reviewers"] == []
           and type(pr["required_approving_review_count"]) is int
           and pr["required_approving_review_count"] == 0, "main PR review")
    checks = index["required_status_checks"]["parameters"]
    expect(checks["required_status_checks"] == [{"context": "Language delivery", "integration_id": 15368}]
           and checks["do_not_enforce_on_create"] is False
           and checks["strict_required_status_checks_policy"] is False, "required GitHub Actions check")


def check_environment():
    env = read(ENVIRONMENT)
    expect(env["name"] == "language-release" and env["id"] == 31395755764
           and env["can_admins_bypass"] is False, "release environment and administrator bypass")
    rules = by_type(env["protection_rules"], {"required_reviewers", "branch_policy"})
    review = rules["required_reviewers"]
    reviewers = review["reviewers"]
    expect(review["prevent_self_review"] is False and len(reviewers) == 1
           and reviewers[0]["type"] == "User" and reviewers[0]["reviewer"]["id"] == OWNER,
           "sole maintainer review")
    policy = env["deployment_branch_policy"]
    expect(policy["protected_branches"] is False and policy["custom_branch_policies"] is True,
           "environment branch restrictions")
    policies = read(f"{ENVIRONMENT}/deployment-branch-policies?per_page=100")
    branches = policies["branch_policies"]
    expect(type(policies["total_count"]) is int and policies["total_count"] == len(branches) == 1
           and branches[0]["type"] == "branch" and branches[0]["name"] == "main",
           "main-only deployment")
    return env["id"]


def protected_head():
    branch = read("branches/main")
    sha = branch["commit"]["sha"]
    expect(branch["name"] == "main" and branch["protected"] is True
           and re.fullmatch("[0-9a-f]{40}", sha), "protected main")
    return sha


def check():
    repo = read("")
    expect(repo["full_name"] == REPO and repo["id"] == 1492908369 and repo["owner"]["id"] == OWNER
           and repo["default_branch"] == "main" and repo["allow_merge_commit"] is True
           and repo["archived"] is False, "plugin repository")
    sha = protected_head()
    main_rules(ruleset(MAIN, "branch", ["refs/heads/main"], []))
    effective = read("rules/branches/main?per_page=100")
    main_rules([r for r in effective if r["ruleset_id"] == MAIN and r["ruleset_source"] == REPO
                and r["ruleset_source_type"] == "Repository"])
    owner = [{"actor_id": OWNER, "actor_type": "User", "bypass_mode": "always"}]
    by_type(ruleset(CREATE, "tag", TAGS, owner), {"creation"})
    by_type(ruleset(RETAIN, "tag", TAGS, []), {"update", "deletion"})
    environment = check_environment()
    expect(read("immutable-releases")["enabled"] is True, "immutable releases")
    defaults = read("actions/permissions/workflow")
    expect(defaults["default_workflow_permissions"] == "read"
           and defaults["can_approve_pull_request_reviews"] is False, "workflow defaults")
    expect(protected_head() == sha, "main changed during inspection")
    return {"repository": REPO, "main": sha, "rulesets": [MAIN, CREATE, RETAIN],
            "environment": environment, "settings_verified": True, "publication_authorized": False}


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        print(json.dumps(check(), sort_keys=True))
    except ValueError as error:
        sys.exit(f"Protection check failed. {error}.")
    except (KeyError, TypeError, IndexError):
        sys.exit("Protection check failed. Missing or invalid GitHub evidence.")
