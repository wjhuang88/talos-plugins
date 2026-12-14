"""Verify producer inputs and compare each pinned Test Kit report with the checked bytes."""
from compression import zstd
import hashlib
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_language_set import LANGUAGES, REPO, check


def verify(kit, path, expected):
    if subprocess.check_output([kit, "verify", path]) != expected.encode("ascii"):
        raise ValueError(f"Test Kit report mismatch for {path}")
    print(expected, end="")


def main(executable, version, sha256, bundles, signed, language):
    if language and language not in LANGUAGES:
        raise ValueError("invalid language")
    if not re.fullmatch("[0-9a-f]{64}", sha256):
        raise ValueError("invalid Test Kit SHA-256")

    with TemporaryDirectory() as work:
        kit = Path(work) / "kit"
        shutil.copyfile(executable, kit)
        with kit.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != sha256:
                raise ValueError("Test Kit SHA-256 mismatch")
        kit.chmod(0o700)
        if subprocess.check_output([kit, "--version"]) != f"talos-plugin-testkit {version}\n".encode():
            raise ValueError("Test Kit version mismatch")

        reports = check(Path(bundles), signed=Path(signed) if signed else None,
                        selected=language or None)
        example = REPO / "examples/plain-text"
        digest = hashlib.sha256((example / "provider.wat").read_bytes()).hexdigest()
        verify(kit, example, f"example-plain-text 0.1.0 sha256:{digest}\n")
        for path, expected in reports.items():
            verify(kit, path, expected)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except (ValueError, KeyError, TypeError, OSError, struct.error, zstd.ZstdError,
            subprocess.CalledProcessError) as error:
        sys.exit(f"language verification failed: {error}")
