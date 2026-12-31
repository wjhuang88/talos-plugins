"""Compare native Computer dependency graphs and crate notice evidence."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT / "computer"
INVENTORY = ROOT / "package/COMPUTER-NATIVE-INVENTORY.tsv"
TARGETS = {
    "x86_64-unknown-linux-musl": "atspi",
    "aarch64-unknown-linux-musl": "atspi",
    "x86_64-pc-windows-msvc": "windows-uia",
    "aarch64-apple-darwin": "macos-ax",
    "x86_64-apple-darwin": "macos-ax",
}
ACTION_FEATURES = {
    "x86_64-unknown-linux-musl": "linux-actions",
    "aarch64-unknown-linux-musl": "linux-actions",
    "x86_64-pc-windows-msvc": "windows-actions",
    "aarch64-apple-darwin": "macos-actions",
    "x86_64-apple-darwin": "macos-actions",
}
VISUAL_FEATURES = {
    "aarch64-apple-darwin": "macos-visual",
    "x86_64-apple-darwin": "macos-visual",
}
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
PLATFORMS = {"windows-uia": "Windows", "macos-ax": "macOS", "atspi": "Linux"}


def notice_path(target):
    return INVENTORY.with_name(f"COMPUTER-{PLATFORMS[TARGETS[target]].upper()}-NOTICES.txt")


def cargo(*args):
    return subprocess.check_output(["cargo", *args], cwd=WORKSPACE, text=True)


def runtime_dependencies(*flags):
    # Forced terminal color decorates Cargo's duplicate marker even in a pipe.
    tree = cargo("tree", "--color", "never", *flags, "--prefix", "none",
                 "--edges", "normal,no-proc-macro")
    return {line.removesuffix(" (*)") for line in tree.splitlines()[1:]}


# Only apply a workspace or embedded notice at the reviewed crate revision.
ACCESSIBILITY_REV = "63a4a9c4ecdc143bed1d65b989aa18bbc5fd8129"
REVIEWED = {
    ("accessibility", "0.2.0"): (ACCESSIBILITY_REV, "accessibility-MIT.txt"),
    ("accessibility-sys", "0.2.0"): (ACCESSIBILITY_REV, "accessibility-MIT.txt"),
    ("uiautomation", "0.25.3"): ("56173c2ef461af24ca94500112f0ad81d182873c",
                                "uiautomation-Apache-2.0.txt"),
    ("macos-accessibility-client", "0.0.2"): ("6f9ccbaf60a4682da92c5b63c76e9ad8017e20c9",
                                             "macos-accessibility-client.txt"),
}


def reviewed_notice(package, directory):
    entry = REVIEWED.get((package["name"], package["version"]))
    if not entry:
        return "UNRESOLVED"
    revision, filename = entry
    vcs = json.loads((directory / ".cargo_vcs_info.json").read_bytes())
    if vcs.get("git", {}).get("sha1") != revision or vcs["git"].get("dirty"):
        raise ValueError(f"unexpected source revision for {filename}")
    content = (ROOT / "package/computer-notices" / filename).read_bytes()
    if not content.strip():
        raise ValueError(f"empty notice: {filename}")
    if package["name"] == "macos-accessibility-client":
        if content not in (directory / "README.md").read_bytes():
            raise ValueError("embedded README notice changed")
    return f"reviewed/{filename}:{hashlib.sha256(content).hexdigest()}"


def evidence(package):
    directory = Path(package["manifest_path"]).parent
    files = sorted(p for p in directory.iterdir()
                   if p.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE"))
                   and p.is_file())
    if not files:
        return reviewed_notice(package, directory)
    records = []
    for path in files:
        content = path.read_bytes()
        if not content.strip():
            raise ValueError(f"empty notice: {path}")
        records.append(f"{path.name}:{hashlib.sha256(content).hexdigest()}")
    return ",".join(records)


def graph(target, feature, checksums):
    flags = ["--locked", "--no-default-features", "--features", feature]
    names = runtime_dependencies(*flags, "--target", target)
    metadata = json.loads(cargo("metadata", *flags, "--format-version", "1",
                                "--filter-platform", target))
    result = {}
    for package in metadata["packages"]:
        key = f"{package['name']} v{package['version']}"
        if key not in names:
            continue
        if key in result or package["source"] != REGISTRY or key not in checksums:
            raise ValueError(f"{target}: unexpected dependency source for {key}")
        result[key] = (checksums[key], package["license"] or "UNDECLARED", evidence(package))
    if not names or names != result.keys():
        raise ValueError(f"{target}: unmatched Cargo dependencies: {names - result.keys()}")
    return result


def inventory():
    lock = tomllib.loads((WORKSPACE / "Cargo.lock").read_text())
    checksums = {f"{p['name']} v{p['version']}": p["checksum"]
                 for p in lock["package"] if p.get("source") == REGISTRY}
    rows = {}
    for target, feature in TARGETS.items():
        entries = graph(target, feature, checksums)
        if target in ACTION_FEATURES and graph(target, ACTION_FEATURES[target], checksums) != entries:
            raise ValueError(f"{target} action dependencies require a separate notice review")
        if target in VISUAL_FEATURES and graph(target, VISUAL_FEATURES[target], checksums) != entries:
            raise ValueError(f"{target} visual dependencies require a separate notice review")
        for key, details in entries.items():
            rows.setdefault((key, *details), []).append(target)
    return rows


def render(rows):
    lines = ["crate\tarchive_sha256\tdeclared_license\tfiles_and_sha256\ttargets"]
    for row, targets in sorted(rows.items()):
        lines.append("\t".join((*row, ",".join(targets))))
    return "\n".join(lines) + "\n"


def notice_text(key, files, directory):
    selected = []
    for item in files.split(","):
        name, digest = item.split(":")
        if name.startswith("reviewed/"):
            path = ROOT / "package/computer-notices" / name.removeprefix("reviewed/")
        elif name.lower() == "license-mit":
            path = directory / name
        else:
            continue
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"notice content changed for {key}")
        selected.append("\n".join(line.rstrip() for line in raw.decode().splitlines()).strip("\n"))
    if len(selected) != 1 or not selected[0]:
        raise ValueError(f"review the license choice for {key}")
    return selected[0]


def desktop_notices(rows, feature):
    targets = [t for t, f in TARGETS.items() if f == feature]
    metadata = json.loads(cargo("metadata", "--locked", "--no-default-features",
                                "--features", feature, "--format-version", "1",
                                "--filter-platform", targets[0]))
    directories = {f"{p['name']} v{p['version']}": Path(p["manifest_path"]).parent
                   for p in metadata["packages"]}
    entries = []
    groups = {}
    for (key, _, license_id, files), platforms in sorted(rows.items()):
        if not set(targets).intersection(platforms):
            continue
        if not set(targets).issubset(platforms):
            raise ValueError(f"notice sets differ across {feature} architectures")
        if "MIT" not in license_id and (key, license_id) != ("uiautomation v0.25.3", "Apache-2.0"):
            raise ValueError(f"unreviewed desktop license for {key}")
        entries.append("  " + key)
        content = notice_text(key, files, directories[key])
        groups.setdefault(content, []).append(key)
    if not entries:
        raise ValueError("missing desktop notice inventory")
    heading = (f"Third-party notices for the Talos Computer {PLATFORMS[feature]} helper\n\n"
               "This inventory covers the normal dependencies excluding procedural macros\n"
               f"of talos-computer-helper built with --no-default-features --features {feature}\n"
               "from computer/Cargo.lock. Use the MIT option where available.\n")
    blocks = [heading + "\n" + "\n".join(entries)]
    blocks.extend("\n".join(names) + "\n\n" + text for text, names in groups.items())
    return "\n\n========================================\n".join(blocks) + "\n"


def check(rows, expected, strict=False):
    actual = render(rows)
    pending = [key for key, _, license_id, files in rows
               if files == "UNRESOLVED" or license_id == "UNDECLARED"]
    if pending:
        print("Unresolved notice sources: " + ", ".join(sorted(pending)), file=sys.stderr)
    if actual != expected:
        diff = difflib.unified_diff(expected.splitlines(), actual.splitlines(),
                                    "reviewed", "current", lineterm="", n=0)
        raise ValueError("Native dependency inventory changed\n" + "\n".join(diff))
    if strict and pending:
        raise ValueError("Notice review is incomplete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--strict", action="store_true", help="fail on unresolved notices")
    mode.add_argument("--print-inventory", action="store_true", help="print candidate TSV for review")
    mode.add_argument("--print-notices", choices=["macos-ax", "windows-uia"])
    args = parser.parse_args()
    rows = inventory()
    if args.print_inventory:
        sys.stdout.write(render(rows))
        return
    check(rows, INVENTORY.read_text(encoding="utf-8"), args.strict)
    if args.print_notices:
        sys.stdout.write(desktop_notices(rows, args.print_notices))
        return
    for feature in ("macos-ax", "windows-uia"):
        path = notice_path(next(target for target, value in TARGETS.items() if value == feature))
        if path.read_bytes() != desktop_notices(rows, feature).encode():
            raise ValueError(f"review the packaged notices in {path.name}")
    print(f"Matched {len(rows)} crate records across {len(TARGETS)} targets")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
