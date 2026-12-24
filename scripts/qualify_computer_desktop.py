"""Check the local no-device run from the pinned Talos host and its installed Kit."""
import json
import os
from pathlib import Path
import subprocess

from check_computer_host import digest
from check_computer_notices import TARGETS
from check_computer_session import candidate_report, require
from check_language_set import REPO
from test_computer_fixture import check

CHECKS = [
    "PASS declined request, capabilities, open, close, stop and confirmed cleanup",
    "PASS target loss and teardown",
    "PASS installed TUI picker, local confirmation and disable",
]


def runner_info(target):
    system, arch = os.environ["RUNNER_OS"], os.environ["RUNNER_ARCH"]
    expected = ("Windows" if target.endswith("-msvc") else "macOS",
                "ARM64" if target.startswith("aarch64-") else "X64")
    require((system, arch) == expected, "host runner differs from the Computer target")
    return dict(os=system, arch=arch, image_version=os.environ.get("ImageVersion"))


def host_checks(log, build, cli_sha):
    expected = [f"Local producer {build['source']} {build['target']} {build['sha256']}",
                f"Installed Talos {cli_sha}", *CHECKS]
    lines = [line for line in log.splitlines()
             if line.startswith(("Local producer ", "Installed Talos ", "PASS "))]
    require(lines == expected, "incomplete or mismatched Talos host checks")
    return lines[2:]


def inspect(cli, kit, target, archive, report):
    for command in ([cli, "bundle"], [kit]):
        result = subprocess.run([*command, "inspect-native", "--target", target, archive],
                                stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=45)
        require(result.stdout == report.encode() and not result.stderr,
                "unexpected installed Computer inspection")


def main():
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and REPO == (Path.cwd() / "target/computer-producer").resolve(),
            "expected a disposable hosted checkout")
    target = os.environ["COMPUTER_TARGET"]
    require(TARGETS.get(target) in ("macos-ax", "windows-uia"), "unexpected desktop target")
    runner = runner_info(target)
    root = REPO / "target"
    archive, build, report = candidate_report(
        root / "computer-session", target, os.environ["GITHUB_SHA"],
        os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
    suffix = ".exe" if target.endswith("-msvc") else ""
    tools = Path.cwd() / "target/installed/bin"
    cli, kit = tools / ("talos" + suffix), tools / ("talos-plugin-testkit" + suffix)
    cli_sha = digest(cli)
    log = Path(os.environ["RUNNER_TEMP"]) / "computer-host.log"
    checks = host_checks(log.read_text(encoding="utf-8"), build, cli_sha)
    helper = REPO / "computer/target" / target / "release" / ("talos-computer-helper" + suffix)
    require(check(archive, target, helper, session=True) == build["sha256"],
            "local executable or archive changed")
    inspect(cli, kit, target, archive, report)

    # Leave the producer's original pre-installation receipt intact.
    receipt = dict(host=os.environ["TALOS_SOURCE"], source=build["source"], target=target,
                   run=build["run"], attempt=build["attempt"], runner=runner,
                   host_profile="debug", helper_profile="release", cli_sha256=cli_sha,
                   kit_sha256=digest(kit), asset=archive.name, sha256=build["sha256"],
                   inspection=report.splitlines(), checks=checks, installed_host=True, device=False)
    encoded = json.dumps(receipt, indent=2) + "\n"
    with (root / "installed-host.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(encoded, end="")


if __name__ == "__main__":
    main()
