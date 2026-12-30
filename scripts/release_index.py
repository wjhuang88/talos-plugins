"""Generate the public discovery file offline from reviewed release receipts."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1] / "docs/releases"
REPO = "wjhuang88/talos-plugins"
BASE = f"https://github.com/{REPO}"
BOUND = 128 * 1024
# Add a manifest and its independent public verification only after publication.
# Pinning inputs prevents a draft or an unrelated file in this directory entering the feed.
# The filename distinguishes independent batches that use the same version.
STABLE = {
    "languages-0.1.0": ("0.1.0",
                        "0aa7ddb097a1d8e47998eda5474ab5e0ba2119f9afcf1e61731de926a9b4b523",
                        "6d31e40997382267c231dad78b2df1c9388c1739713631dc454adbb32c0b6309"),
    "languages-0.3.2": ("0.3.2",
                        "6c92aabe5116efd63c4dbe264bdd3485b31f3045c384f6beed1e19a2ffaabc61",
                        "e0828a322f686d13adc343ba900d92cd06cf83095bbe9668bdf53a922d7d120c"),
}
PREVIEWS = {
    "previews-2026-12-29.json": "60a483330ac2964b06269939e65ee861f99edd6758dfa3e0ef175367702d7c71",
    "previews-2026-12-30-windows.json":
        "3280c23c423e20e7134fe7da8912c41be6820c5902516ac6050ca18688907037",
}
NATIVE = {
    "x86_64-unknown-linux-musl": "linux-musl",
    "aarch64-unknown-linux-musl": "linux-musl",
    "x86_64-pc-windows-msvc": "windows",
    "aarch64-apple-darwin": "macos",
    "x86_64-apple-darwin": "macos",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def version(text):
    # Ordinary releases and previews both use numeric triples. Channel is separate.
    require(isinstance(text, str) and len(text) <= 32
            and re.fullmatch(r"(0|[1-9][0-9]*)(\.(0|[1-9][0-9]*)){2}", text), "invalid version")
    return tuple(map(int, text.split(".")))


def unique(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), "duplicate JSON field")
    return fields


def bounded(path):
    require(path.is_file() and not path.is_symlink(), f"expected regular file {path.name}")
    with path.open("rb") as stream:
        data = stream.read(BOUND + 1)
    require(0 < len(data) <= BOUND, f"unexpected length for {path.name}")
    return data


def reject_number(_):
    raise ValueError("non-integer JSON number")


def read(path, pin):
    data = bounded(path)
    require(sha256(data).hexdigest() == pin, f"unreviewed input {path.name}")
    doc = json.loads(data.decode("utf-8"), object_pairs_hook=unique,
                     parse_constant=reject_number, parse_float=reject_number)
    require(doc["repository"] == REPO, "unexpected repository")
    return doc


def public(receipt, preview):
    require(receipt["draft"] is False and receipt["immutable"] is True
            and receipt["prerelease"] is preview
            and receipt["attestation_type"] == "https://in-toto.io/attestation/release/v0.2",
            "missing public release verification")


def package(p, channel):
    name, target, rev = p["id"], p["target"], p["version"]
    version(rev)
    require(channel in ("stable", "preview"), "invalid channel")
    for field in ("bytes", "component_bytes", "release_id", "asset_id"):
        require(type(p[field]) is int and 0 < p[field] < 2**53, f"invalid {field}")
    for field, size in (("source", 40), ("tag_sha", 40), ("sha256", 64),
                        ("component_sha256", 64), ("attested_payload_sha256", 64)):
        require(len(p[field]) == size and re.fullmatch("[0-9a-f]+", p[field]), f"invalid {field}")
    stamp = p["published_at"]
    require(len(stamp) == 20 and stamp.isascii(), "invalid publication time")
    datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ")
    native = name == "talos-computer"
    tag = f"bundle-{name}-v{rev}"
    if native:
        require(target in NATIVE and channel == "preview", "unsupported Computer target or channel")
        tag += "-" + NATIVE[target]
        asset = f"{name}-{rev}-{target}.tbnd"
        capability = "computer"
    else:
        require(re.fullmatch("talos-language-[a-z]+(-[a-z]+)*", name) and target == "portable",
                "invalid portable identity")
        asset = f"{p['sha256']}.{name}-{rev}-portable.tbnd"
        capability = "language." + name.removeprefix("talos-language-")
    require(p["tag"] == tag and p["asset"] == asset, "wrong tag or asset")
    if native or channel == "stable":
        require(p["tag_sha"] == p["source"], "expected direct tag")
    else:
        require(p["tag_sha"] != p["source"], "expected annotated preview tag")
    return {
        "id": name, "target": target, "channel": channel, "version": rev,
        "source": p["source"], "tag": tag, "tag_sha": p["tag_sha"],
        "release_id": p["release_id"], "asset": asset, "asset_id": p["asset_id"],
        "url": f"{BASE}/releases/download/{tag}/{asset}",
        "bytes": p["bytes"], "sha256": p["sha256"], "published_at": p["published_at"],
        "attested_payload_sha256": p["attested_payload_sha256"],
        "tbnd_version": 1, "manifest_schema": 4 if native else 3,
        "host_protocol": {"min": 1, "max": 1}, "symbol_protocol": None if native else 1,
        "component": {
            "id": name, "capability": capability, "capability_version": "1.0.0",
            "carrier": "helper" if native else "wasm", "abi": 1 if native else 2,
            "bytes": p["component_bytes"], "sha256": p["component_sha256"],
        },
        "secondary_support": target == "x86_64-apple-darwin",
    }


def languages(manifest, receipt, name, rev, pin):
    public(receipt, False)
    path = f"docs/releases/{name}.json"
    require(re.fullmatch("[0-9a-f]{40}", receipt["publisher_commit"])
            and receipt["publication_environment"] == "language-release"
            and receipt["kit_versions"] == ["0.12.0-preview.2", "0.12.0-preview.5"]
            and receipt["kit_target"] == "x86_64-unknown-linux-musl"
            and manifest["kit"] == receipt["kit_versions"][0], "unrecognized publication evidence")
    require(receipt["review"] == "approved" and receipt["manifest_sha256"] == pin
            and receipt["manifest"] == f"{BASE}/blob/{receipt['publisher_commit']}/{path}"
            and receipt["source"] == manifest["source"] and receipt["source_ci"] == manifest["source_run"]
            and receipt["version"] == manifest["version"] == rev, "verification does not match manifest")
    require(manifest["target"] == "portable" and manifest["capability_version"] == "1.0.0"
            and all(type(manifest[k]) is int and manifest[k] == expected for k, expected in
                    (("tbnd", 1), ("schema", 3), ("host_protocol", 1), ("language_abi", 2),
                     ("symbol_protocol", 1))), "incompatible language release")
    require(len(manifest["packages"]) > 0, "empty manifest")
    for p, result in zip(manifest["packages"], receipt["results"], strict=True):
        require(all(p[k] == result[k] for k in ("language", "release_id", "asset_id"))
                and p["bytes"] == result["download_bytes"] and p["sha256"] == result["download_sha256"]
                and result["kits_passed"] == len(receipt["kit_versions"]) > 0, "wrong download receipt")
        entry = package(dict(p, source=manifest["source"], tag_sha=manifest["source"], version=rev,
                             target=manifest["target"], published_at=result["published_at"],
                             attested_payload_sha256=result["attested_payload_sha256"],
                             component_bytes=p["wasm_bytes"], component_sha256=p["wasm_sha256"]), "stable")
        require(p["id"] == "talos-language-" + p["language"] and p["url"] == entry["url"]
                and p["capability"] == entry["component"]["capability"], "wrong package identity")
        yield entry


def history(root):
    for name, (rev, pin, verification) in STABLE.items():
        manifest = read(root / f"{name}.json", pin)
        receipt = read(root / f"{name}-verification.json", verification)
        yield from languages(manifest, receipt, name, rev, pin)
    for name, pin in PREVIEWS.items():
        receipt = read(root / name, pin)
        public(receipt, True)
        for p in receipt["packages"]:
            yield package(p, "preview")


def latest(records):
    selected, tags, releases = {}, {}, {}
    seen, assets = set(), set()
    for p in records:
        key = p["id"], p["target"], p["channel"]
        candidate = version(p["version"])
        require((key, candidate) not in seen and p["asset_id"] not in assets, "duplicate release entry")
        seen.add((key, candidate))
        assets.add(p["asset_id"])
        # One native release can cover two targets under the same tag.
        identity = tuple(p[k] for k in ("release_id", "source", "tag_sha", "published_at",
                                       "attested_payload_sha256", "channel"))
        require(tags.setdefault(p["tag"], identity) == identity
                and releases.setdefault(p["release_id"], p["tag"]) == p["tag"], "conflicting release")
        if key not in selected or version(selected[key]["version"]) < candidate:
            selected[key] = p
    require(bool(selected), "empty index")
    return [selected[key] for key in sorted(selected)]


def generate(root):
    obj = {"schema_version": 1, "repository": REPO, "packages": latest(history(root))}
    data = (json.dumps(obj, indent=2) + "\n").encode()
    require(len(data) <= BOUND, "release index too large")
    return data


def check(root):
    # Byte equality also rejects duplicate fields, unknown schemas and extra rows.
    require(bounded(root / "index.json") == generate(root), "stale or invalid docs/releases/index.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true", help="print the reviewed JSON to stdout")
    try:
        if parser.parse_args().render:
            sys.stdout.buffer.write(generate(ROOT))
        else:
            check(ROOT)
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        sys.exit(f"Release index check failed. {error}")
