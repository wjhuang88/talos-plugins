"""Compare per-language TBND files and schema 1 packages with their producer inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tomllib
import struct
from compression import zstd


REPO = Path(__file__).resolve().parents[1]
# Default builds, release downloads and signing still cover only this pair.
LANGUAGES = ("rust", "python")
# Keys are selectable guests. Values are their additional notice files.
LOCAL_GUESTS = {
    "go": (),
    "javascript": ("jsdoc",),
    "typescript": ("javascript", "jsdoc"),
    "c": (),
    "cpp": ("c",),
    "java": (),
    "kotlin": ("nvim-treesitter",),
    "c-sharp": (),
    "dart": (),
    "swift": (),
    "bash": (),
    "powershell": (),
    "lua": (),
    "php": (),
    "ruby": (),
    "json": (),
    "toml": (),
    "sql": (),
    "html": ("css", "javascript", "jsdoc"),
    "css": (),
    "markdown": ("css", "html", "javascript", "jsdoc", "toml", "yaml", "nvim-treesitter"),
}
SELECTABLE = (*LANGUAGES, *LOCAL_GUESTS)
METADATA = ("1.root.json", "1.targets.json", "1.snapshot.json", "timestamp.json")


def bundle_version(language):
    if language not in SELECTABLE:
        raise ValueError("unknown language")
    version = (REPO / "languages" / language / "BUNDLE_VERSION").read_text(encoding="ascii").strip()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version):
        raise ValueError("invalid language version")
    return version


def archive_name(language):
    return f"talos-language-{language}-{bundle_version(language)}-portable.tbnd"


def candidate_versions(version):
    prefix, patch = version.rsplit(".", 1)
    return version, f"{prefix}.{int(patch) + 1}"


def check_archive(root, version, language, archive):
    notices = REPO / "THIRD-PARTY-NOTICES.txt"
    if language in LOCAL_GUESTS:
        directory = REPO / "package/language-notices"
        names = ("common", language, *LOCAL_GUESTS[language])
        notices = b"\n".join((directory / f"{name}.txt").read_bytes() for name in names)
    return check_contents(archive, f"talos-language-{language}", version, language,
                          root / language / "provider.wasm", REPO / "LICENSE", notices)


def source_bytes(source):
    return source if isinstance(source, bytes) else source.read_bytes()


def source_size(source):
    return len(source) if isinstance(source, bytes) else source.stat().st_size


def check_contents(archive, plugin, version, language, provider, license_path, notices_path):
    """Check the exact envelope, metadata and original bytes with an independent decoder."""
    entry = f"plugins/{plugin}/provider.wasm"
    expected = {entry: provider}
    component = dict(id=plugin, capability=f"language.{language}", capability_version="1.0.0",
                     carrier="wasm", abi=2, target="portable", entry=entry,
                     size=provider.stat().st_size, digest="sha256:" + hashlib.sha256(provider.read_bytes()).hexdigest())
    manifest = dict(schema_version=3, bundle=dict(id=plugin, version=version,
                    host_protocol_min=1, host_protocol_max=1), components=[component], assets=[])
    for entry, path in (("assets/license", license_path), ("assets/third-party-notices.txt", notices_path)):
        expected[entry] = path
        digest = "sha256:" + hashlib.sha256(source_bytes(path)).hexdigest()
        manifest["assets"].append(dict(entry=entry, size=source_size(path), digest=digest))
    digest = check_tbnd(archive, manifest, expected)
    print(f"{digest}  {archive.name}")
    return (f"{plugin} {version} sha256:{digest}\n"
            f"{plugin} {component['capability']} ABI {component['abi']} {component['digest']}\n")


def check_tbnd(archive, manifest, expected):
    """Check a single component and its assets against independently selected inputs."""
    if (archive.suffix != ".tbnd" or archive.is_symlink() or not archive.is_file()
            or not 16 <= archive.stat().st_size <= 128 * 1024**2):
        raise ValueError("expected a bounded regular .tbnd file")
    with archive.open("rb") as stream:
        wire = stream.read(128 * 1024**2 + 1)
    magic, envelope, m, p = struct.unpack_from("<4sIII", wire)
    if (magic != b"TBND" or envelope != 1 or not 0 < m <= 1024**2 or p < 6
            or 16 + m + p != len(wire) or len(wire) > 128 * 1024**2):
        raise ValueError("invalid TBND header or lengths")
    actual = tomllib.loads(wire[16:16 + m].decode("utf-8"))
    if (actual != manifest or type(actual["schema_version"]) is not int
            or type(actual["bundle"]["host_protocol_min"]) is not int
            or type(actual["bundle"]["host_protocol_max"]) is not int
            or any(type(c["abi"]) is not int for c in actual["components"])
            or any(type(row["size"]) is not int or row["size"] > 64 * 1024**2
                   for row in actual["components"] + actual["assets"])):
        raise ValueError("unexpected TBND manifest or entry digest")
    frame = wire[16 + m:]
    size = sum(source_size(path) for path in expected.values())
    if (size + m > 256 * 1024**2 or not frame.startswith(b"\x28\xb5\x2f\xfd")
            or not frame[4] or frame[4] & 0x1f or zstd.get_frame_size(frame) != p
            or zstd.get_frame_info(frame).decompressed_size != size):
        raise ValueError("unexpected TBND Zstandard frame")
    # RFC 8878 section 3.1.1.1.2. Descriptor 104 encodes exactly 8 MiB.
    if (size > 8 * 1024**2 if frame[4] & 0x20 else frame[5] > 104):
        raise ValueError("excessive TBND decoder window")
    decoder = zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max: 23})
    plain = decoder.decompress(frame, max_length=size + 1)
    if not decoder.eof or decoder.unused_data or len(plain) != size:
        raise ValueError("incorrect TBND frame consumption")
    offset = 0
    for entry, source in sorted(expected.items()):
        end = offset + source_size(source)
        if plain[offset:end] != source_bytes(source):
            raise ValueError(f"{entry}: TBND payload differs from producer input")
        offset = end
    return hashlib.sha256(wire).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def check_roles(files):
    """Check the disposable producer's role assignments and links. Talos verifies signatures."""
    roles = {}
    assignments = {}
    for name, raw in files.items():
        role = name.removeprefix("1.").removesuffix(".json")
        try:
            envelope = json.loads(raw.decode("utf-8"))
            body = envelope["signed"]
            signatures = envelope["signatures"]
            if (canonical(envelope) != raw or set(envelope) != {"signed", "signatures"}
                    or body["_type"] != role or type(body["version"]) is not int or body["version"] != 1
                    or not isinstance(signatures, list) or len(signatures) != 1
                    or not re.fullmatch("[0-9a-f]{64}", signatures[0]["keyid"])
                    or not re.fullmatch("[0-9a-f]{128}", signatures[0]["sig"])):
                raise ValueError
            assignments[role] = {"keyids": [signatures[0]["keyid"]], "threshold": 1}
            roles[role] = body
        except (KeyError, TypeError, ValueError, RecursionError) as error:
            raise ValueError(f"invalid candidate metadata in {name}") from error

    root = roles["root"]
    keys = root.get("keys")
    if (not isinstance(keys, dict) or len(keys) != 4
            or canonical(root.get("roles")) != canonical(assignments)
            or {a["keyids"][0] for a in assignments.values()} != set(keys)
            or any(hashlib.sha256(canonical(key)).hexdigest() != kid for kid, key in keys.items())):
        raise ValueError("inconsistent candidate role keys")
    return roles, set(keys)


def check_signed(root, version, language, directory, archive, root_sha256, reports):
    """Independently check the public inventory and the two producer inputs."""
    metadata = directory / "metadata"
    targets = directory / "targets"
    if (set(directory.iterdir()) != {metadata, targets}
            or set(metadata.iterdir()) != {metadata / name for name in METADATA}
            or any(p.is_symlink() for p in [directory, metadata, targets, *metadata.iterdir()])):
        raise ValueError("unexpected signed candidate inventory")
    for path in metadata.iterdir():
        if not path.is_file() or not 0 < path.stat().st_size <= 1024**2:
            raise ValueError("unexpected metadata file")
    files = {name: (metadata / name).read_bytes() for name in METADATA}
    if root_sha256 is not None and hashlib.sha256(files["1.root.json"]).hexdigest() != root_sha256:
        raise ValueError("unexpected root digest")
    roles, keys = check_roles(files)
    index = roles["targets"]["targets"]
    expected = set()
    for release in candidate_versions(version):
        name = f"talos-language-{language}-{release}-portable.tbnd"
        if name not in index:
            raise ValueError(f"missing signed target {name}")
        item = index[name]
        sha = item["hashes"]["sha256"]
        if not isinstance(sha, str) or re.fullmatch("[a-f0-9]{64}", sha) is None:
            raise ValueError("invalid target hash")
        path = targets / f"{sha}.{name}"
        if (set(item) != {"length", "hashes", "custom"} or set(item["hashes"]) != {"sha256"}
                or path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024**2
                or type(item["length"]) is not int or path.stat().st_size != item["length"]
                or type(item["custom"]["schema_version"]) is not int
                or item["custom"] != dict(bundle_id=f"talos-language-{language}", version=release,
                                          target="portable", schema_version=2)):
            raise ValueError(f"unexpected signed identity for {name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
                raise ValueError("target digest mismatch")
        if release == version and path.read_bytes() != archive.read_bytes():
            raise ValueError("original TBND changed during signing")
        reports[path] = check_archive(root, release, language, path)
        expected.add(path)
    if len(index) != 2 or set(targets.iterdir()) != expected:
        raise ValueError("unexpected signed targets")
    for parent, child in (("snapshot", "targets"), ("timestamp", "snapshot")):
        raw = files[f"1.{child}.json"]
        link = {"version": 1, "length": len(raw), "hashes": {"sha256": hashlib.sha256(raw).hexdigest()}}
        if canonical(roles[parent].get("meta")) != canonical({f"{child}.json": link}):
            raise ValueError(f"{parent} does not match {child} metadata")
    return keys


def check(root, archive=None, signed=None, selected=None, root_sha256=None):
    """Validate all inputs before returning the expected Kit reports in verification order."""
    if selected is not None and selected not in SELECTABLE:
        raise ValueError("unknown language")
    if selected in LOCAL_GUESTS and signed is not None:
        raise ValueError("local guests have no signed repository")
    languages = [selected] if selected else LANGUAGES
    if archive and not selected:
        raise ValueError("select one language for an alternate file")
    if root_sha256 is not None and (not selected or signed is None):
        raise ValueError("a root digest requires --language and --signed")
    providers = {}
    for language in languages:
        version = bundle_version(language)
        folder = root / language
        if (folder.is_symlink() or (folder / "provider.wasm").is_symlink()
                or not (folder / "provider.wasm").is_file()
                or not 0 < (folder / "provider.wasm").stat().st_size <= 16 * 1024**2):
            raise ValueError("expected a bounded regular provider")
        with (folder / "provider.wasm").open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        if digest in providers.values():
            raise ValueError(f"{language}: duplicate provider bytes")
        providers[language] = digest
        if language in LOCAL_GUESTS and {p.name for p in folder.iterdir()} != {
                "manifest.toml", "talos-plugin.toml", "provider.wasm"}:
            raise ValueError(f"{language}: unexpected development directory inventory")
        for filename, section in (("manifest.toml", "bundle"), ("talos-plugin.toml", "plugin")):
            path = folder / filename
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024:
                raise ValueError(f"{path}: expected a bounded regular manifest")
            data = tomllib.loads(path.read_text())
            expected = dict(name=f"talos-language-{language}", version=version,
                            carrier="wasm", artifact="provider.wasm")
            if section == "bundle":
                if (type(data.get("schema_version")) is not int or data["schema_version"] != 1
                        or data[section].get("digest") != digest):
                    raise ValueError(f"{path}: unexpected schema or provider digest")
            if not expected.items() <= data[section].items():
                raise ValueError(f"{path}: unexpected {language} package identity")
            if data["language_provider"] != dict(language=language, artifact="provider.wasm"):
                raise ValueError(f"{path}: unexpected {language} provider")
            if language in LOCAL_GUESTS:
                fields = {section: expected, "language_provider": data["language_provider"]}
                if section == "bundle":
                    fields["schema_version"] = 1
                    expected.update(digest=digest, description=(
                        f"Source-only {language} Tree-sitter provider; requires language ABI v2 host"))
                if data != fields:
                    raise ValueError(f"{path}: unexpected development manifest")
    reports = {}
    signed_reports = {}
    keys = set()
    for language in languages:
        version = bundle_version(language)
        reports[root / language] = f"talos-language-{language} {version} {providers[language]}\n"
        path = archive or root / archive_name(language)
        reports[path] = check_archive(root, version, language, path)
        if signed is not None:
            directory = signed / f"talos-language-{language}"
            role_keys = check_signed(root, version, language, directory, path, root_sha256, signed_reports)
            if keys & role_keys:
                raise ValueError("missing or shared candidate keys")
            keys.update(role_keys)
    if selected is None:
        if set(root.glob("*.tbnd")) != {root / archive_name(lang) for lang in languages}:
            raise ValueError("unexpected language archive inventory")
        if signed is not None and set(signed.iterdir()) != {signed / f"talos-language-{lang}" for lang in languages}:
            raise ValueError("unexpected signed repository inventory")
    return reports | signed_reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="reference directory with the selected packages")
    parser.add_argument("--language", choices=SELECTABLE, help="check only this package")
    parser.add_argument("--archive", type=Path, help="check this TBND file against the reference packages")
    parser.add_argument("--signed", type=Path, help="check the signed output against the same inputs")
    parser.add_argument("--root-sha256", help="compare one test root with the independently recorded build digest")
    args = parser.parse_args()
    try:
        check(args.root, args.archive, args.signed, args.language, args.root_sha256)
    except (ValueError, KeyError, TypeError, OSError, struct.error, zstd.ZstdError) as error:
        sys.exit(f"language set rejected: {error}")
