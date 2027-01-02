"""Validate the plugin migration register and its derived board."""
import argparse
import re
import subprocess
from pathlib import Path
import tomllib

from action_pins import check_action_pins


def check_claim(root, register, claim, base):
    name, source, state = (claim[key] for key in ("slice", "source", "state"))
    receiving = claim.get("receiving_issue", "")
    if not re.fullmatch(r"https://github\.com/wjhuang88/talos/issues/[1-9]\d*", source):
        raise ValueError(f"{name}: invalid host issue")
    if not re.fullmatch(r"https://github\.com/wjhuang88/talos-plugins/issues/[1-9]\d*", receiving):
        raise ValueError(f"{name}: invalid receiving issue")
    owner = claim.get("owner", "")
    if not re.fullmatch(r"docs/tasks/[a-z0-9-]+\.md", owner) or not (root / owner).is_file():
        raise ValueError(f"{name}: missing migration owner")
    task = (root / owner).read_text(encoding="utf-8")
    rows = [line for line in register.splitlines()
            if line.startswith("|") and f"({receiving})" in line]
    if len(rows) != 1 or f"({source})" not in rows[0] or f"({owner[5:]})" not in rows[0]:
        raise ValueError(f"{name}: migration row must link both issues and its task")
    if f"({source})" not in task or f"({receiving})" not in task:
        raise ValueError(f"{name}: task must reference both issues")
    if state == "Unclaimed":
        if "actor" in claim or "claim_pr" in claim:
            raise ValueError(f"{name}: unclaimed record still has an assignment")
    elif state in {"Claimed", "Released", "Handoff Pending", "Closed"}:
        if not claim.get("actor", "").strip() or not re.fullmatch(
            r"https://github\.com/wjhuang88/talos-plugins/pull/[1-9]\d*", claim.get("claim_pr", "")
        ):
            raise ValueError(f"{name}: missing actor or invalid receiving claim PR")
    else:
        raise ValueError(f"{name}: unsupported claim state {state}")
    statuses = [line for line in task.splitlines() if line.startswith("Status:")]
    if len(statuses) > 1:
        raise ValueError(f"{name}: multiple current delivery statuses")
    complete = statuses == ["Status: Complete"]
    if complete != (state == "Closed"):
        raise ValueError(f"{name}: delivery and claim disagree")
    if complete:
        commits = [line for line in task.splitlines() if line.startswith("Completion Commit:")]
        if len(commits) != 1 or not re.fullmatch(r"Completion Commit: [0-9a-f]{40}", commits[0]):
            raise ValueError(f"{name}: missing completion commit")
        commit = commits[0].split()[-1]
        kind = subprocess.run(["git", "cat-file", "-t", commit], cwd=root, timeout=10,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if kind.stdout != b"commit\n" or subprocess.run(
            ["git", "merge-base", "--is-ancestor", commit, base],
            cwd=root, stderr=subprocess.DEVNULL, timeout=10
        ).returncode:
            raise ValueError(f"{name}: completion commit must already exist on the base")
    return receiving


def validate(root, render, base="HEAD"):
    check_action_pins(root)
    data = tomllib.loads((root / ".agent-governance/manifest.toml").read_text(encoding="utf-8"))
    config = data["governance"]
    router = (root / config["router"]).read_text(encoding="utf-8")
    index_path = Path(config["documentation"])
    if f"({index_path.as_posix()})" not in router:
        raise ValueError("documentation index missing from task router")
    index = (root / index_path).read_text(encoding="utf-8")
    required = {"requirements", "backlog", "roadmap", "iterations", "decisions",
                "proposals", "tasks", "releases", "lessons"}
    if set(data["indexes"]) != required:
        raise ValueError("incomplete governance index registry")
    for category, filename in data["indexes"].items():
        path = Path(filename)
        entry = (root / path).read_text(encoding="utf-8")
        if f"({path.relative_to(index_path.parent).as_posix()})" not in index:
            raise ValueError(f"{category}: missing documentation index link")
        if f"Owner: {config['owner']}" not in entry.splitlines():
            raise ValueError(f"{category}: missing accountable maintainer")
    register = (root / config["register"]).read_text(encoding="utf-8")
    board = ["# Plugin migration board", "", "| Slice | Host issue | Receiving issue | Claim |", "|---|---|---|---|"]
    seen = set()
    issues = set()
    for claim in data["claims"]:
        name, source, state = (claim[key] for key in ("slice", "source", "state"))
        receiving = check_claim(root, register, claim, base)
        if name in seen or receiving in issues:
            raise ValueError(f"{name}: duplicate slice or receiving issue")
        seen.add(name)
        issues.add(receiving)
        destination = f"[#{receiving.rsplit('/', 1)[1]}]({receiving})"
        board.append(f"| {name} | [#{source.rsplit('/', 1)[1]}]({source}) | {destination} | {state} |")
    rows = "\n".join(line for line in register.splitlines() if line.startswith("|"))
    registered = set(re.findall(r"\((https://github\.com/wjhuang88/talos-plugins/issues/[0-9]+)\)", rows))
    if not issues or registered != issues:
        raise ValueError("migration register and receiving issues differ")
    expected = "\n".join(board) + "\n"
    path = root / config["board"]
    if render:
        path.write_text(expected, encoding="utf-8", newline="\n")
    elif path.read_text(encoding="utf-8") != expected:
        raise ValueError("board differs from manifest; regenerate with --render")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--base", default="HEAD")
    args = parser.parse_args()
    validate(args.root, args.render, args.base)
