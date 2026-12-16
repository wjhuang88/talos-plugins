"""Check the published Linux Test Kit pair against the consumer's pins."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


TARGET = "x86_64-unknown-linux-musl"
ASSET = f"talos-plugin-testkit-{TARGET}"
MAX_RECORD_BYTES = 64 * 1024


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate field in Test Kit record")
    return fields


def check(directory, version, digest, commit):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("invalid Test Kit version")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid Test Kit SHA-256")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid Test Kit source commit")
    binary = directory / ASSET
    metadata = directory / f"{ASSET}.json"
    if not all(path.is_file() and not path.is_symlink() for path in (binary, metadata)):
        raise ValueError("expected a Test Kit executable and its JSON record")
    with metadata.open("rb") as stream:
        raw = stream.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("oversized Test Kit record")
    record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(record, dict):
        raise ValueError("expected a Test Kit record object")
    expected = {
        "file": ASSET,
        "target": TARGET,
        "version": version,
        "source_commit": commit,
        "sha256": digest,
        "bytes": binary.stat().st_size,
        "bundle_schemas": {"directory": 1, "tbnd": 1, "manifest": 3},
        "language_abi": [1, 2],
        "commands": ["validate", "test", "verify"],
    }
    if record.keys() != expected.keys():
        raise ValueError("missing or unexpected Test Kit record fields")
    for key, value in expected.items():
        # JSON booleans and floating point values cannot stand in for integers.
        if json.dumps(record.get(key), sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"Test Kit record mismatch for {key}")
    with binary.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("Test Kit executable SHA-256 mismatch")
    return commit, hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("version")
    parser.add_argument("sha256")
    parser.add_argument("commit", help="full commit ID of the reviewed Talos release tag")
    args = parser.parse_args()
    try:
        source, checksum = check(args.directory, args.version, args.sha256, args.commit)
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(f"Test Kit release rejected: {error}")
    print(f"Test Kit record SHA-256 {checksum}, source commit {source}")
