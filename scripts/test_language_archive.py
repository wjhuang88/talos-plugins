"""Regression checks using the two actual wasm32 build outputs."""
from compression import zstd
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import struct
import tomllib

from check_language_set import REPO, check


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


def package(first, second, output, failure=None):
    result = subprocess.run(
        ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--",
         "archive", first, second, output], cwd=REPO, text=True, capture_output=True)
    if failure is None:
        result.check_returncode()
    elif result.returncode == 0 or failure not in result.stderr:
        raise ValueError(f"expected {failure}, got {result}")


def run(root, temp):
    check_notices()
    check(root)
    path = temp / "talos-languages-portable.tbnd"
    rust = root / "rust/provider.wasm"
    python = root / "python/provider.wasm"
    retired = temp / "legacy.zip"
    package(rust, python, retired, ".tbnd")
    if retired.exists():
        raise ValueError("created a retired ZIP output")
    package(rust, rust, path, "duplicate provider bytes")
    package(rust, REPO / "LICENSE", path, "python:")
    if path.exists():
        raise ValueError("rejected package created an output")
    package(rust, python, path)
    original = root / path.name
    if original.read_bytes() != path.read_bytes():
        raise ValueError("archive bytes differ for identical inputs")
    check(root, path)
    swapped = temp / "swapped.tbnd"
    package(python, rust, swapped)
    result = subprocess.run(
        [sys.executable, REPO / "scripts/check_language_set.py", root, "--archive", swapped],
        text=True, capture_output=True)
    if result.returncode == 0 or "unexpected TBND manifest" not in result.stderr:
        raise ValueError(f"expected rejection of swapped TBND providers: {result}")
    path.write_bytes(b"preserve")
    package(rust, python, path, "AlreadyExists")
    if path.read_bytes() != b"preserve":
        raise ValueError("packager overwrote existing archive")
    for language in ("rust", "python"):
        shutil.copytree(root / language, temp / language)
    def reject(label, wire, output=path):
        output.write_bytes(wire)
        try:
            check(temp, output)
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

    signed = temp / "signed"
    subprocess.run(["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package",
                    "--", "sign-candidate", root, signed], cwd=REPO, check=True)
    check(root, signed=signed)
    index = signed / "metadata/1.targets.json"
    original_index = index.read_bytes()
    for field, replacement in (("schema_version", 1), ("target", "other"), ("version", "0.1.0"),
                               ("bundle_id", "other"), ("extra", True)):
        metadata = json.loads(original_index)
        targets = metadata["signed"]["targets"]
        targets[sorted(targets)[-1]]["custom"][field] = replacement
        index.write_text(json.dumps(metadata, sort_keys=True, separators=(",", ":")))
        try:
            check(root, signed=signed)
        except ValueError as error:
            if "unexpected signed identity" in str(error):
                continue
            raise
        raise ValueError(f"accepted changed signed target {field}")


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
    print("Archive reproduction, rejection and notice checks passed")
