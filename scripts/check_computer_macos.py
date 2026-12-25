"""Compare both Mac producer exports with independent pins and local inspectors.

This read-only check establishes package identity only. The producer receipts
precede installed-host and device checks. Never execute either helper here.
"""
import argparse
import json
from pathlib import Path
import re

from check_computer_session import candidate_report, decode, require
from qualify_computer_desktop import inspect
from test_computer_fixture import APPLE_SILICON, INTEL_MAC

SUPPORT = {APPLE_SILICON: "primary", INTEL_MAC: "secondary"}


def check_pair(inputs, cli, kit):
    require(inputs.keys() == SUPPORT.keys(), "expected both Mac targets together")
    # Resolve bare filenames against the working directory. Never search PATH.
    cli, kit = Path(cli).absolute(), Path(kit).absolute()
    require(cli != kit, "expected separate CLI and Test Kit paths")
    results = {}
    for target, support in SUPPORT.items():
        directory, source, pin = inputs[target]
        require(re.fullmatch("[0-9a-f]{40}", source) and re.fullmatch("[0-9a-f]{64}", pin),
                "expected a full source revision and a SHA-256 pin per target")
        receipt = directory / f"{target}.json"
        require(not directory.is_symlink() and not receipt.is_symlink() and receipt.is_file()
                and 0 < receipt.stat().st_size <= 4096, "expected a bounded producer receipt")
        data = decode(receipt.read_bytes())
        require(isinstance(data, dict), "invalid producer receipt")
        run, attempt = data.get("run"), data.get("attempt")
        require((run is None and attempt is None) or
                all(isinstance(x, str) and re.fullmatch("[1-9][0-9]*", x) for x in (run, attempt)),
                "incomplete producer run identity")
        archive, build, report = candidate_report(directory, target, source, run, attempt)
        require(build["sha256"] == pin, f"wrong package digest for {target}")
        inspect(cli, kit, target, archive, report)
        results[target] = dict(support=support, source=source, sha256=pin,
                               helper_sha256=build["helper_sha256"], inspection=report.splitlines())
    return dict(static_only=True, packages=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("--apple-silicon", "--intel"):
        parser.add_argument(option, required=True, nargs=3, metavar=("DIRECTORY", "SOURCE", "SHA256"))
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--kit", required=True, type=Path)
    args = parser.parse_args()
    pair = {target: (Path(directory), source, pin) for target, (directory, source, pin) in
            [(APPLE_SILICON, args.apple_silicon), (INTEL_MAC, args.intel)]}
    print(json.dumps(check_pair(pair, args.cli, args.kit), indent=2))
