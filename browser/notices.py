"""Reproduce the licenses from this locked, cached build graph."""

import argparse
import json
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NOTICES = ROOT / "THIRD-PARTY-NOTICES.txt"
LICENSES = {
    "MIT OR Apache-2.0": ("LICENSE-MIT",),
    "MIT": ("LICENSE-MIT",),
    "Unlicense OR MIT": ("COPYING", "LICENSE-MIT"),
    "(MIT OR Apache-2.0) AND Unicode-3.0": ("LICENSE-MIT", "LICENSE-UNICODE"),
}


def render():
    metadata = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--locked", "--offline", "--format-version", "1",
         "--filter-platform", "x86_64-unknown-linux-musl"], cwd=ROOT))
    packages = [p for p in metadata["packages"] if p["id"] not in metadata["workspace_members"]]
    locked = tomllib.loads((ROOT / "Cargo.lock").read_text())["package"]
    checksums = {(p["name"], p["version"]): p["checksum"] for p in locked if "source" in p}
    if sorted(checksums) != sorted((p["name"], p["version"]) for p in packages):
        raise SystemExit("Unexpected dependency graph")
    sections = [
        "talos-browser 0.1.0 | Linux x86_64 musl | third-party notices",
        "Includes build dependencies. MIT selected where offered, plus Unicode-3.0\n"
        "for unicode-ident. Chromium and bubblewrap are supplied separately.",
    ]
    texts = {}
    for package in sorted(packages, key=lambda p: (p["name"], p["version"])):
        name, version, license_id = package["name"], package["version"], package["license"]
        if package["source"] != "registry+https://github.com/rust-lang/crates.io-index":
            raise SystemExit("Unexpected source")
        sections.append(f"{name} {version} | {license_id}\n"
                        f"https://crates.io/crates/{name}/{version}\n"
                        f"SHA-256 {checksums[name, version]}")
        for filename in LICENSES[license_id]:
            path = Path(package["manifest_path"]).parent / filename
            body = "\n".join(line.rstrip() for line in path.read_text().strip().splitlines())
            if not body:
                raise SystemExit("Missing license")
            texts.setdefault(body, []).append(f"{name} {version} {filename}")
    for body, consumers in texts.items():
        sections.append("\n".join(consumers) + "\n\n" + body)
    return ("\n\n".join(sections) + "\n").encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    if parser.parse_args().write:
        NOTICES.write_bytes(render())
    elif render() != NOTICES.read_bytes():
        raise SystemExit("Review the license changes and run python3 browser/notices.py --write")
