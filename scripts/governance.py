"""Validate the plugin migration register and its derived board."""
import argparse
from pathlib import Path
import tomllib

def validate(root, render):
    data = tomllib.loads((root / ".agent-governance/manifest.toml").read_text())
    config = data["governance"]
    router = (root / config["router"]).read_text()
    index_path = Path(config["documentation"])
    if f"({index_path})" not in router:
        raise ValueError("documentation index missing from task router")
    index = (root / index_path).read_text()
    required = {"requirements", "backlog", "roadmap", "iterations", "decisions",
                "proposals", "tasks", "releases", "lessons"}
    if set(data["indexes"]) != required:
        raise ValueError("incomplete governance index registry")
    for category, filename in data["indexes"].items():
        path = Path(filename)
        entry = (root / path).read_text()
        if f"({path.relative_to(index_path.parent)})" not in index:
            raise ValueError(f"{category}: missing documentation index link")
        if f"Owner: {config['owner']}" not in entry.splitlines():
            raise ValueError(f"{category}: missing accountable maintainer")
    register = (root / config["register"]).read_text()
    board = ["# Plugin migration board", "", "| Slice | Host issue | Receiving issue | Claim |", "|---|---|---|---|"]
    seen = set()
    for claim in data["claims"]:
        name, source, state = (claim[key] for key in ("slice", "source", "state"))
        if name in seen or source not in register:
            raise ValueError(f"{name}: duplicate slice or missing source in register")
        seen.add(name)
        if state == "Claimed":
            if not claim.get("actor") or not claim.get("claim_pr"):
                raise ValueError(f"{name}: missing actor or claim PR")
        elif state != "Unclaimed":
            raise ValueError(f"{name}: unsupported claim state {state}")
        receiving = claim.get("receiving_issue")
        if receiving and f"({receiving})" not in register:
            raise ValueError(f"{name}: missing receiving issue in register")
        destination = f"[#{receiving.rsplit('/', 1)[1]}]({receiving})" if receiving else "Pending"
        board.append(f"| {name} | [#{source.rsplit('/', 1)[1]}]({source}) | {destination} | {state} |")
    expected = "\n".join(board) + "\n"
    path = root / config["board"]
    if render:
        path.write_text(expected)
    elif path.read_text() != expected:
        raise ValueError("board differs from manifest; regenerate with --render")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    validate(args.root, args.render)
