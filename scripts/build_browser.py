"""Build local Browser candidates twice. Optionally use pinned inspectors or a disposable Chromium."""

import argparse
from compression import zstd
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_language_set import REPO, check_tbnd

BROWSER = REPO / "browser"
TARGET = "x86_64-unknown-linux-musl"
OTHER = "aarch64-unknown-linux-musl"
PLUGIN = "talos-browser"
VERSION = "0.1.0"
ARCHIVE = f"{PLUGIN}-{VERSION}-{TARGET}.tbnd"
ENTRY = f"plugins/{PLUGIN}/helper"
ASSETS = {"assets/license": REPO / "LICENSE",
          "assets/third-party-notices.txt": BROWSER / "THIRD-PARTY-NOTICES.txt"}
CARGO = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")).absolute()
VARIANTS = ("replace", "origin", "lost")
LABEL = b"talos-browser/qualification/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def clean_revision():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()

    require(not git("status", "--porcelain", "--untracked-files=all"), "use a clean checkout")
    return git("rev-parse", "HEAD")


def compile_helper(target_dir, variant):
    flags = [f"--remap-path-prefix={REPO}=source", f"--remap-path-prefix={CARGO}=cargo"]
    command = ["cargo", "build", "--offline", "--locked", "--release", "--no-default-features",
               "--target", TARGET, "--target-dir", target_dir, "--bin", PLUGIN]
    if variant:
        command += ["--features", "qualification-" + variant]
    subprocess.run(command, cwd=BROWSER, check=True,
                   env=os.environ | {"CARGO_ENCODED_RUSTFLAGS": "\x1f".join(flags)})
    helper = target_dir / TARGET / "release" / PLUGIN
    require(not helper.is_symlink() and helper.is_file()
            and 0 < helper.stat().st_size <= 64 * 1024**2, "invalid helper")
    data = helper.read_bytes()
    for path in [REPO, CARGO, target_dir]:
        require(os.fsencode(path) not in data, "local build path in Browser helper")
    require((LABEL in data) == bool(variant), "unexpected qualification marker")
    if variant:
        require(LABEL + variant.encode() in data, "wrong qualification build")
    return helper


def check(archive, helper):
    expected = {ENTRY: helper, **ASSETS}

    def details(entry):
        path = expected[entry]
        return dict(entry=entry, size=path.stat().st_size, digest="sha256:" + digest(path))

    manifest = dict(schema_version=4,
                    bundle=dict(id=PLUGIN, version=VERSION, host_protocol_min=1, host_protocol_max=1,
                                target=TARGET),
                    components=[dict(id=PLUGIN, capability="browser", capability_version="2.0.0",
                                     abi=1, carrier="helper", target=TARGET, **details(ENTRY))],
                    assets=[details(name) for name in ASSETS])
    return check_tbnd(archive, manifest, expected)


def inspectors(directory):
    hosts = json.loads((REPO / ".github/computer-hosts.json").read_text())
    kit = json.loads((REPO / ".github/testkit-release.json").read_text())
    cli = hosts["targets"][TARGET]
    require(kit["target"] == TARGET and kit["bundle_schemas"]["native_manifest"] == 4
            and hosts["source_commit"] == kit["source_commit"] and hosts["version"] == kit["version"],
            "review the pinned native inspectors")
    for path, info, args in [(directory / cli["binary"], cli, ["bundle"]),
                             (directory / kit["file"], kit, [])]:
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == info["bytes"]
                and digest(path) == info["sha256"], "inspector pin mismatch")
        print(f"Inspector {path.name} {kit['version']} {info['sha256']}")
        yield [path, *args, "inspect-native", "--target"]


def report(archive, helper):
    text = (f"static-only publisher=unverified {PLUGIN} {VERSION} {TARGET} sha256:{digest(archive)}\n"
            f"component {PLUGIN} browser 2.0.0 ABI 1 {ENTRY} {helper.stat().st_size} "
            f"sha256:{digest(helper)}\n")
    for entry, path in ASSETS.items():
        text += f"asset {entry} {path.stat().st_size} sha256:{digest(path)}\n"
    return text.encode()


def inspect(commands, archive, helper, scratch):
    """Keep the original manifest and a valid compressed frame for mutated payloads."""
    wire = archive.read_bytes()
    m = struct.unpack_from("<I", wire, 8)[0]
    prefix = wire[:16 + m]
    plain = zstd.decompress(wire[len(prefix):])
    home = scratch / "profile"
    home.mkdir()

    def run(path, target, success):
        for cmd in commands:
            result = subprocess.run([*cmd, target, path], timeout=30, capture_output=True,
                                    env=dict(HOME=str(home), TMPDIR=str(home)), cwd=home)
            if success:
                require(result.returncode == 0 and result.stdout == report(path, helper)
                        and not result.stderr, "unexpected native inspection")
            else:
                require(result.returncode > 0 and not result.stdout, "inspector accepted invalid input")

    run(archive, TARGET, True)
    run(archive, OTHER, False)
    copy = scratch / "control.tbnd"
    for offset in [None, 0, ASSETS["assets/license"].stat().st_size, len(plain) - 1]:
        changed = bytearray(plain)
        if offset is not None:
            changed[offset] ^= 1
        compressed = zstd.compress(bytes(changed))
        copy.write_bytes(prefix[:12] + struct.pack("<I", len(compressed)) + prefix[16:] + compressed)
        if offset is None:
            check(copy, helper)
            run(copy, TARGET, True)
        else:
            try:
                check(copy, helper)
            except ValueError:
                pass
            else:
                raise ValueError("accepted modified Browser payload")
            run(copy, TARGET, False)
    for wire_change in [wire + b"x", wire[:-1]]:
        copy.write_bytes(wire_change)
        run(copy, TARGET, False)
    if commands:
        print("PASS both inspectors, original and recompressed, six refusals per inspector")


def produce(scratch, packager, revision, version, variant, commands, binary):
    results = []
    for attempt in ("first", "repeat"):
        root = scratch / attempt
        root.mkdir()
        helper = compile_helper(root / "build", variant)
        archive = root / ARCHIVE
        flag = "browser-qualification" if variant else "browser"
        subprocess.run([packager, flag, TARGET, helper, archive], check=True, cwd=root)
        checksum = check(archive, helper)
        results.append((helper, archive))
    helper, archive = results[0]
    require(all(a.read_bytes() == b.read_bytes() for a, b in zip(*results)),
            "rebuild mismatch")
    for flag, target in [("browser" if variant else "browser-qualification", TARGET),
                         ("browser-qualification" if variant else "browser", OTHER)]:
        invalid = scratch / "invalid.tbnd"
        result = subprocess.run([packager, flag, target, helper, invalid], capture_output=True)
        require(result.returncode == 1 and not invalid.exists() and not result.stdout,
                "packager accepted incorrect target or qualification type")
    inspect(commands, archive, helper, scratch)
    test = [sys.executable, "-B", BROWSER / "qualification/session.py", helper]
    subprocess.run(test, check=True)
    if binary:
        extra = ["--variant", variant] if variant else []
        subprocess.run([*test, "--chromium", binary, *extra], check=True)
        if not variant:
            subprocess.run([sys.executable, "-B", BROWSER / "qualification/lifecycle.py",
                            helper, "--chromium", binary], check=True)
    require(digest(archive) == check(archive, helper) == checksum, "changed build input")
    record = dict(source_commit=revision, rustc=version, target=TARGET, id=PLUGIN, version=VERSION,
                  file=ARCHIVE, sha256=checksum, bytes=archive.stat().st_size,
                  helper_sha256=digest(helper), helper_bytes=helper.stat().st_size,
                  lock_sha256=digest(BROWSER / "Cargo.lock"), assets={k: digest(p) for k, p in ASSETS.items()},
                  qualification_only=bool(variant), variant=variant, installed_host=False)
    print(f"PASS {variant or 'normal'} {checksum} helper {digest(helper)}")
    return archive, record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new output directory")
    parser.add_argument("--inspect", type=Path, help="directory of pinned CLI and Test Kit")
    parser.add_argument("--chromium", type=Path, help="explicit system ELF for gated live tests")
    parser.add_argument("--with-qualification", action="store_true",
                        help="also build separate, labelled fault packages")
    args = parser.parse_args()
    require(not args.output.exists() and not args.output.is_symlink(), "use a new output path")
    revision = clean_revision()
    compiler = subprocess.check_output(["rustc", "-vV"], cwd=BROWSER, text=True).splitlines()
    require("host: x86_64-unknown-linux-gnu" in compiler and "release: 1.99.0" in compiler,
            "use the reviewed Linux compiler")
    subprocess.run([sys.executable, "-B", BROWSER / "notices.py"], cwd=REPO, check=True)
    commands = list(inspectors(args.inspect.absolute())) if args.inspect else []
    with TemporaryDirectory() as tmp:
        root = Path(tmp).absolute()
        subprocess.run(["cargo", "build", "--locked", "--offline", "-p", "talos-plugin-package",
                        "--target-dir", root / "package"], cwd=REPO, check=True)
        packager = root / "package/debug/talos-plugin-package"
        deliveries = {}
        for variant in [None, *(VARIANTS if args.with_qualification else ())]:
            scratch = root / (variant or "normal")
            scratch.mkdir()
            deliveries[variant] = produce(scratch, packager, revision, compiler[0], variant,
                                          commands, args.chromium)
        for key in ["sha256", "helper_sha256"]:
            require(len({r[key] for _, r in deliveries.values()}) == len(deliveries),
                    "indistinguishable qualification build")
        require(clean_revision() == revision, "source changed during build")
        args.output.mkdir(mode=0o700, parents=True)
        for variant, (archive, record) in deliveries.items():
            destination = args.output
            if variant:
                destination = destination / "qualification" / variant
                destination.mkdir(mode=0o700, parents=True)
            with (destination / ARCHIVE).open("xb") as out:
                out.write(archive.read_bytes())
            with (destination / f"{TARGET}.json").open("x", encoding="utf-8") as out:
                print(json.dumps(record, indent=2, sort_keys=True), file=out)
            require(digest(destination / ARCHIVE) == record["sha256"], "output mismatch")


if __name__ == "__main__":
    main()
