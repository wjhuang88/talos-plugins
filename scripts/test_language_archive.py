"""Regression checks using the two actual wasm32 build outputs."""
from copy import copy
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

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
    path = temp / "talos-languages-portable.zip"
    rust = root / "rust/provider.wasm"
    python = root / "python/provider.wasm"
    package(rust, rust, path, "duplicate provider bytes")
    package(rust, REPO / "LICENSE", path, "python:")
    if path.exists():
        raise ValueError("rejected package created an output")
    package(rust, python, path)
    original = root / path.name
    if original.read_bytes() != path.read_bytes():
        raise ValueError("archive bytes differ for identical inputs")
    check(root, path)
    swapped = temp / "swapped.zip"
    package(python, rust, swapped)
    result = subprocess.run(
        [sys.executable, REPO / "scripts/check_language_set.py", root, "--archive", swapped],
        text=True, capture_output=True)
    if result.returncode == 0 or "unexpected ZIP manifest" not in result.stderr:
        raise ValueError(f"expected rejection of swapped ZIP providers: {result}")
    path.write_bytes(b"preserve")
    package(rust, python, path, "AlreadyExists")
    if path.read_bytes() != b"preserve":
        raise ValueError("packager overwrote existing archive")
    for language in ("rust", "python"):
        shutil.copytree(root / language, temp / language)
    with ZipFile(original) as bundle:
        for name in [*bundle.namelist(), "omit notices"]:
            with ZipFile(path, "w") as changed:
                for item in bundle.infolist():
                    if name == "omit notices" and item.filename.endswith("notices.txt"):
                        continue
                    data = bundle.read(item)
                    if name == item.filename:
                        data = data[:-1] + bytes([data[-1] ^ 1])
                    changed.writestr(copy(item), data)
            try:
                check(temp)
            except ValueError:
                continue
            raise ValueError(f"producer verification accepted altered archive: {name}")


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        run(Path(sys.argv[1]).resolve(), Path(work))
    print("Archive reproduction, rejection and notice checks passed")
