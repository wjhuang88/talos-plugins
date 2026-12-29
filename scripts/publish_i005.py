"""Publish only the two drafts reviewed under decision 028. No upload or retry."""
from hashlib import sha256
import http.client
import json
import os
from pathlib import Path
import re
from types import SimpleNamespace

from check_language_draft import confirm_build
from check_release_protection import OWNER, protected_head, read
from transfer_language_release import API, MIB, REPO, WEB, api, decode, inventory, require, run


SOURCE = "b81af3dbbcce7f91bb842a6152cbb1a33c065913"
BUILD = 52228346798
RECORD = Path("docs/releases/languages-0.3.2.json")
PIN = "6c92aabe5116efd63c4dbe264bdd3485b31f3045c384f6beed1e19a2ffaabc61"
LANGUAGES = ["rust", "python"]


def reviewed_packages():
    raw = RECORD.read_bytes()
    require(sha256(raw).hexdigest() == PIN, "unreviewed manifest")
    manifest = decode(raw)
    rows = manifest["packages"]
    require(manifest["source"] == SOURCE and manifest["source_run"] == BUILD
            and manifest["source_attempt"] == 1 and manifest["repository"] == REPO
            and manifest["version"] == "0.3.2" and manifest["target"] == "portable"
            and manifest["schema"] == 3 and manifest["tbnd"] == 1
            and manifest["language_abi"] == 2 and manifest["host_protocol"] == 1
            and manifest["capability_version"] == "1.0.0" and manifest["symbol_protocol"] == 1
            and [p["language"] for p in rows] == LANGUAGES, "unexpected release scope")
    for field in ("release_id", "asset_id", "sha256", "wasm_sha256"):
        require(len({p[field] for p in rows}) == len(rows), "duplicate release identity")
    for p in rows:
        name = "talos-language-" + p["language"]
        require(p["id"] == name and p["capability"] == "language." + p["language"]
                and p["tag"] == f"bundle-{name}-v0.3.2"
                and re.fullmatch("[a-f0-9]{64}", p["sha256"])
                and p["asset"] == f"{p['sha256']}.{name}-0.3.2-portable.tbnd"
                and p["url"] == f"{WEB}/{p['tag']}/{p['asset']}"
                and all(type(p[k]) is int and p[k] > 0 for k in ("release_id", "asset_id", "bytes"))
                and all(re.fullmatch("[a-f0-9]{64}", p[k]) for k in ("wasm_sha256", "notes_sha256"))
                and type(p["wasm_bytes"]) is int and 0 < p["wasm_bytes"] < 8 * MIB
                and p["bytes"] < MIB, "wrong package")
    return rows


def check_dispatch():
    expected = {
        "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_REPOSITORY": REPO,
        "GITHUB_REPOSITORY_ID": "1492908369", "GITHUB_ACTOR_ID": str(OWNER),
        "GITHUB_ACTOR": "wjhuang88", "GITHUB_TRIGGERING_ACTOR": "wjhuang88", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_REF": "refs/heads/main", "GITHUB_REF_PROTECTED": "true",
        "GITHUB_WORKFLOW_REF": f"{REPO}/.github/workflows/publish-i005.yml@refs/heads/main",
    }
    require(all(os.environ[k] == v for k, v in expected.items()), "unexpected dispatch")
    inputs = decode(os.environ["REVIEW_INPUTS"].encode())
    head = os.environ["GITHUB_SHA"]
    require(set(inputs) == {"main", "inventory", "build"} and inputs["inventory"] == PIN
            and re.fullmatch("[1-9][0-9]{0,18}", inputs["build"])
            and re.fullmatch("[0-9a-f]{40}", head)
            and head == inputs["main"] == os.environ["GITHUB_WORKFLOW_SHA"]
            and run(["git", "rev-parse", "HEAD"], 64).decode().strip() == head
            and head == protected_head(), "wrong review or main commit")
    for commit, build in ((SOURCE, BUILD), (head, int(inputs["build"]))):
        attempt = confirm_build(SimpleNamespace(commit=commit, build=str(build)))
        require(attempt == 1, "unexpected build attempt")
    return head


def check_assets(p, assets, draft):
    files = {p["asset"]: {"length": p["bytes"], "sha256": p["sha256"]}}
    entries = inventory(assets, files, p["tag"], draft)
    asset, = assets
    require(asset["id"] == p["asset_id"] and type(asset["uploader"]["id"]) is int
            and asset["uploader"]["id"] == OWNER
            and asset["content_type"] == "application/octet-stream" and asset["label"] in ("", None),
            "wrong attachment")
    return entries


def check_release(p, release, draft):
    url = f"{API}/{p['release_id']}"
    require(type(release["id"]) is int and release["id"] == p["release_id"]
            and release["url"] == url and release["assets_url"] == url + "/assets"
            and type(release["author"]["id"]) is int
            and release["author"]["id"] == OWNER and release["tag_name"] == p["tag"]
            and release["name"] == p["title"] and release["target_commitish"] == SOURCE
            and sha256(release["body"].encode()).hexdigest() == p["notes_sha256"]
            and release["prerelease"] is False and release["draft"] is draft
            and release["immutable"] is (not draft)
            and (draft or release["html_url"] == f"https://github.com/{REPO}/releases/tag/{p['tag']}")
            and (release["published_at"] is None if draft else
                 isinstance(release["published_at"], str) and bool(release["published_at"])),
            "changed release")
    return check_assets(p, release["assets"], draft)


def confirm(p, draft):
    path = f"releases/{p['release_id']}"
    embedded = check_release(p, read(path), draft)
    require(check_assets(p, read(f"{path}/assets?per_page=100"), draft) == embedded,
            "asset inventories differ")


def check_tags(rows):
    # These are owner-created direct refs. The job cannot create, move or delete them.
    for package in rows:
        tag = read("git/ref/tags/" + package["tag"])
        require(tag["ref"] == "refs/tags/" + package["tag"] and tag["object"]["type"] == "commit"
                and tag["object"]["sha"] == SOURCE, "wrong protected tag")


def ready(p, head):
    confirm(p, True)
    data = api(f"{API}/assets/{p['asset_id']}", size=p["bytes"])
    require(len(data) == p["bytes"] and sha256(data).hexdigest() == p["sha256"],
            "draft bytes differ")
    require(protected_head() == head, "main changed")
    confirm(p, True)


def publish_once(p):
    # No redirects or retries for the single write. A lost response requires inspection.
    change = {"draft": False, "prerelease": False, "make_latest": "false"}
    headers = {"User-Agent": "talos-plugins-i005", "Content-Type": "application/json",
               "Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    client = http.client.HTTPSConnection("api.github.com", timeout=60)
    try:
        client.request("PATCH", f"/repos/{REPO}/releases/{p['release_id']}",
                       body=json.dumps(change).encode(), headers=headers)
        response = client.getresponse()
        require(response.status == 200, "inspect the release before further action")
        result = response.read(2 * MIB + 1)
        require(len(result) <= 2 * MIB, "oversized publication response")
    finally:
        client.close()
    check_release(p, decode(result), False)
    confirm(p, False)
    check_tags([p])


def publish():
    rows = reviewed_packages()
    head = check_dispatch()
    check_tags(rows)
    # A stale or previously used inventory must fail before the first write.
    for p in rows:
        ready(p, head)
    for p in rows:
        require(check_dispatch() == head, "dispatch changed")
        check_tags(rows)
        ready(p, head)
        print("Publishing", p["tag"], p["release_id"], p["asset_id"], flush=True)
        publish_once(p)
        print("Verified", p["url"], p["sha256"], flush=True)


if __name__ == "__main__":
    publish()
