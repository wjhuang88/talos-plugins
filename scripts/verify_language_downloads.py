"""Check one build attempt's CI downloads or flat GitHub rehearsal assets."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from check_language_set import LANGUAGES, METADATA, archive_name, bundle_version, candidate_versions
from verify_language_bundles import pinned_kit, require_output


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


def release_files(language, chosen, directory):
    _, upgrade = candidate_versions(bundle_version(language))
    if directory.name != f"bundle-talos-language-{language}-v{upgrade}":
        raise ValueError("expected this language's synthetic upgrade tag")
    assets = {Path(name).name: details for name, details in chosen.items()}
    if len(assets) != len(chosen) or len(assets) != 6:
        raise ValueError("ambiguous candidate inventory")
    return assets


def verify_targets(directory, language, chosen, module, kit_args):
    """Match both Kit reports to independent values from the checked build record."""
    plugin = f"talos-language-{language}"
    with pinned_kit(*kit_args) as kit:
        for version in candidate_versions(bundle_version(language)):
            suffix = f".{plugin}-{version}-portable.tbnd"
            name, = (key for key in chosen if key.endswith(suffix))
            path = directory / name
            expected = (f"{plugin} {version} sha256:{chosen[name][0]}\n"
                        f"{plugin} language.{language} ABI 2 sha256:{module}\n")
            require_output([kit, "verify", path.absolute()], expected, f"Test Kit report mismatch for {path}")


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
    parser.add_argument("--github-assets", action="store_true", help="check a flat rehearsal tag directory")
    parser.add_argument("--kit", nargs=3, metavar=("EXECUTABLE", "VERSION", "SHA256"), action="append",
                        help="verify both targets with a separately pinned Test Kit")
    args = parser.parse_args()
    if args.language and len(args.language) != 1:
        parser.error("choose one language")
    if (args.github_assets or args.kit) and not args.language:
        parser.error("--github-assets and --kit require --language")
    if args.kit and len(args.kit) != 1:
        parser.error("choose one Test Kit")
    try:
        rows = read_record(args.record)
        chosen = rows
        if args.language:
            language = args.language[0]
            chosen = under(rows, f"signed/talos-language-{language}/")
            if args.github_assets:
                chosen = release_files(language, chosen, args.directory)
        compare(args.directory, chosen)
        if args.kit:
            verify_targets(args.directory, language, chosen, rows[f"bundles/{language}/provider.wasm"][0],
                           args.kit[0])
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"download rejected: {error}")
    result = " Both Test Kit reports match." if args.kit else ""
    print(f"{len(chosen)} files match the build record.{result} Use Talos to verify signatures.")
