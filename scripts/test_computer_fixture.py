"""Build and check the unsigned Computer fixture on the native CI runner."""
import argparse
from compression import zstd
from hashlib import file_digest, sha256
import json
import os
import stat
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_computer_notices import (ACTION_FEATURES, TARGETS as FEATURES, VISUAL_FEATURES,
                                    notice_path, runtime_dependencies)
from check_language_set import REPO, check_tbnd

COMPUTER = REPO / "computer"
NOTICES = REPO / "package/COMPUTER-FIXTURE-NOTICES.txt"
PLUGIN = "talos-computer-fixture"
WINDOWS = "x86_64-pc-windows-msvc"
APPLE_SILICON = "aarch64-apple-darwin"
INTEL_MAC = "x86_64-apple-darwin"
# Build records follow the signed fixture order in package/src/archive.rs.
TARGETS = {
    "x86_64-unknown-linux-musl": "linux_musl_record",
    "aarch64-unknown-linux-musl": "linux_arm_musl_record",
    WINDOWS: "windows_record",
    APPLE_SILICON: "macos_arm_record",
    INTEL_MAC: "macos_intel_record",
}


def build(target, *, session=False, target_dir=COMPUTER / "target", actions=False, visual=False):
    host = subprocess.check_output(["rustc", "-vV"], cwd=COMPUTER, text=True)
    # The hosted Linux runners use a GNU compiler and run same-CPU musl builds.
    expected_host = target.removesuffix("-musl") + "-gnu" if target.endswith("-musl") else target
    if target not in TARGETS or f"host: {expected_host}" not in host.splitlines():
        raise ValueError("expected a supported native runner")
    return compile_helper(target, session, target_dir, actions=actions, visual=visual)


def compile_helper(target, session, target_dir, *, actions=False, visual=False):
    if visual and (not actions or target not in VISUAL_FEATURES):
        raise ValueError("expected an isolated visual profile")
    if actions and (not session or target not in ACTION_FEATURES):
        raise ValueError("expected a supported action profile")
    # Keep the compiler's local Cargo cache and checkout out of the uploaded fixture.
    cargo = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")).absolute()
    # Rust uses the last match. A cache inside the checkout must map to cargo.
    flags = [f"--remap-path-prefix={REPO}=source", f"--remap-path-prefix={cargo}=cargo"]
    if session and target == WINDOWS:
        # Derive PE timestamps and the CodeView identifier from the link inputs.
        flags.append("-Clink-arg=/Brepro")
    env = os.environ | {"CARGO_ENCODED_RUSTFLAGS": "\x1f".join(flags)}
    common = ["--locked", "--no-default-features", "--target", target]
    if session:
        profiles = VISUAL_FEATURES if visual else ACTION_FEATURES if actions else FEATURES
        common.extend(["--features", profiles[target]])
    if visual and target.endswith("-apple-darwin"):
        env["MACOSX_DEPLOYMENT_TARGET"] = "15.0"
    subprocess.run(["cargo", "build", "--release", "--target-dir", target_dir, *common],
                   cwd=COMPUTER, env=env, check=True)
    notices = notice_path(target, visual=visual) if session else NOTICES
    header = notices.read_text(encoding="utf-8").split("========================================", 1)[0]
    listed = [line.strip() for line in header.splitlines() if line.startswith("  ")]
    if sorted(runtime_dependencies(*common)) != listed:
        raise ValueError("review the Computer notice inventory")
    suffix = ".exe" if target.endswith("-msvc") else ""
    helper = target_dir / target / "release" / ("talos-computer-helper" + suffix)
    if helper.is_symlink() or not helper.is_file() or not 0 < helper.stat().st_size <= 64 * 1024**2:
        raise ValueError("expected a bounded regular helper")
    data = helper.read_bytes()
    for path in (cargo, REPO, target_dir):
        if any(name.encode() in data for name in (str(path), path.as_posix())):
            raise ValueError("local build path in Computer fixture")
    if visual and target.endswith("-apple-darwin"):
        load = subprocess.check_output(["/usr/bin/xcrun", "vtool", "-show-build", helper], text=True)
        minimum = [line.split() for line in load.splitlines() if line.strip().startswith("minos ")]
        if minimum != [["minos", "15.0"]]:
            raise ValueError("unexpected minimum macOS version")
    return helper, sha256(data).hexdigest()


# SHA-256 of the three exchanges checked with Talos and the Kit in I397.
RECORDINGS = {
    "complete.bin": "b67643ec90a4310a38d13380797bcd19e5bfcdd76ccd07db4fbb3df0873271d5",
    "missing.bin": "ff455e67e594a5c4e34dd1b4147861d184d7443f2402feac36e06db0cf7f5af9",
    "late.bin": "24dae582a47fbe376626ff341b374d7d1f5366ad4ac67c0cfb9cab1fa452bf0c",
}


def recordings(helper, target):
    """Wrap two separate simulator invocations in synthetic ADR-146 frames."""
    first = (COMPUTER / "v1/request.json").read_bytes()
    window = b'"window":"00000000-0000-0000-0000-000000000002"'
    if first.count(window) != 1:
        raise ValueError("unexpected v1 window")
    stale = first.replace(window, window[:-2] + b'3"')

    def reply(request, name):
        expected = (COMPUTER / "v1" / name).read_bytes()
        actual = subprocess.run([helper], input=request, cwd=COMPUTER, timeout=15,
                                capture_output=True, check=True)
        if actual.stderr or actual.stdout != expected:
            raise ValueError(f"unexpected Computer reply for {name}")
        return actual.stdout.decode()

    def frame(kind, **fields):
        body = json.dumps(dict(type=kind, session="123456789abcdef0123456789abcdef0", **fields),
                          separators=(",", ":")).encode()
        return len(body).to_bytes(4, "big") + body

    handshake = dict(major=1, minor=0, capability="test.computer", max_frame=4096)
    start = (frame("hello", **handshake) + frame("ready", **handshake)
             + frame("request", id=1, timeout_ms=6000, payload=first.decode())
             + frame("result", id=1, payload=reply(first, "success.json"))
             + frame("request", id=2, timeout_ms=6000, payload=stale.decode()))
    end = (frame("error", id=2, payload=reply(stale, "error.json"))
           + frame("stop") + frame("stopped"))
    samples = {"complete.bin": start + end, "missing.bin": start,
               "late.bin": start + frame("cancel", id=2, reason="timeout") + end}
    digests = {key: sha256(value).hexdigest() for key, value in samples.items()}
    if digests != RECORDINGS:
        raise ValueError("Computer recordings differ from the reviewed examples")
    for name, fingerprint in digests.items():
        print(f"Checked recording {target} {name} {fingerprint}")
    return samples


def check(archive, target, helper, *, session=False, actions=False, visual=False):
    if actions and (not session or target not in ACTION_FEATURES):
        raise ValueError("expected a supported action profile")
    plugin = "talos-computer" if session else PLUGIN
    capability = "computer" if session else "test.computer"
    notices = notice_path(target, visual=visual) if session else NOTICES
    entry = f"plugins/{plugin}/helper" + (".exe" if target.endswith("-msvc") else "")
    expected = {entry: helper, "assets/license": REPO / "LICENSE",
                "assets/third-party-notices.txt": notices}

    def record(name):
        data = expected[name].read_bytes()
        return dict(entry=name, size=len(data), digest="sha256:" + sha256(data).hexdigest())

    manifest = dict(schema_version=4,
                    bundle=dict(id=plugin, version="0.2.0" if actions else "0.1.0", host_protocol_min=1,
                                host_protocol_max=1, target=target),
                    components=[dict(id=plugin, capability=capability,
                                     capability_version="1.0.0", abi=1, carrier="helper",
                                     target=target, **record(entry))],
                    assets=[record(name) for name in expected if name.startswith("assets/")])
    return check_tbnd(archive, manifest, expected)


def inspect_signed(kit, record, directory):
    """Compare the Kit's static reports with the runner records accepted by the signer."""
    from verify_language_bundles import require_output

    assets = ""
    for entry, source in (("license", REPO / "LICENSE"), ("third-party-notices.txt", NOTICES)):
        data = source.read_bytes()
        assets += f"asset assets/{entry} {len(data)} sha256:{sha256(data).hexdigest()}\n"

    root = directory / "targets"
    if root.is_symlink() or not root.is_dir():
        raise ValueError("missing Computer targets directory")
    remaining = set()
    for path in root.iterdir():
        if len(remaining) >= 2 * len(TARGETS):
            raise ValueError("too many Computer archives")
        remaining.add(path)
    if len(remaining) != 2 * len(TARGETS):
        raise ValueError("unexpected number of Computer archives")
    info = record.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= 2048:
        raise ValueError("invalid Computer build record")
    with record.open("rb") as stream:
        raw = stream.read(2049)
    if len(raw) != info.st_size or not raw.endswith(b"\n"):
        raise ValueError("incomplete Computer build record")
    rows = raw[:-1].decode("ascii").split("\n")
    for target, row in zip(TARGETS, rows, strict=True):
        _, _, _, triple, tested, size, original, count = row.split(" ")
        if triple != target:
            raise ValueError("unexpected Computer build order")
        entry = f"plugins/{PLUGIN}/helper" + (".exe" if target.endswith("-msvc") else "")
        for version in ("0.1.0", "0.1.1"):
            suffix = f".{PLUGIN}-{version}-{target}.tbnd"
            path, = (p for p in remaining if p.name.endswith(suffix))
            remaining.remove(path)
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                    or not 0 < info.st_size <= 128 * 1024**2):
                raise ValueError(f"invalid Computer archive {path}")
            with path.open("rb") as stream:
                digest = file_digest(stream, "sha256").hexdigest()
            if path.name != digest + suffix or (version == "0.1.0"
                    and (digest != original or str(info.st_size) != count)):
                raise ValueError(f"Computer archive differs from its record for {target}")
            expected = (f"static-only publisher=unverified {PLUGIN} {version} {target} sha256:{digest}\n"
                        f"component {PLUGIN} test.computer 1.0.0 ABI 1 {entry} {size} sha256:{tested}\n"
                        f"{assets}")
            require_output([kit, "inspect-native", "--target", target, path], expected,
                           f"Computer Test Kit report mismatch for {path}")
            print(f"Checked native target {path.name}", file=sys.stderr)


def qualify(target):
    helper, tested = build(target)
    # Only run this runner's newly built simulator, never a downloaded helper.
    recordings(helper, target)
    archive = REPO / "target" / f"{PLUGIN}-0.1.0-{target}.tbnd"
    archive.parent.mkdir(exist_ok=True)  # Cargo may use a separate CARGO_TARGET_DIR.
    command = ["cargo", "run", "--locked", "-p", "talos-plugin-package", "--",
               "computer-fixture", target, helper]
    with TemporaryDirectory() as temp:
        copy = Path(temp) / "copy.tbnd"
        for output in (archive, copy):
            subprocess.run([*command, output], cwd=REPO, check=True)
        digest = check(archive, target, helper)
        wire = archive.read_bytes()
        if copy.read_bytes() != wire or sha256(helper.read_bytes()).hexdigest() != tested:
            raise ValueError("archive or tested helper changed")
        changed = Path(temp) / "changed"
        changed.write_bytes(b"x" + helper.read_bytes()[1:])
        other = next(t for t in TARGETS if t != target)
        for data, triple, source in [(wire, other, helper), (wire, target, changed),
                                     (wire + b"x", target, helper), (wire[:-1], target, helper),
                                     (wire[:-1] + bytes([wire[-1] ^ 1]), target, helper)]:
            copy.write_bytes(data)
            try:
                check(copy, triple, source)
            except (ValueError, zstd.ZstdError):
                continue
            raise ValueError("accepted an invalid fixture")
    print(f"Checked fixture {target} {tested} {helper.stat().st_size} bytes")
    print(f"Checked archive {archive.name} {digest} {len(wire)} bytes")
    if "GITHUB_OUTPUT" in os.environ:
        # Send the tested digests independently of the archive download.
        row = " ".join([os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"],
                        os.environ["GITHUB_RUN_ATTEMPT"], target, tested,
                        str(helper.stat().st_size), digest, str(len(wire))])
        print("Fixture record " + row)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            print(f"{TARGETS[target]}={row}", file=output)


def package_session(target, helper, archive, *, actions=False, visual=False):
    command = "computer-visual" if visual else "computer-actions" if actions else "computer"
    subprocess.run(["cargo", "run", "--locked", "-p", "talos-plugin-package", "--",
                    command, target, helper, archive], cwd=REPO, check=True)
    return check(archive, target, helper, session=True, actions=actions, visual=visual)


def check_intel_build(target):
    """Build and inspect Intel bytes on Apple Silicon without running or exporting them."""
    host = subprocess.check_output(["rustc", "-vV"], cwd=COMPUTER, text=True)
    if target != INTEL_MAC or f"host: {APPLE_SILICON}" not in host.splitlines():
        raise ValueError("build-only check requires Apple Silicon targeting Intel Mac")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        helper, checksum = compile_helper(target, True, root / "build")
        digest = package_session(target, helper, root / f"talos-computer-0.1.0-{target}.tbnd")
        print(f"Build only {APPLE_SILICON} -> {target} helper {checksum} archive {digest}")


def check_session(target, output=None, *, actions=False, visual=False):
    if visual and (not actions or target not in VISUAL_FEATURES):
        raise ValueError("unsupported visual target")
    from check_computer_session import handshake, record
    helper, tested = build(target, session=True, actions=actions, visual=visual)
    # The only executable under test is the one built locally in this checkout.
    handshake(helper)
    if actions:
        linux = visual and target.endswith("-linux-musl")
        handshake(helper, actions=True, visual=target == WINDOWS or (visual and not linux))
        if linux:
            for display in ("x11", "wayland"):
                handshake(helper, actions=True, visual=True, display=display)
    with TemporaryDirectory() as temp:
        version = "0.2.0" if actions else "0.1.0"
        archive = Path(temp) / f"talos-computer-{version}-{target}.tbnd"
        digest = package_session(target, helper, archive, actions=actions, visual=visual)
        if (actions or target in (WINDOWS, APPLE_SILICON, INTEL_MAC)) and output is not None:
            # Recompile into an empty directory before emitting a handoff record.
            platform = "Windows" if target == WINDOWS else target
            rebuilt, second = build(target, session=True, target_dir=Path(temp) / "build", actions=actions, visual=visual)
            if second != tested or rebuilt.read_bytes() != helper.read_bytes():
                raise ValueError(f"{platform} helper rebuild differs: {tested} vs {second}")
            copy = Path(temp) / "rebuilt.tbnd"
            if package_session(target, rebuilt, copy, actions=actions, visual=visual) != digest or copy.read_bytes() != archive.read_bytes():
                raise ValueError(f"{platform} session archive rebuild differs")
            print(f"Reproduced {platform} session helper {tested} and archive {digest}")
        if sha256(helper.read_bytes()).hexdigest() != tested:
            raise ValueError("session helper changed")
        print(f"Checked local Computer {target} helper {tested} archive {digest}")
        if output is not None:
            data = record(target, helper, archive, tested, digest, actions=actions, visual=visual)
            encoded = json.dumps(data, indent=2) + "\n"
            output.mkdir(mode=0o700, parents=True)
            with (output / archive.name).open("xb") as bundle:
                bundle.write(archive.read_bytes())
            if sha256((output / archive.name).read_bytes()).hexdigest() != digest:
                raise ValueError("session archive changed on export")
            with (output / f"{target}.json").open("x", encoding="utf-8", newline="\n") as receipt:
                receipt.write(encoded)
            print(encoded)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=TARGETS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--recordings", type=Path, help="save examples to a new private directory")
    mode.add_argument("--session", action="store_true", help="check a local no-device candidate")
    mode.add_argument("--actions", action="store_true", help="check both modes of a native 0.2.0 build")
    mode.add_argument("--visual", action="store_true", help="check the native visual profile without capture")
    mode.add_argument("--build-only", action="store_true", help="cross-build Intel Mac on Apple Silicon")
    parser.add_argument("--output", type=Path, help="new candidate directory for --session or --actions")
    args = parser.parse_args()
    if args.session or args.actions or args.visual:
        check_session(args.target, args.output, actions=args.actions or args.visual, visual=args.visual)
    elif args.output is not None:
        parser.error("--output requires --session, --actions or --visual")
    elif args.build_only:
        check_intel_build(args.target)
    elif args.recordings is None:
        qualify(args.target)
    else:
        simulator, _ = build(args.target)
        examples = recordings(simulator, args.target)
        args.recordings.mkdir(mode=0o700)
        for name, data in examples.items():
            with (args.recordings / name).open("xb") as output:
                output.write(data)
