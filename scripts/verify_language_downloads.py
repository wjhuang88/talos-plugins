"""Compare an unpacked CI download with the checked files from one build attempt."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

from check_language_set import LANGUAGES, METADATA, archive_name, bundle_version, candidate_versions


def inventory():
    """Expected paths without the per-build SHA-256 prefixes, with byte limits."""
    limits = {}
    for language in LANGUAGES:
        for name in ("manifest.toml", "talos-plugin.toml", "provider.wasm"):
            limits[f"bundles/{language}/{name}"] = (16 if name == "provider.wasm" else 1) * 1024**2
        limits[f"bundles/{archive_name(language)}"] = 128 * 1024**2
        plugin = f"talos-language-{language}"
        for name in METADATA:
            limits[f"signed/{plugin}/metadata/{name}"] = 1024**2
        for release in candidate_versions(bundle_version(language)):
            limits[f"signed/{plugin}/targets/{plugin}-{release}-portable.tbnd"] = 128 * 1024**2
    return limits


def file_size(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"expected a regular file without links at {path}")
    return info.st_size


def read_record(path):
    limits = inventory()
    record_size = file_size(path)
    if not 0 < record_size <= 65536:
        raise ValueError("empty or oversized build record")
    with path.open("rb") as record:
        raw = record.read(record_size + 1)
    if len(raw) != record_size:
        raise ValueError("build record size changed")
    lines = raw.decode("ascii").replace("\r\n", "\n").removesuffix("\n").split("\n")
    if len(lines) != 2 * len(limits):
        raise ValueError("expected the complete checked file list")
    rows = {}
    for checksum, length in zip(lines[::2], lines[1::2]):
        match = re.fullmatch(r"([a-f0-9]{64})  target/([a-z0-9./-]+)", checksum)
        size = re.fullmatch(r"([1-9][0-9]{0,8}) bytes  target/([a-z0-9./-]+)", length)
        if not match or not size or match[2] != size[2]:
            raise ValueError("invalid digest and length pair")
        digest, name = match.groups()
        key = name
        if "/targets/" in name:
            key = name.replace(f"/targets/{digest}.", "/targets/", 1)
            if key == name:
                raise ValueError("missing or incorrect target hash prefix")
        if int(size[1]) > limits.pop(key, 0):
            raise ValueError("unexpected, repeated or oversized file in build record")
        rows[name] = (digest, int(size[1]))
    for language in LANGUAGES:
        archive = archive_name(language)
        original = rows[f"bundles/{archive}"]
        signed = f"signed/talos-language-{language}/targets/{original[0]}.{archive}"
        if rows.get(signed) != original:
            raise ValueError(f"{language} original differs between downloads")
    return rows


def under(rows, prefix):
    return {name[len(prefix):]: value for name, value in rows.items() if name.startswith(prefix)}


def compare(directory, rows):
    if directory.is_symlink() or directory.is_junction() or not directory.is_dir():
        raise ValueError(f"expected a directory at {directory}")
    expected = {name.partition("/")[0] for name in rows}
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name not in expected:
                raise ValueError(f"unexpected entry in {directory}")
            expected.remove(entry.name)
            path = directory / entry.name
            if entry.name not in rows:
                compare(path, under(rows, entry.name + "/"))
                continue
            digest, size = rows[entry.name]
            if file_size(path) != size:
                raise ValueError(f"length mismatch for {path}")
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                    raise ValueError(f"SHA-256 mismatch for {path}")
    if expected:
        raise ValueError(f"missing {sorted(expected)} in {directory}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("record", type=Path, help="all 40 lines from Checked language candidate files")
    parser.add_argument("directory", type=Path, help="parent of bundles/ and signed/ or one signed download")
    parser.add_argument("--language", choices=LANGUAGES, action="append", help="check one signed download")
    args = parser.parse_args()
    if args.language and len(args.language) != 1:
        parser.error("choose one language")
    try:
        rows = read_record(args.record)
        if args.language:
            rows = under(rows, f"signed/talos-language-{args.language[0]}/")
        compare(args.directory, rows)
    except (ValueError, OSError) as error:
        sys.exit(f"download rejected: {error}")
    print(f"{len(rows)} files match the build record. Use Talos to verify signatures.")
