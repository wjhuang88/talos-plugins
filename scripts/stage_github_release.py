"""Prepare one disposable language candidate for an offline GitHub Release rehearsal."""
import argparse
from compression import zstd
import os
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory

from check_language_set import LANGUAGES, bundle_version, candidate_versions, check
from verify_language_downloads import compare, read_record, under


def stage(language, record, source, destination):
    """Copy the two signed targets and four roles into a new tag directory."""
    if language not in LANGUAGES:
        raise ValueError("choose one language")
    plugin = f"talos-language-{language}"
    _, upgrade = candidate_versions(bundle_version(language))
    if destination.name != f"bundle-{plugin}-v{upgrade}":
        raise ValueError("expected this language's synthetic upgrade tag")

    for path in (record, source, destination):
        if any(p.is_symlink() or p.is_junction() for p in (path, *path.parents)):
            raise ValueError("linked staging path")
    bundles = source / "bundles"
    signed = source / "signed"
    parent = destination.parent.resolve(strict=True)
    if (os.path.lexists(destination) or parent.is_relative_to(bundles.resolve())
            or parent.is_relative_to(signed.resolve())):
        raise ValueError("use a new tag directory outside both input trees")

    rows = read_record(record)
    compare(bundles, under(rows, "bundles/"))
    compare(signed, under(rows, "signed/"))
    check(bundles, signed=signed)
    chosen = under(rows, f"signed/{plugin}/")
    assets = {Path(name).name: details for name, details in chosen.items()}
    if len(assets) != len(chosen) or len(assets) != 6:
        raise ValueError("ambiguous candidate inventory")

    with TemporaryDirectory(dir=parent, prefix=".rehearsal-") as temp:
        output = Path(temp) / "assets"
        output.mkdir(mode=0o700)
        for name in chosen:
            shutil.copyfile(signed / plugin / name, output / Path(name).name)
        compare(output, assets)
        if os.path.lexists(destination):
            raise ValueError("destination appeared during staging")
        output.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("language", choices=LANGUAGES)
    parser.add_argument("record", type=Path, help="complete build record from the same attempt")
    parser.add_argument("source", type=Path, help="directory containing bundles/ and signed/")
    parser.add_argument("destination", type=Path, help="new directory named for the test tag")
    args = parser.parse_args()
    try:
        stage(args.language, args.record, args.source, args.destination)
    except (ValueError, KeyError, TypeError, OSError, struct.error, zstd.ZstdError) as error:
        sys.exit(f"staging rejected: {error}")
    print(f"Test only. Staged {args.destination.name} with a synthetic upgrade. Do not publish.")
