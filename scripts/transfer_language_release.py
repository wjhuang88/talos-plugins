"""Transfer one approved language snapshot to an existing draft or check a download."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading

REPO = "wjhuang88/talos-plugins"
API = f"https://api.github.com/repos/{REPO}/releases"
UPLOAD = f"https://uploads.github.com/repos/{REPO}/releases"
WEB = f"https://github.com/{REPO}/releases/download"
MIB = 1024 * 1024
TIMEOUT = 180
TIMESTAMP = "timestamp.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def run(command, limit):
    """Bound both time and bytes, including for a server that stalls mid-response."""
    def interrupt():
        # Git can leave a transport process holding the output pipe open.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, start_new_session=True) as process:
        timer = threading.Timer(TIMEOUT, interrupt)
        timer.start()
        try:
            data = process.stdout.read(limit + 1)
            require(len(data) <= limit, "response too large")
            require(process.wait() == 0, "command failed or timed out")
            return data
        finally:
            timer.cancel()
            timer.join()
            if process.poll() is None:
                interrupt()


def api(url, *, body=None, size=None):
    args = ["gh", "api", "--hostname", "github.com"]
    if body is not None:
        args.extend(["--method", "POST", "--input", body, "-H", "Content-Type: application/octet-stream"])
    if size is not None:
        args.extend(["-H", "Accept: application/octet-stream"])
    return run([*args, url], 2 * MIB if size is None else size)


def check_tag(tag, commit):
    ref = f"refs/tags/{tag}"
    raw = run(["git", "ls-remote", "--tags", "--exit-code", f"https://github.com/{REPO}.git",
               ref, ref + "^{}"], 1024)
    lines = raw.decode("ascii").splitlines()
    if len(lines) == 2:
        direct, name = lines[0].split("\t")
        require(name == ref and re.fullmatch("[0-9a-f]{40}", direct)
                and direct not in ("0" * 40, commit), "invalid annotated tag")
        ref += "^{}"
    require(len(lines) in (1, 2) and lines[-1] == f"{commit}\t{ref}", "wrong release tag")
    return raw


def check_asset(asset, files, tag, draft):
    name = asset["name"]
    asset_id = asset["id"]
    require(name in files and type(asset_id) is int and 0 < asset_id < 2**64, "unexpected asset")
    url = asset["browser_download_url"]
    expected = files[name]
    require(asset["url"] == f"{API}/assets/{asset_id}" and asset["state"] == "uploaded"
            and type(asset["size"]) is int and asset["size"] == expected["length"]
            and asset["digest"] == "sha256:" + expected["sha256"]
            and (url == f"{WEB}/{tag}/{name}" or draft and re.fullmatch(
                re.escape(WEB) + "/untagged-[a-zA-Z0-9-]+/" + re.escape(name), url)),
            "asset details differ")
    return asset_id


def inventory(entries, files, tag, draft):
    require(type(entries) is list and len(entries) == len(files), "wrong remote asset count")
    checked = {}
    for entry in entries:
        asset_id = check_asset(entry, files, tag, draft)
        checked[entry["name"]] = (asset_id, entry["browser_download_url"])
    require(checked.keys() == files.keys() and len({a[0] for a in checked.values()}) == len(files),
            "duplicate or missing assets")
    return checked


def capture(args, files, tag, draft):
    """Compare both GitHub views. Fetch only locally constructed page URLs."""
    release_url = f"{API}/{args.release_id}"
    raw = api(release_url)
    release = decode(raw)
    require(type(release["id"]) is int and str(release["id"]) == args.release_id
            and release["url"] == release_url and release["assets_url"] == release_url + "/assets"
            and release["tag_name"] == tag and release["draft"] is draft
            and release["prerelease"] is True and release["target_commitish"] == args.commit
            and (release["published_at"] is None) == draft
            and release["immutable"] is (not draft), "wrong release or phase")
    if args.action == "upload-draft":
        require(release["upload_url"] == f"{UPLOAD}/{args.release_id}/assets" + "{?name,label}",
                "wrong upload URL")
    entries = inventory(release["assets"], files, tag, draft)
    pages = []
    # A full final page needs a further empty read to establish the end.
    for number in range(len(files) // 100 + 1):
        page = decode(api(f"{release_url}/assets?per_page=100&page={number + 1}"))
        require(type(page) is list and len(page) == min(100, len(files) - 100 * number),
                "incomplete asset page")
        if page:
            pages.append(page)
    require(entries == inventory([a for page in pages for a in page], files, tag, draft),
            "GitHub views disagree")
    tag_data = check_tag(tag, args.commit)
    encoded = json.dumps(pages, separators=(",", ":")).encode("ascii")
    require(len(encoded) <= 2 * MIB, "combined asset pages too large")
    return entries, {"tag.txt": tag_data, "release.json": raw, "assets.json": encoded}


def upload(args, files, paths, tag, log):
    """Only this path can write to GitHub. Never retry or replace an asset."""
    capture(args, {}, tag, True)
    ids = {}
    for name in [*sorted(files.keys() - {TIMESTAMP}), TIMESTAMP]:
        if name == TIMESTAMP:
            pending = {k: files[k] for k in ids}
            remote, _ = capture(args, pending, tag, True)
            require({k: v[0] for k, v in remote.items()} == ids, "changed draft before timestamp")
        record(log, event="attempt", name=name, **files[name])
        url = f"{UPLOAD}/{args.release_id}/assets?name={name}"
        response = decode(api(url, body=paths[name]))
        asset_id = check_asset(response, {name: files[name]}, tag, True)
        require(asset_id not in ids.values(), "repeated upload ID")
        ids[name] = asset_id
        record(log, event="acknowledged", name=name, asset_id=asset_id, **files[name])
    return ids


def record(log, **row):
    log.write(json.dumps(row, sort_keys=True) + "\n")
    log.flush()
    os.fsync(log.fileno())


def transfer(args):
    require(os.name == "posix", "use a POSIX publishing machine")
    parts = args.snapshot.split(".")
    require(len(parts) == 3 and all(re.fullmatch(r"0|[1-9][0-9]{0,9}", p)
                                    and int(p) < 2**32 for p in parts), "invalid version")
    require(re.fullmatch(r"[1-9][0-9]{0,19}", args.release_id) and int(args.release_id) < 2**64,
            "invalid release ID")
    require(re.fullmatch("[0-9a-f]{40}", args.commit) and args.commit != "0" * 40,
            "invalid source commit")
    tag = f"bundle-talos-language-{args.language}-v{args.snapshot}"
    output = args.output
    require(not any(p.is_symlink() or p.is_junction() for p in output.parents)
            and not output.resolve().is_relative_to(args.assets.resolve()), "unsafe output path")
    output.mkdir(mode=0o700)
    restored = output / "verified"
    run([args.packager, "release-restore", args.language, args.inventory, args.assets, restored], 4096)
    paths = {p.name: p for directory in ("metadata", "targets")
             for p in (restored / directory).iterdir()}
    files = {name: {"length": path.stat().st_size, "sha256": sha256(path.read_bytes()).hexdigest()}
             for name, path in paths.items()}
    require(files["1.root.json"]["sha256"] == args.root, "wrong initial root")
    # Bind the actual upload selection, including withdrawals, to the reviewed inventory.
    manifest = {"bundle_id": f"talos-language-{args.language}", "files": files, "schema_version": 1}
    canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
    require(sha256(canonical).hexdigest() == args.inventory, "incomplete upload selection")
    draft = args.action != "check-public"
    with (output / "transfer.jsonl").open("x", encoding="utf-8") as log:
        record(log, event="start", action=args.action, tag=tag, source_commit=args.commit,
               release_id=args.release_id, root_sha256=args.root, assets_sha256=args.inventory)
        sent = upload(args, files, paths, tag, log) if args.action == "upload-draft" else None
        entries, evidence = capture(args, files, tag, draft)
        if sent is not None:
            require({k: v[0] for k, v in entries.items()} == sent, "changed draft after upload")
        docs = output / "evidence"
        docs.mkdir()
        for name, raw in evidence.items():
            (docs / name).write_bytes(raw)
        downloaded = output / "downloaded"
        downloaded.mkdir()
        for name, expected in files.items():
            asset_id = entries[name][0]
            data = api(f"{API}/assets/{asset_id}", size=expected["length"])
            require(len(data) == expected["length"] and sha256(data).hexdigest() == expected["sha256"],
                    "incorrect download")
            (downloaded / name).write_bytes(data)
        result = run([args.packager, "release-check-download", args.language, args.snapshot,
                      args.release_id, "draft" if draft else "public", args.commit, args.root,
                      args.inventory, docs, downloaded], 4096)
        record(log, event="verified", report=decode(result))
    return result.decode("utf-8").strip()


def parse(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=["check-draft", "check-public", "upload-draft"])
    parser.add_argument("language", choices=["rust", "python"])
    parser.add_argument("snapshot", help="reviewed three-part snapshot version")
    parser.add_argument("release_id", help="existing numeric GitHub release ID")
    parser.add_argument("commit", help="source commit, 40 lowercase hex digits")
    parser.add_argument("root", help="reviewed initial root SHA-256")
    parser.add_argument("inventory", help="reviewed release-stage assets SHA-256")
    parser.add_argument("assets", type=Path, help="local staged assets directory")
    parser.add_argument("output", type=Path, help="new private directory for checks and receipts")
    parser.add_argument("--packager", required=True, type=Path, help="absolute path to trusted packager")
    args = parser.parse_args(argv)
    if not args.packager.is_absolute():
        parser.error("use an absolute path to the trusted packager")
    return args


if __name__ == "__main__":
    try:
        print(transfer(parse()))
    except (ValueError, OSError, KeyError, TypeError, RecursionError, subprocess.SubprocessError):
        sys.exit("Transfer stopped. Inspect the private log and release before any further action.")
