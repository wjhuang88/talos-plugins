"""Check the local no-device run from the pinned Talos host and its installed Kit."""
import json
import os
from pathlib import Path
import re
import runpy
import struct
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


def windows_inputs(helper):
    """Bind the selected linker and representative import libraries to the run."""
    tools = Path(os.environ["VCToolsInstallDir"])
    version = os.environ["WindowsSDKVersion"].rstrip("\\")
    require(re.fullmatch(r"14\.\d+\.\d+", tools.name)
            and re.fullmatch(r"10\.0\.\d+\.\d+", version), "unexpected Windows tools")
    sdk = Path(os.environ["WindowsSdkDir"]) / "Lib" / version
    linker = tools / "bin/Hostx64/x64/link.exe"
    libs = [tools / "lib/x64", sdk / "um/x64", sdk / "ucrt/x64"]
    require(Path(os.environ["CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_LINKER"]) == linker
            and list(map(Path, os.environ["LIB"].split(";"))) == libs,
            "different Windows link inputs")
    data = helper.read_bytes()
    require(data.startswith(b"MZ") and len(data) >= 64, "expected a Windows executable")
    offset, = struct.unpack_from("<I", data, 60)
    require(64 <= offset <= len(data) - 28 and data[offset:offset + 6] == b"PE\0\0\x64\x86",
            "expected an x64 PE header")
    major, minor = data[offset + 26:offset + 28]
    require(tools.name.startswith(f"{major}.{minor}."), "unexpected PE linker version")
    return dict(msvc=tools.name, sdk=version, linker_sha256=digest(linker),
                msvcrt_sha256=digest(libs[0] / "msvcrt.lib"),
                kernel32_sha256=digest(libs[1] / "kernel32.lib"),
                ucrt_sha256=digest(libs[2] / "ucrt.lib"))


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


def require_idle(home):
    root = home / ".talos/computer"
    require((root / "pending").read_bytes() == b"" and not list(root.glob("run-*")),
            "unexpected journal or live staging directory during package restoration")


def restore(driver, cli, archive, pin, *, windows):
    """Withdraw and restore a private copy without touching the build export."""
    with TemporaryDirectory() as temp:
        cwd = Path(temp).resolve()
        # The Windows driver requires a fresh runner account and uses its real
        # FOLDERID_Profile. Check the same journal, never replace or delete it.
        home = Path.home() if windows else cwd
        if windows:
            require_idle(home)
        local = cwd / archive.name
        args = (cli, home, cwd, local, pin)
        with local.open("xb") as out:
            out.write(archive.read_bytes())
        require(digest(local) == pin, "wrong initial package")
        driver["exercise"](*args, lose_target=False)

        # Select this non-graphical parent, just as the pinned TUI test does.
        # Never confirm a request if the absent package reaches approval.
        local.unlink()
        command = [str(cli), "computer", "session", "--bundle", str(local),
                   "--sha256", pin, "--pid", str(os.getpid())]
        console = driver["Console"](command, home, cwd)
        try:
            console.expect(PACKAGE_ERROR)
            console.finish(False)
        finally:
            console.close()
        require_idle(home)
        print("PASS installed CLI rejected the withdrawn package", flush=True)

        with local.open("xb") as out:
            out.write(archive.read_bytes())
        require(digest(local) == pin, "wrong restored package")
        driver["exercise"](*args, lose_target=False)
        driver["chat"](*args)
        require_idle(home)
        require(digest(local) == digest(archive) == pin, "package changed during restoration")
        print(f"PASS installed CLI and TUI restored package {pin}", flush=True)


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
        receipt["macos_sdk"] = os.environ["COMPUTER_MACOS_SDK"]
    else:
        receipt["windows_inputs"] = windows_inputs(helper)
    driver = runpy.run_path("scripts/accept_computer_host.py")
    restore(driver, cli, archive, build["sha256"], windows=runner["os"] == "Windows")
    receipt["local_file"] = dict(withdrawn="CLI rejected missing package",
                                 restored_sha256=build["sha256"], cli=True, tui=True)
    encoded = json.dumps(receipt, indent=2) + "\n"
    with (root / "installed-host.json").open("x", encoding="utf-8", newline="\n") as out:
        out.write(encoded)
    print(encoded, end="")


if __name__ == "__main__":
    main()
