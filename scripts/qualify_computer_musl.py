"""Build a musl Computer preview and qualify the exact file on its native CPU."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
from tempfile import TemporaryDirectory

from check_computer_host import digest
from test_computer_fixture import COMPUTER, REPO, TARGETS, build, check


def capture(*args):
    return subprocess.check_output(args, text=True, timeout=180)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check_executable(path, target):
    with path.open("rb") as stream:
        header = stream.read(20)
    machine = {"x86_64": 62, "aarch64": 183}[target.split("-")[0]]
    require(header[:6] == b"\x7fELF\x02\x01" and int.from_bytes(header[18:20], "little") == machine,
            f"wrong CPU for {path.name}")
    info = capture("readelf", "-l", "-d", path)
    require("INTERP" not in info and "NEEDED" not in info, f"dynamic dependency in {path.name}")


def inspect(cli, kit, candidate, target, sha, helper):
    args = ["inspect-native", "--target", target, candidate]
    report = capture(cli, "bundle", *args)
    require(report == capture(kit, *args), "Test Kit and installed CLI disagree")
    expected = (f"static-only publisher=unverified talos-computer 0.1.0 {target} sha256:{sha}\n"
                f"component talos-computer computer 1.0.0 ABI 1 plugins/talos-computer/helper "
                f"{helper.stat().st_size} sha256:{digest(helper)}\n")
    for name, path in [("license", REPO / "LICENSE"),
                       ("third-party-notices.txt", REPO / "package/COMPUTER-LINUX-NOTICES.txt")]:
        expected += f"asset assets/{name} {path.stat().st_size} sha256:{digest(path)}\n"
    require(report == expected, "unexpected native package")
    with TemporaryDirectory() as root:
        installed = Path(root) / candidate.name
        command = [cli, "bundle", *args[:-1], installed]
        shutil.copyfile(candidate, installed)
        require(capture(*command) == report, "fresh copy failed")
        installed.unlink()
        require(subprocess.run(command, timeout=30, capture_output=True).returncode == 1,
                "withdrawn file still available")
        shutil.copyfile(candidate, installed)
        require(capture(*command) == report, "restoration failed")
    return report.splitlines()


GROUPS = (
    "selection, denial, locking, empty, no pixels, accepted Unicode and consumed control",
    "lost acknowledgement, independent readback, blocked restart, reconciliation, no replay",
    "destroyed window and reparented control, no additional dispatch",
    "fresh inventory, new grant, delivered receipt, shutdown and cleanup",
    "Rust embedding in one process and independent GTK readback {sha}",
    "cancellation before approval with no input and confirmed cleanup",
    "local HTTP provider, only Computer exposed, five approvals and one replacement",
)


def verified_groups(log, sha):
    checks = [row for row in log.splitlines() if row.startswith("PASS ")]
    require(checks == ["PASS " + group.format(sha=sha) for group in GROUPS],
            "incomplete session evidence")
    return checks


def qualify(target, tools, output, runtime, image):
    require(platform.system() == "Linux" and target == f"{platform.machine()}-unknown-linux-musl",
            "expected native Linux runner")
    cli, kit = tools / "talos", tools / "talos-plugin-testkit"
    source = capture("git", "rev-parse", "HEAD").strip()
    require(source == os.environ.get("GITHUB_SHA", source) and
            not capture("git", "status", "--porcelain"), "expected a clean checkout")
    for binary in (cli, kit):
        check_executable(binary, target)
    musl = Path(capture("rustc", "--target", target, "--print", "target-libdir").strip())
    require(b"\x001.2.5\x00" in (musl / "self-contained/libc.a").read_bytes(),
            "review bundled musl version and notice")
    helper, tested = build(target, session=True)
    check_executable(helper, target)
    output.mkdir(mode=0o700)
    candidate = output / f"talos-computer-0.1.0-{target}.tbnd"
    subprocess.run(["cargo", "run", "--locked", "-p", "talos-plugin-package", "--",
                    "computer", target, helper, candidate], check=True)
    sha = check(candidate, target, helper, session=True)
    report = inspect(cli, kit, candidate, target, sha, helper)

    subprocess.run(["cargo", "build", "--locked", "--manifest-path", COMPUTER / "Cargo.toml",
                    "--target-dir", COMPUTER / "target", "--target", target, "--no-default-features",
                    "--features", "atspi", "--example", "qualify_session"], check=True)
    embedded = COMPUTER / "target" / target / "debug/examples/qualify_session"
    check_executable(embedded, target)
    container = [runtime, "run", "--rm", "--network", "none", "--read-only", "--cap-drop", "ALL",
                 "--security-opt", "no-new-privileges", "--pids-limit", "256"]
    versions = capture(*container, "--entrypoint", "dpkg-query", image, "-W",
                       "libgtk-4-1", "at-spi2-core", "xvfb")
    log = capture(*container, "--tmpfs", "/tmp:rw,exec,nosuid,nodev,mode=1777",
                  "--tmpfs", "/run:rw,nosuid,nodev,mode=755", "-v", f"{cli}:/talos:ro",
                  "-v", f"{candidate}:/local.tbnd:ro", "-v", f"{embedded}:/embedded:ro",
                  "-e", f"COMPUTER_SHA256={sha}", image)
    print(versions, log, flush=True)
    checks = verified_groups(log, sha)
    require(digest(helper) == tested and digest(candidate) == sha, "candidate changed")
    receipt = dict(source=source, host=os.environ["TALOS_SOURCE"], target=target,
                   run=os.environ.get("GITHUB_RUN_ID"), attempt=os.environ.get("GITHUB_RUN_ATTEMPT"),
                   rust=capture("rustc", "--version").strip(), kernel=platform.release(),
                   image=os.environ.get("BASE"), desktop=versions.splitlines(),
                   cli_sha256=digest(cli), kit_sha256=digest(kit), helper_sha256=tested,
                   lock_sha256=digest(COMPUTER / "Cargo.lock"), asset=candidate.name,
                   bytes=candidate.stat().st_size, sha256=sha, inspection=report, qualification=checks)
    encoded = json.dumps(receipt, indent=2) + "\n"
    (output / f"{target}.json").write_text(encoded)
    print(encoded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=[t for t in TARGETS if t.endswith("-musl")])
    parser.add_argument("tools", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime", choices=["docker", "podman"], default="docker")
    parser.add_argument("--image", default="desktop:local")
    args = parser.parse_args()
    qualify(args.target, args.tools.resolve(), args.output.resolve(), args.runtime, args.image)
