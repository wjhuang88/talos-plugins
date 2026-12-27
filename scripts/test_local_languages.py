"""Build and qualify the explicitly selectable local guests with the reviewed Linux Kit."""
import argparse
from compression import zstd
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib

from check_language_set import LOCAL_GUESTS, REPO, SELECTABLE, archive_name, bundle_version, check
from check_testkit_release import check_binary, check_record, read_record
from verify_language_bundles import KIT_TIMEOUT, pinned_kit, require_output

TARGET = "wasm32-unknown-unknown"
NOTICES = REPO / "package/language-notices"
PIN = REPO / ".github/testkit-release.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_notices():
    lock = tomllib.loads((REPO / "Cargo.lock").read_text(encoding="utf-8"))
    pinned = {(p["name"], p["version"]): p.get("checksum") for p in lock["package"]}
    with (NOTICES / "inventory.tsv").open(encoding="utf-8", newline="") as stream:
        inventory = list(csv.DictReader(stream, delimiter="\t"))
    expected = set(LOCAL_GUESTS) | {"jsdoc", "yaml"}
    if len(inventory) != len(expected) or {row["parser"] for row in inventory} != expected:
        raise ValueError("unexpected parser inventory")
    for row in inventory:
        name = row["parser"]
        crate = "arborium-" + name
        notice = (NOTICES / f"{name}.txt").read_bytes()
        credit, separator, license_text = notice.partition(
            f"Parser license (MIT)\n{row['source']}\n\n".encode())
        if (not re.fullmatch(r"https://github.com/[^/]+/[^/]+/blob/[0-9a-f]{40}/LICENSE(?:\.md)?", row["source"])
                or pinned.get((crate, "2.18.2")) != row["archive_sha256"]
                or f"{crate} v2.18.2\n".encode() not in credit or not separator
                or hashlib.sha256(license_text).hexdigest() != row["parser_license_sha256"]):
            raise ValueError(f"{name}: review parser and license changes")
        if name in ("kotlin", "markdown") and b"github.com/nvim-treesitter/" not in credit:
            raise ValueError(f"{name}: missing query credit")
        if name == "powershell" and b"Copyright (c) Microsoft Corporation." not in credit:
            raise ValueError("powershell: missing scanner credit")

    if (digest(NOTICES / "common.txt") != "5a519f539603c9cd136c603f00d4d02e0cf01b05cca4e1a6aac797d8cd1a658b"
            or digest(NOTICES / "nvim-treesitter.txt") !=
            "9cafe166a2004720a4337e4b9e29ae3ee9638ab257859720c8a652134cf90190"):
        raise ValueError("review common licenses and Apache query attribution")
    common = (NOTICES / "common.txt").read_text(encoding="utf-8").partition("\nSources\n")[0]
    return {line.strip() for line in common.splitlines() if line.startswith("  ")}


def check_tree(language, common):
    # Compute one tree per cdylib. A workspace build would unify every grammar feature.
    output = subprocess.check_output([
        "cargo", "tree", "--locked", "--target", TARGET, "-p", "talos-language-" + language,
        "--color", "never", "--prefix", "none", "--no-dedupe", "-e", "normal,no-proc-macro",
    ], text=True, timeout=180)
    local = {"talos-language-guest", "talos-language-" + language}
    actual = {line for line in output.splitlines() if line.split()[0] not in local}
    names = {language, *LOCAL_GUESTS[language]}
    if ("nvim-treesitter" in names) != (language in ("kotlin", "markdown")):
        raise ValueError(f"{language}: unexpected query license selection")
    expected = common | {f"arborium-{name} v2.18.2" for name in names - {"nvim-treesitter"}}
    if actual != expected:
        raise ValueError(f"{language}: review dependencies {sorted(expected ^ actual)}")


def reject(command, reason):
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=KIT_TIMEOUT)
    if result.returncode != 1 or result.stdout or reason.encode() not in result.stderr:
        raise ValueError(f"expected {reason!r} from {command}: {result.stderr[:512]!r}")


def changed_assets(kit, root, language, work):
    # Read only the verified, bounded archive. Assets precede the plugin in
    # sorted payload order. Check both stale and correctly recomputed digests.
    wire = (root / archive_name(language)).read_bytes()
    end = 16 + struct.unpack_from("<I", wire, 8)[0]
    header = wire[16:end]
    contents = zstd.decompress(wire[end:])
    offset = 0
    changed = work / "changed.tbnd"
    for asset in tomllib.loads(header.decode())["assets"]:
        data = bytearray(contents)
        data[offset] ^= 1
        frame = zstd.compress(data)
        prefix = wire[:12] + struct.pack("<I", len(frame))
        changed.write_bytes(prefix + header + frame)
        reject([kit, "verify", changed], asset["entry"] + ": digest mismatch")
        updated = hashlib.sha256(data[offset:offset + asset["size"]]).hexdigest()
        revised = header.replace(asset["digest"].encode(), ("sha256:" + updated).encode())
        changed.write_bytes(prefix + revised + frame)
        try:
            check(root, selected=language, archive=changed)
        except ValueError as error:
            if "unexpected TBND manifest" not in str(error):
                raise
        else:
            raise ValueError(f"{language}: accepted different {asset['entry']}")
        offset += asset["size"]


def negatives(kit, root, language, other, target):
    with TemporaryDirectory() as temp:
        work = Path(temp)
        directory = work / language
        shutil.copytree(root / language, directory)
        wrong = root / other / "provider.wasm"
        shutil.copyfile(wrong, directory / "provider.wasm")
        reject([kit, "verify", directory], "bundle artifact digest mismatch")

        archive = work / "truncated.tbnd"
        archive.write_bytes((root / archive_name(language)).read_bytes()[:-1])
        reject([kit, "verify", archive], "invalid TBND lengths")
        changed_assets(kit, root, language, work)

        # A structurally valid module can still serve another language. Prove
        # static validation succeeds, then require the real probe to reject it.
        packager = target / "debug/talos-plugin-package"
        mixed = work / "mismatch.tbnd"
        subprocess.run([packager, "archive", language, wrong, mixed],
                       stdout=subprocess.DEVNULL, timeout=60, check=True)
        plugin = f"talos-language-{language}"
        expected = (f"{plugin} {bundle_version(language)} sha256:{digest(mixed)}\n"
                    f"{plugin} language.{language} ABI 2 sha256:{digest(wrong)}\n")
        require_output([kit, "validate", mixed], expected, "incorrect mixed package report")
        reject([kit, "verify", mixed], "probe unavailable: unsupported language or oversized source")

        signed = work / "signed"
        reject([packager, "sign-candidate", language, root, target / TARGET / "release", signed],
               "expected rust or python")
        if signed.exists():
            raise ValueError("a local guest entered the release inventory")


def inspect(kit, root, target):
    common = check_notices()
    fixtures = json.loads((REPO / "scripts/language_fixtures.json").read_text(encoding="utf-8"))
    if fixtures.keys() != LOCAL_GUESTS.keys():
        raise ValueError("unexpected language fixtures")
    guest = tomllib.loads((REPO / "languages/guest/Cargo.toml").read_text(encoding="utf-8"))
    if guest["features"] != {name: [f"arborium/lang-{name}"] for name in SELECTABLE}:
        raise ValueError("expected one grammar feature per language")
    if set(root.iterdir()) != {root / item for name in LOCAL_GUESTS for item in (name, archive_name(name))}:
        raise ValueError("unexpected local package inventory")
    modules = set()
    providers = {}
    for language in LOCAL_GUESTS:
        check_tree(language, common)
        wasm = root / language / "provider.wasm"
        built = target / TARGET / "release" / ("talos_language_" + language.replace("-", "_") + ".wasm")
        reports = check(root, selected=language)
        module = digest(wasm)
        if built.is_symlink() or not built.is_file() or module != digest(built) or module in modules:
            raise ValueError(f"{language}: expected its own exact Cargo output")
        modules.add(module)
        for path, expected in reports.items():
            require_output([kit, "verify", path], expected, f"{path}: unexpected Kit report")
        subprocess.run(["node", "scripts/check_language_wasm.mjs", language, wasm], check=True, timeout=30)
        negatives(kit, root, language, "go" if language != "go" else "javascript", target)
        archive = root / archive_name(language)
        providers[language] = dict(
            id=f"talos-language-{language}", version=bundle_version(language), directory=language,
            capability=f"language.{language}", capability_version="1.0.0", abi=2,
            wasm_sha256=module, wasm_bytes=wasm.stat().st_size, tbnd=archive.name,
            tbnd_sha256=digest(archive), tbnd_bytes=archive.stat().st_size)
        print(f"{module}  {language}/provider.wasm  {wasm.stat().st_size} bytes")
        print(f"{language}: {archive.stat().st_size} TBND bytes, verified both forms and rejection cases")
    return providers


def write_handoff(output, source, providers):
    # The host can check one manifest digest and then every handed-off file.
    handoff = {"source": source, "providers": providers}
    (output / "source.txt").write_bytes((source + "\n").encode())
    (output / "providers.json").write_bytes((json.dumps(handoff, indent=2) + "\n").encode())
    lines = [f"{digest(p)}  {p.relative_to(output)}\n" for p in sorted(output.rglob("*")) if p.is_file()]
    (output / "SHA256SUMS").write_bytes("".join(lines).encode())
    for name in ("providers.json", "SHA256SUMS"):
        print(f"{digest(output / name)}  {name}")


def qualify(executable, output):
    _, record = read_record(PIN)
    if not isinstance(record, dict):
        raise ValueError("local guests require the pinned Kit")
    version, checksum = record["version"], record["sha256"]
    _, size = check_record(PIN, version, checksum, record["source_commit"])
    check_binary(executable, size, checksum)
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if os.getenv("SOURCE", source) != source or subprocess.check_output(["git", "status", "--porcelain"]):
        raise ValueError("expected clean producer checkout at the selected commit")
    target = Path(os.environ.get("CARGO_TARGET_DIR") or "target").absolute()
    if {path.parent.name for path in (REPO / "languages").glob("*/BUNDLE_VERSION")} != set(SELECTABLE):
        raise ValueError("unexpected selectable packages")
    output.mkdir(mode=0o700, parents=True)
    print(f"Source {source}, pinned Kit {version} {checksum}", flush=True)
    for language in LOCAL_GUESTS:
        test = (["talos-language-guest", "--features", "swift", "--lib"] if language == "swift"
                else ["talos-language-" + language])
        subprocess.run(["cargo", "test", "--locked", "-p", *test],
                       stdout=sys.stderr, check=True, timeout=600)
        subprocess.run(["scripts/build-language-guests.sh", output, "--language", language],
                       stdout=sys.stderr, check=True, timeout=600)
    with pinned_kit(executable, version, checksum) as kit:
        providers = inspect(kit, output, target)
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], check=True)
    write_handoff(output, source, providers)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path, help="new producer directory outside release inputs")
    args = parser.parse_args()
    if Path.cwd() != REPO:
        parser.error("run from the producer repository root")
    qualify(args.kit.absolute(), args.output.absolute())
