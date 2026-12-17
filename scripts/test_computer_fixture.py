"""Build and check the unsigned Computer fixture on the native CI runner."""
from compression import zstd
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_language_set import REPO, check_tbnd

COMPUTER = REPO / "computer"
NOTICES = REPO / "package/COMPUTER-FIXTURE-NOTICES.txt"
PLUGIN = "talos-computer-fixture"
TARGETS = ("x86_64-unknown-linux-gnu", "aarch64-apple-darwin", "x86_64-pc-windows-msvc")


def build(target):
    host = subprocess.check_output(["rustc", "-vV"], cwd=COMPUTER, text=True)
    if target not in TARGETS or f"host: {target}" not in host.splitlines():
        raise ValueError("expected a supported native runner")
    # Keep the compiler's local Cargo cache and checkout out of the uploaded fixture.
    cargo = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")).absolute()
    # Rust uses the last match. A cache inside the checkout must map to cargo.
    flags = [f"--remap-path-prefix={REPO}=source", f"--remap-path-prefix={cargo}=cargo"]
    env = os.environ | {"CARGO_ENCODED_RUSTFLAGS": "\x1f".join(flags)}
    common = ["--locked", "--no-default-features", "--target", target]
    subprocess.run(["cargo", "build", "--release", "--target-dir", "target", *common],
                   cwd=COMPUTER, env=env, check=True)
    tree = subprocess.check_output(["cargo", "tree", *common, "--prefix", "none",
                                    "--edges", "normal,no-proc-macro"], cwd=COMPUTER, text=True)
    listed = [line.strip() for line in NOTICES.read_text().splitlines() if line.startswith("  ")]
    if sorted(set(tree.splitlines()[1:])) != listed:
        raise ValueError("review the Computer fixture notice inventory")
    suffix = ".exe" if target.endswith("-msvc") else ""
    helper = COMPUTER / "target" / target / "release" / ("talos-computer-helper" + suffix)
    if helper.is_symlink() or not helper.is_file() or not 0 < helper.stat().st_size <= 64 * 1024**2:
        raise ValueError("expected a bounded regular helper")
    data = helper.read_bytes()
    for path in (cargo, REPO):
        if any(name.encode() in data for name in (str(path), path.as_posix())):
            raise ValueError("local build path in Computer fixture")
    # Execute only this runner's local build. Never use a path from an archive.
    result = subprocess.check_output([helper], input=(COMPUTER / "v1/request.json").read_bytes(),
                                     cwd=COMPUTER, timeout=15)
    if result.strip() != (COMPUTER / "v1/success.json").read_bytes().strip():
        raise ValueError("fixture focus check failed")
    return helper, sha256(data).hexdigest()


def check(archive, target, helper):
    entry = f"plugins/{PLUGIN}/helper" + (".exe" if target.endswith("-msvc") else "")
    expected = {entry: helper, "assets/license": REPO / "LICENSE",
                "assets/third-party-notices.txt": NOTICES}

    def record(name):
        data = expected[name].read_bytes()
        return dict(entry=name, size=len(data), digest="sha256:" + sha256(data).hexdigest())

    manifest = dict(schema_version=4,
                    bundle=dict(id=PLUGIN, version="0.1.0", host_protocol_min=1,
                                host_protocol_max=1, target=target),
                    components=[dict(id=PLUGIN, capability="test.computer",
                                     capability_version="1.0.0", abi=1, carrier="helper",
                                     target=target, **record(entry))],
                    assets=[record(name) for name in expected if name.startswith("assets/")])
    return check_tbnd(archive, manifest, expected)


def qualify(target):
    helper, tested = build(target)
    archive = REPO / "target" / f"{PLUGIN}-0.1.0-{target}.tbnd"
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
            print(f"{os.environ['RUNNER_OS'].lower()}_record={row}", file=output)


if __name__ == "__main__":
    qualify(sys.argv[1])
