"""Check a published or candidate Linux Test Kit file pair against the reviewed pins."""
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


def read_record(metadata):
    if not metadata.is_file() or metadata.is_symlink():
        raise ValueError("expected a regular Test Kit record")
    with metadata.open("rb") as stream:
        raw = stream.read(MAX_RECORD_BYTES + 1)
    if len(raw) > MAX_RECORD_BYTES:
        raise ValueError("oversized Test Kit record")
    record = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    return raw, record


def validate_pins(version, digest):
    if not isinstance(version, str) or not isinstance(digest, str):
        raise ValueError("invalid Test Kit pins")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("invalid Test Kit version")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("invalid Test Kit SHA-256")


def check_record(metadata, version, digest, commit, *, protocol_candidate=False):
    validate_pins(version, digest)
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("invalid Test Kit source commit")
    raw, record = read_record(metadata)
    if not isinstance(record, dict):
        raise ValueError("expected a Test Kit record object")
    size = record.get("bytes")
    if type(size) is not int or size <= 0:
        raise ValueError("invalid Test Kit executable length")
    expected = {
        "file": ASSET,
        "target": TARGET,
        "version": version,
        "source_commit": commit,
        "sha256": digest,
        "bytes": size,
        "bundle_schemas": {"directory": 1, "tbnd": 1, "manifest": 3, "native_manifest": 4},
        "language_abi": [1, 2],
        "commands": ["validate", "test", "verify", "inspect-native"],
    }
    if protocol_candidate:
        expected["commands"].append("check-protocol")
    if record.keys() != expected.keys():
        raise ValueError("missing or unexpected Test Kit record fields")
    for key, value in expected.items():
        # JSON booleans and floating point values cannot stand in for integers.
        if json.dumps(record.get(key), sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"Test Kit record mismatch for {key}")
    return raw, size


def check_binary(binary, size, digest):
    if not binary.is_file() or binary.is_symlink() or binary.stat().st_size != size:
        raise ValueError("missing Test Kit executable or incorrect length")
    with binary.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise ValueError("Test Kit executable SHA-256 mismatch")


def check(directory, version, digest, commit, *, protocol_candidate=False):
    raw, size = check_record(directory / f"{ASSET}.json", version, digest, commit,
                             protocol_candidate=protocol_candidate)
    check_binary(directory / ASSET, size, digest)
    return commit, hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("version")
    parser.add_argument("sha256")
    parser.add_argument("commit", help="full reviewed Talos commit ID")
    parser.add_argument("--protocol-candidate", action="store_true",
                        help="require the five-command candidate record including check-protocol")
    args = parser.parse_args()
    try:
        source, checksum = check(args.directory, args.version, args.sha256, args.commit,
                                 protocol_candidate=args.protocol_candidate)
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(f"Test Kit release rejected: {error}")
    label = "Protocol candidate" if args.protocol_candidate else "Test Kit"
    print(f"{label} record SHA-256 {checksum}, source commit {source}")
