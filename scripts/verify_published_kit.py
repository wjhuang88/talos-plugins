"""Run the published Linux Test Kit against language candidates or Computer packages."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_testkit_release import (ASSET, MAX_RECORD_BYTES, check_binary, check_record,
                                   read_record, validate_pins)

HOST = "https://github.com/wjhuang88/talos"
PIN = Path(".github/testkit-release.json")


def download(directory, name, version, limit):
    url = f"{HOST}/releases/download/v{version}/{name}"
    subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https", "--retry", "3",
                    "--max-filesize", str(limit), "--output", directory / name, url],
                   check=True, timeout=180)


def verify(pin, manual=None, *, computer=None, sessions=None, local_guests=None, actions=None, visual=None):
    if visual is not None and actions is None:
        raise ValueError("visual checks require --actions")
    if actions is not None and sessions is None:
        raise ValueError("action checks require --sessions")
    if sessions is not None and not computer:
        raise ValueError("session checks require --computer")
    if computer and manual:
        raise ValueError("Computer checks require the pinned Kit")
    if local_guests is not None and (manual or computer):
        raise ValueError("local language checks require the pinned Kit in a separate run")
    if manual is None:
        raw, record = read_record(pin)
        if record is None:
            if computer or local_guests is not None:
                raise ValueError("these checks require a published Kit")
            return "Published Test Kit pending. Only producer checks ran."
        if not isinstance(record, dict):
            raise ValueError("expected the reviewed Test Kit qualification record")
        version, digest = record.get("version"), record.get("sha256")
    else:
        version, digest = manual
    validate_pins(version, digest)

    ref = f"refs/tags/v{version}^{{}}"
    tag = subprocess.check_output(["git", "ls-remote", "--exit-code", "--tags", HOST + ".git", ref],
                                  text=True, timeout=60)
    commit = tag.split("\t", 1)[0]
    if not re.fullmatch("[0-9a-f]{40}", commit) or tag != f"{commit}\t{ref}\n":
        raise ValueError("expected one annotated Talos release tag")

    with TemporaryDirectory() as work:
        directory = Path(work)
        download(directory, ASSET + ".json", version, MAX_RECORD_BYTES)
        metadata, size = check_record(directory / (ASSET + ".json"), version, digest, commit)
        if manual is None and metadata != raw:
            raise ValueError("downloaded Test Kit record differs from the reviewed file")
        download(directory, ASSET, version, size)
        check_binary(directory / ASSET, size, digest)
        if computer:
            from test_computer_fixture import inspect_signed
            from verify_language_bundles import pinned_kit
            with pinned_kit(directory / ASSET, version, digest) as kit:
                inspect_signed(kit, *computer)
                if sessions is not None:
                    from check_computer_session import inspect_candidates
                    inspect_candidates(kit, sessions)
                if actions is not None:
                    from check_computer_session import inspect_actions
                    inspect_actions(kit, actions)
                if visual is not None:
                    from check_computer_session import inspect_visual
                    inspect_visual(kit, visual)
        elif local_guests is not None:
            subprocess.run([sys.executable, "-B", "scripts/test_local_languages.py",
                            directory / ASSET, local_guests], check=True, timeout=1500)
        else:
            subprocess.run(["scripts/verify-language-bundles.sh", directory / ASSET, version, digest,
                            "target/bundles", "target/signed"], check=True, stdout=sys.stderr, timeout=360)
    checksum = hashlib.sha256(metadata).hexdigest()
    mode = "Manual" if manual else "Pinned"
    return (f"{mode} verification with {ASSET} {version} SHA-256 {digest}\n\n"
            f"Test Kit record SHA-256 {checksum}, source commit {commit}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--computer", nargs=2, metavar=("RECORD", "SIGNED"), type=Path)
    mode.add_argument("--manual", nargs=2, metavar=("VERSION", "SHA256"))
    mode.add_argument("--local-guests", type=Path, metavar="NEW_DIRECTORY")
    parser.add_argument("--sessions", type=Path)
    parser.add_argument("--actions", type=Path)
    parser.add_argument("--visual", type=Path)
    args = parser.parse_args()
    try:
        print(verify(PIN, args.manual, computer=args.computer, sessions=args.sessions,
                     local_guests=args.local_guests, actions=args.actions, visual=args.visual))
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        sys.exit(f"Test Kit verification failed: {error}")
