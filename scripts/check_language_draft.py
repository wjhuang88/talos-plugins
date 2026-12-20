"""Bind a verified language draft to its source, CI, release text and asset IDs."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from types import SimpleNamespace

import check_release_protection as controls
import transfer_language_release as transfer
from transfer_language_release import API, REPO, decode, require

JOBS = {
    "scope", "governance / governance", "macOS language producer", "build", "Language delivery",
    "installed languages (aarch64-apple-darwin)", "installed languages (x86_64-apple-darwin)",
    "installed languages (aarch64-unknown-linux-musl)", "installed languages (x86_64-pc-windows-msvc)",
}

FIELDS = ("language", "snapshot", "release_id", "commit", "root", "inventory", "build")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()


def inputs(language, snapshot, release_id, commit, root, inventory, build):
    require(language in ("rust", "python"), "unknown language")
    parts = snapshot.split(".")
    require(len(parts) == 3 and all(re.fullmatch(r"0|[1-9][0-9]{0,9}", s)
                                    and int(s) < 2**32 for s in parts), "invalid snapshot")
    for number in (release_id, build):
        require(re.fullmatch("[1-9][0-9]{0,19}", number) and int(number) < 2**64, "invalid ID")
    require(re.fullmatch("[0-9a-f]{40}", commit) and commit != "0" * 40, "invalid commit")
    for pin in (root, inventory):
        require(re.fullmatch("[0-9a-f]{64}", pin), "invalid SHA-256")
    return SimpleNamespace(language=language, tag=f"bundle-talos-language-{language}-v{snapshot}",
                           release_id=release_id, commit=commit, root=root, inventory=inventory,
                           build=build, action="check-draft")


def confirm_build(args):
    path = f"actions/runs/{args.build}"
    run = controls.read(path)
    attempt = run["run_attempt"]
    require(type(run["id"]) is int and run["id"] == int(args.build)
            and run["workflow_id"] == 450684647
            and run["repository"]["id"] == run["head_repository"]["id"] == 1492908369
            and run["path"] == ".github/workflows/language.yml" and run["event"] == "push"
            and run["head_branch"] == "main" and run["head_sha"] == args.commit
            and run["status"] == "completed" and run["conclusion"] == "success"
            and type(attempt) is int and attempt > 0, "wrong build")
    page = controls.read(f"{path}/jobs?per_page=100")
    jobs = page["jobs"]
    require(page["total_count"] == len(jobs) == len(JOBS) and {j["name"] for j in jobs} == JOBS
            and len({j["id"] for j in jobs}) == len(jobs)
            and all(type(j["id"]) is int and j["id"] > 0 and type(j["run_id"]) is int
                    and j["head_sha"] == args.commit and j["run_id"] == run["id"]
                    and type(j["run_attempt"]) is int and j["run_attempt"] == attempt
                    and j["status"] == "completed" and j["conclusion"] == "success"
                    for j in jobs), "incomplete build")
    return attempt


def review(args, release, tag, attempt, draft):
    """Compare the stable fields across the saved, live and published representations."""
    rid = int(args.release_id)
    url = f"{API}/{rid}"
    require(type(release["id"]) is int and release["id"] == rid and release["url"] == url
            and release["assets_url"] == url + "/assets" and release["tag_name"] == args.tag
            and release["target_commitish"] == args.commit and release["prerelease"] is True
            and release["draft"] is draft and release["immutable"] is (not draft)
            and (release["published_at"] is None if draft else
                 isinstance(release["published_at"], str) and bool(release["published_at"]))
            and isinstance(release["name"], str) and release["name"].strip()
            and isinstance(release["body"], str), "release changed")
    assets = release["assets"]
    require(type(assets) is list and 4 <= len(assets) <= 292, "asset count")
    files = {}
    for asset in assets:
        checksum = asset["digest"]
        require(re.fullmatch("sha256:[0-9a-f]{64}", checksum)
                and type(asset["size"]) is int and asset["size"] >= 0, "asset metadata")
        files[asset["name"]] = {"length": asset["size"], "sha256": checksum[7:]}
    entries = transfer.inventory(assets, files, args.tag, draft)
    manifest = dict(bundle_id=f"talos-language-{args.language}", files=files, schema_version=1)
    require(files["1.root.json"]["sha256"] == args.root and "timestamp.json" in files
            and digest(manifest) == args.inventory, "unreviewed assets")
    identity = dict(repository=REPO, release_id=rid, tag=args.tag, tag_object=tag.decode("ascii"),
                    source=args.commit, build=int(args.build), attempt=attempt, title=release["name"],
                    notes=release["body"], prerelease=release["prerelease"],
                    root=args.root, inventory=args.inventory,
                    asset_ids={k: v[0] for k, v in entries.items()})
    return digest(identity), files


def confirm(args, expected, files, attempt, draft=True):
    _, evidence = transfer.capture(args, files, args.tag, draft)
    raw = decode(evidence["release.json"])
    actual, _ = review(args, raw, evidence["tag.txt"], attempt, draft)
    require(actual == expected and controls.protected_head() == args.commit, "review changed")


def prepare(values, receipt, packager):
    """Use the Rust verifier on the operator's saved evidence and the downloaded files."""
    args = inputs(*values)
    require(packager.is_absolute(), "use an absolute packager path")
    evidence = receipt / "evidence"
    command = [packager, "release-check-download", *values[:3], "draft", *values[3:6],
               evidence, receipt / "downloaded"]
    transfer.run(command, 4096)
    attempt = confirm_build(args)
    pin, files = review(args, decode((evidence / "release.json").read_bytes()),
                        (evidence / "tag.txt").read_bytes(), attempt, True)
    confirm(args, pin, files, attempt)
    return {"tag": args.tag, "review": pin, "publication_authorized": False}


def dispatch():
    """Recheck the manual run and the live draft. This module only performs reads."""
    required = {
        "GITHUB_REPOSITORY": REPO, "GITHUB_REPOSITORY_ID": "1492908369",
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REF": "refs/heads/main",
        "GITHUB_REF_PROTECTED": "true", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_ACTOR_ID": "6157210", "GITHUB_TRIGGERING_ACTOR": "wjhuang88",
        "GITHUB_WORKFLOW_REF": f"{REPO}/.github/workflows/publish-language.yml@refs/heads/main",
    }
    require(all(os.environ[k] == v for k, v in required.items()), "unexpected workflow context")
    values = decode(os.environ["REVIEW_INPUTS"].encode("utf-8"))
    expected = values.pop("review")
    args = inputs(**values)
    require(re.fullmatch("[0-9a-f]{64}", expected)
            and args.commit == os.environ["GITHUB_SHA"] == os.environ["GITHUB_WORKFLOW_SHA"]
            and args.commit == transfer.run(["git", "rev-parse", "HEAD"], 64).decode().strip(),
            "unexpected source")
    attempt = confirm_build(args)
    release = decode(transfer.api(f"{API}/{args.release_id}"))
    require(release["tag_name"] == args.tag, "unexpected draft tag")
    tag = transfer.check_tag(args.tag, args.commit)
    actual, files = review(args, release, tag, attempt, True)
    require(actual == expected, "review changed")
    confirm(args, expected, files, attempt)
    return args, expected, files, attempt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in FIELDS:
        parser.add_argument(field)
    parser.add_argument("receipt", type=Path, help="private check-draft output")
    parser.add_argument("--packager", required=True, type=Path)
    options = vars(parser.parse_args())
    try:
        report = prepare([options[k] for k in FIELDS], options["receipt"], options["packager"])
        print(json.dumps(report, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError, subprocess.SubprocessError):
        sys.exit("Draft verification failed. Check the source, build and recorded draft.")
