"""Compare Computer jobs with Talos CLI archives and Test Kit targets. Read YAML as data."""
import argparse
import json
from pathlib import Path
import shlex

import yaml

from check_computer_notices import TARGETS

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"


def targets(job):
    rows = job["strategy"]["matrix"]["include"]
    result = {row["target"] for row in rows}
    if len(rows) != len(result):
        raise ValueError("duplicate native target")
    return result


def cli_archives(jobs):
    result = {}
    for job in jobs.values():
        steps = job.get("steps", [])
        commands = [step["run"] for step in steps if "cargo build" in step.get("run", "")
                    and "talos-cli" in step["run"]]
        if not commands:
            continue
        command, = commands
        args = shlex.split(command)
        flags = [i for i, arg in enumerate(args) if arg == "--target" or arg.startswith("--target=")]
        if flags:
            index, = flags
            if args[index] == "--target" and index + 1 == len(args):
                raise ValueError("missing Talos CLI target")
            target = (args[index + 1] if args[index] == "--target"
                      else args[index].removeprefix("--target="))
        elif job["runs-on"] == "windows-latest":
            # Talos uses the native Windows runner default and records it in the cache key.
            target, = (s["with"]["key"] for s in steps if "key" in s.get("with", {}))
            if target != "x86_64-pc-windows-msvc":
                raise ValueError("unexpected default Windows target")
        else:
            raise ValueError("unidentified Talos CLI target")
        upload, = (s["with"]["path"] for s in steps
                   if s.get("uses", "").startswith("actions/upload-artifact@"))
        if target in result:
            raise ValueError(f"duplicate Talos CLI build for {target}")
        result[target] = Path(upload).name
    return result


def check(release, kit, computer, musl, desktop, pins):
    archives = {target: pin["archive"] for target, pin in pins.items()}
    actual = cli_archives(release)
    if not actual or archives != actual:
        raise ValueError(f"Talos CLI archives {actual} differ from Computer pins {archives}")
    expected = set(actual)
    for name, found in [("Test Kit", targets(kit["build"])),
                        ("helper", targets(computer["helper"])),
                        ("installed CLI", targets(computer["published"])),
                        ("notices", set(TARGETS))]:
        if found != expected:
            raise ValueError(f"{name} target mismatch: {sorted(found ^ expected)}")
    linux = {t for t in expected if "-linux-" in t}
    if targets(musl["qualify"]) != linux:
        raise ValueError("Linux session targets differ from the Linux CLI")
    if targets(desktop["qualify"]) != expected - linux:
        raise ValueError("Windows and macOS session targets differ from the CLI")
    for target, archive in sorted(actual.items()):
        print(f"{archive} -> {target}")


def jobs(path):
    return yaml.safe_load(path.read_bytes())["jobs"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("talos_workflows", type=Path, help="Talos .github/workflows directory")
    host = parser.parse_args().talos_workflows
    check(jobs(host / "release.yml"), jobs(host / "plugin-testkit.yml"),
          jobs(WORKFLOWS / "computer.yml"), jobs(WORKFLOWS / "qualify-computer-musl.yml"),
          jobs(WORKFLOWS / "qualify-computer-desktop.yml"),
          json.loads((ROOT / ".github/computer-hosts.json").read_text())["targets"])
