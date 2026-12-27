"""Verify producer inputs and compare each pinned Test Kit report with the checked bytes."""
from compression import zstd
from contextlib import contextmanager
import hashlib
from pathlib import Path
import re
import selectors
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from check_language_set import SELECTABLE, REPO, check

KIT_TIMEOUT = 30


def require_output(command, expected, mismatch):
    # A Kit can stall before EOF or after closing stdout. Share one deadline.
    expected = expected.encode("utf-8")
    with selectors.DefaultSelector() as ready, subprocess.Popen(
            command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, bufsize=0) as child:
        try:
            deadline = time.monotonic() + KIT_TIMEOUT
            ready.register(child.stdout, selectors.EVENT_READ)
            offset = 0
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not ready.select(remaining):
                    raise subprocess.TimeoutExpired(command, KIT_TIMEOUT)
                # Read at most one byte beyond the expected report to detect trailing output.
                chunk = child.stdout.read(len(expected) - offset + 1)
                if not chunk:
                    break
                if not expected.startswith(chunk, offset):
                    raise ValueError(mismatch)
                offset += len(chunk)
            status = child.wait(timeout=max(0, deadline - time.monotonic()))
            if status:
                raise subprocess.CalledProcessError(status, command)
            if offset != len(expected):
                raise ValueError(mismatch)
        except subprocess.TimeoutExpired as error:
            raise ValueError(f"Test Kit timed out after {KIT_TIMEOUT}s for {command[-1]}") from error
        finally:
            if child.poll() is None:
                child.kill()


def verify(kit, path, expected):
    require_output([kit, "verify", path], expected, f"Test Kit report mismatch for {path}")
    print(expected, end="")


@contextmanager
def pinned_kit(executable, version, sha256):
    """Run only a private copy matching the operator's digest and version."""
    if not re.fullmatch("[0-9a-f]{64}", sha256):
        raise ValueError("invalid Test Kit SHA-256")

    with TemporaryDirectory() as work:
        kit = Path(work) / "kit"
        shutil.copyfile(executable, kit)
        with kit.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != sha256:
                raise ValueError("Test Kit SHA-256 mismatch")
        kit.chmod(0o700)
        require_output([kit, "--version"], f"talos-plugin-testkit {version}\n", "Test Kit version mismatch")
        yield kit


def main(executable, version, sha256, bundles, signed, language):
    if language and language not in SELECTABLE:
        raise ValueError("invalid language")
    with pinned_kit(executable, version, sha256) as kit:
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
