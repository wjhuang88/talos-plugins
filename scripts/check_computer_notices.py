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
    "x86_64-unknown-linux-gnu": "atspi",
    "x86_64-pc-windows-msvc": "windows-uia",
    "aarch64-apple-darwin": "macos-ax",
    "x86_64-apple-darwin": "macos-ax",
}
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"


def cargo(*args):
    return subprocess.check_output(["cargo", *args], cwd=WORKSPACE, text=True)


def evidence(package):
    directory = Path(package["manifest_path"]).parent
    files = sorted(p for p in directory.iterdir()
                   if p.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE"))
                   and p.is_file())
    if not files:
        return "UNRESOLVED"
    records = []
    for path in files:
        content = path.read_bytes()
        if not content.strip():
            raise ValueError(f"empty notice: {path}")
        records.append(f"{path.name}:{hashlib.sha256(content).hexdigest()}")
    return ",".join(records)


def graph(target, feature, checksums):
    flags = ["--locked", "--no-default-features", "--features", feature]
    tree = cargo("tree", *flags, "--target", target, "--prefix", "none",
                 "--edges", "normal,no-proc-macro")
    names = {line.removesuffix(" (*)") for line in tree.splitlines()[1:]}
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
        for key, details in graph(target, feature, checksums).items():
            rows.setdefault((key, *details), []).append(target)
    return rows


def render(rows):
    lines = ["crate\tarchive_sha256\tdeclared_license\tfiles_and_sha256\ttargets"]
    for row, targets in sorted(rows.items()):
        lines.append("\t".join((*row, ",".join(targets))))
    return "\n".join(lines) + "\n"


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
    args = parser.parse_args()
    rows = inventory()
    if args.print_inventory:
        sys.stdout.write(render(rows))
        return
    check(rows, INVENTORY.read_text(encoding="utf-8"), args.strict)
    print(f"Matched {len(rows)} crate records across {len(TARGETS)} targets")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
