"""Regression checks using the two actual wasm32 build outputs."""
from compression import zstd
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import struct
import tomllib

from check_language_set import LANGUAGES, REPO, archive_name, check


def check_notices():
    output = subprocess.check_output([
        "cargo", "tree", "--locked", "--target", "wasm32-unknown-unknown",
        "-p", "talos-language-rust", "-p", "talos-language-python",
        "--prefix", "none", "--no-dedupe", "-e", "normal,no-proc-macro",
    ], text=True, cwd=REPO)
    required = {line for line in output.splitlines()
                if line and not line.startswith("talos-language-")}
    notices = (REPO / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    listed = {line.strip() for line in notices.split("\nSources\n")[0].splitlines()
              if line.startswith("  ")}
    if required != listed:
        raise ValueError(f"review guest notice changes: {sorted(required ^ listed)}")


def package(language, guest, output, failure=None):
    result = subprocess.run(
        ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--",
         "archive", language, guest, output], cwd=REPO, text=True, capture_output=True)
    if failure is None:
        result.check_returncode()
    elif result.returncode == 0 or failure not in result.stderr:
        raise ValueError(f"expected {failure}, got {result}")


def check_one(root, temp, language, other):
    temp.mkdir()
    path = temp / archive_name(language)
    guest = root / language / "provider.wasm"
    cargo_home = Path(os.environ.get("CARGO_HOME") or Path.home() / ".cargo")
    module = guest.read_bytes()
    for home in {cargo_home.absolute(), cargo_home.resolve()}:
        if os.fsencode(home / "registry" / "src") in module:
            raise ValueError(f"{language}: embedded local Cargo registry path")
    retired = temp / "legacy.zip"
    package(language, guest, retired, ".tbnd")
    if retired.exists():
        raise ValueError("created a retired ZIP output")
    package("unknown", guest, path, "expected rust or python")
    package(language, REPO / "LICENSE", path, f"{language}:")
    if path.exists():
        raise ValueError("rejected package created an output")
    package(language, guest, path)
    original = root / path.name
    if original.read_bytes() != path.read_bytes():
        raise ValueError("archive bytes differ for identical inputs")
    shutil.copytree(root / language, temp / language)
    check(temp, selected=language)
    swapped = temp / "swapped.tbnd"
    package(language, root / other / "provider.wasm", swapped)
    result = subprocess.run(
        [sys.executable, REPO / "scripts/check_language_set.py", temp,
         "--language", language, "--archive", swapped], text=True, capture_output=True)
    if result.returncode == 0 or "unexpected TBND manifest" not in result.stderr:
        raise ValueError(f"expected rejection of swapped TBND provider: {result}")
    path.write_bytes(b"preserve")
    package(language, guest, path, "AlreadyExists")
    if path.read_bytes() != b"preserve":
        raise ValueError("packager overwrote existing archive")

    def reject(label, wire, output=path):
        output.write_bytes(wire)
        try:
            check(temp, output, selected=language)
        except (ValueError, zstd.ZstdError):
            return
        raise ValueError(f"producer verification accepted {label}")

    wire = original.read_bytes()
    _, _, m, p = struct.unpack_from("<4sIII", wire)
    text = wire[16:16 + m]
    frame = wire[16 + m:]
    payload = zstd.decompress(frame)

    def encode(manifest=text, data=frame):
        return struct.pack("<4sIII", b"TBND", 1, len(manifest), len(data)) + manifest + data

    reject("retired extension", wire, retired)
    reject("renamed ZIP", b"PK\x03\x04" + bytes(32))
    reject("naked frame", frame)
    for offset in [0, 4, 8, 12, 16, 16 + m, 16 + m + 4]:
        changed = bytearray(wire)
        changed[offset] ^= 1
        reject(f"changed byte {offset}", changed)
    reject("truncation", wire[:-1])
    reject("oversize", struct.pack("<4sIII", b"TBND", 1, 2**32-1, p) + text + frame)
    # Re-encode the frame header with a valid but excessive window.
    window = frame[:4] + bytes([frame[4] & ~0x20, 105]) + frame[5 if frame[4] & 0x20 else 6:]
    if zstd.decompress(window) != payload:
        raise ValueError("invalid window fixture")
    reject("window above 8 MiB", encode(data=window))
    reject("trailing junk", encode(data=frame + b"x"))
    reject("second frame", encode(data=frame + frame))
    reject("wrong language", encode(manifest=text.replace(f"language.{language}".encode(),
                                                         f"language.{other}".encode())))
    component = text[text.index(b"[[components]]"):text.index(b"[[assets]]")]
    reject("extra provider", encode(manifest=text + component))
    reject("missing notices", encode(manifest=text[:text.rindex(b"[[assets]]")]))
    reject("old schema", encode(manifest=text.replace(b"schema_version = 3", b"schema_version = 2")))
    reject("repeated key", encode(manifest=b"schema_version = 3\n" + text))
    reject("wrong length", encode(data=zstd.compress(payload[:-1])))
    reject("extra byte", encode(data=zstd.compress(payload + b"x")))
    manifest = tomllib.loads(text.decode())
    cursor = 0
    for item in sorted(manifest["components"] + manifest["assets"], key=lambda row: row["entry"]):
        altered = bytearray(payload)
        altered[cursor] ^= 1
        reject(item["entry"], encode(data=zstd.compress(altered)))
        cursor += item["size"]

    build = Path(os.environ.get("CARGO_TARGET_DIR", "target")).resolve() / "wasm32-unknown-unknown/release"
    command = ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--"]
    bad = temp / "rejected"
    path.write_bytes(swapped.read_bytes())
    shutil.copyfile(root / other / "provider.wasm", temp / language / "provider.wasm")
    result = subprocess.run(command + ["sign-candidate", language, temp, build, bad], cwd=REPO, capture_output=True)
    if result.returncode == 0 or bad.exists():
        raise ValueError("signed a relabeled build")
    shutil.copyfile(guest, temp / language / "provider.wasm")
    path.write_bytes(wire)
    signed = temp / "signed"
    signed.mkdir()
    repo = signed / f"talos-language-{language}"
    subprocess.run(command + ["sign-candidate", language, temp, build, repo], cwd=REPO, check=True)
    check(temp, signed=signed, selected=language)
    try:
        check(temp, signed=signed, selected=language, root_sha256="0"*64)
    except ValueError as error:
        if "unexpected root digest" not in str(error):
            raise
    else:
        raise ValueError("accepted a wrong root digest")
    index = repo / "metadata/1.targets.json"
    original_index = index.read_bytes()
    for field, replacement in (("schema_version", 1), ("target", "other"), ("version", "0.1.0"),
                               ("bundle_id", "other"), ("extra", True)):
        metadata = json.loads(original_index)
        targets = metadata["signed"]["targets"]
        targets[sorted(targets)[-1]]["custom"][field] = replacement
        index.write_text(json.dumps(metadata, sort_keys=True, separators=(",", ":")))
        try:
            check(temp, signed=signed, selected=language)
        except ValueError as error:
            if "unexpected signed identity" in str(error):
                continue
            raise
        raise ValueError(f"accepted changed signed target {field}")
    index.write_bytes(original_index)


def run(root, temp):
    check_notices()
    check(root)
    for language, other in (LANGUAGES, LANGUAGES[::-1]):
        check_one(root, temp / language, language, other)
    signed = temp / "signed"
    signed.mkdir()
    for language in LANGUAGES:
        name = f"talos-language-{language}"
        (temp / language / "signed" / name).rename(signed / name)
    check(root, signed=signed)
    rust = signed / "talos-language-rust/metadata"
    python = signed / "talos-language-python/metadata"
    for name in ("1.targets.json", "1.root.json", "timestamp.json"):
        path = rust / name
        original = path.read_bytes()
        if name == "timestamp.json":
            path.unlink()
        else:
            path.write_bytes((python / name).read_bytes())
        try:
            check(root, signed=signed)
        except ValueError:
            pass
        else:
            raise ValueError(f"accepted missing or mixed {name}")
        path.write_bytes(original)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
    print("Archive reproduction, rejection and notice checks passed")
