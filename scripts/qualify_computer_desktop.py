"""Check the local no-device run from the pinned Talos host and its installed Kit."""
import json
import os
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory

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
PACKAGE_ERROR = b"expected an absolute local Computer TBND with the matching lowercase SHA-256 and platform"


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


def mac_restore(driver, cli, archive, pin):
    """Exercise the local file path in a single disposable Mac profile."""
    with TemporaryDirectory() as temp:
        home = Path(temp).resolve()
        local = home / archive.name
        args = (cli, home, home, local, pin)
        with local.open("xb") as out:
            out.write(archive.read_bytes())
        require(digest(local) == pin, "wrong initial Mac package")
        driver["exercise"](*args, lose_target=False)

        # Select this non-graphical parent, just as the pinned TUI test does.
        # Never confirm a request if the absent package reaches approval.
        local.unlink()
        command = [str(cli), "computer", "session", "--bundle", str(local),
                   "--sha256", pin, "--pid", str(os.getpid())]
        console = driver["Console"](command, home, home)
        try:
            console.expect(PACKAGE_ERROR)
            console.finish(False)
        finally:
            console.close()
        print("PASS installed CLI rejected the withdrawn Mac package", flush=True)

        with local.open("xb") as out:
            out.write(archive.read_bytes())
        require(digest(local) == pin, "wrong restored Mac package")
        driver["exercise"](*args, lose_target=False)
        driver["chat"](*args)
        root = home / ".talos/computer"
        require((root / "pending").read_bytes() == b"" and not list(root.glob("run-*")),
                "unexpected state after restoring the Mac package")
        require(digest(local) == digest(archive) == pin, "Mac package changed during restoration")
        print(f"PASS installed CLI and TUI restored Mac package {pin}", flush=True)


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
    if runner["os"] == "macOS":
        # Use the same pinned host driver and local build as the first run.
        receipt["macos_sdk"] = os.environ["COMPUTER_MACOS_SDK"]
        driver = runpy.run_path("scripts/accept_computer_host.py")
        mac_restore(driver, cli, archive, build["sha256"])
        receipt["local_file"] = dict(withdrawn="CLI rejected missing package",
                                     restored_sha256=build["sha256"], cli=True, tui=True)
    encoded = json.dumps(receipt, indent=2) + "\n"
    with (root / "installed-host.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(encoded, end="")


if __name__ == "__main__":
    main()
