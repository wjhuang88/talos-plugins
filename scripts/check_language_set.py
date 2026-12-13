"""Compare the portable TBND and both schema 1 packages with their producer inputs."""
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


def check_archive(root, version, providers, archive):
    manifest = dict(schema_version=3,
                    bundle=dict(id="talos-languages", version=version,
                                host_protocol_min=1, host_protocol_max=1),
                    components=[], assets=[])
    expected = {}
    for language, digest in providers.items():
        plugin = f"talos-language-{language}"
        entry = f"plugins/{plugin}/provider.wasm"
        expected[entry] = root / language / "provider.wasm"
        manifest["components"].append(dict(
            id=plugin, capability=f"language.{language}", capability_version="1.0.0",
            carrier="wasm", abi=2, target="portable", entry=entry,
            size=expected[entry].stat().st_size, digest=digest))
    for source in ("LICENSE", "THIRD-PARTY-NOTICES.txt"):
        path = REPO / source
        entry = "assets/" + source.lower()
        expected[entry] = path
        digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        manifest["assets"].append(dict(entry=entry, size=path.stat().st_size, digest=digest))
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
    size = sum(path.stat().st_size for path in expected.values())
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
        end = offset + source.stat().st_size
        if plain[offset:end] != source.read_bytes():
            raise ValueError(f"{entry}: TBND payload differs from producer input")
        offset = end
    print(f"{hashlib.sha256(wire).hexdigest()}  {archive.name}")


def check_signed(root, version, providers, directory, archive):
    """Independently check the public inventory and the two producer inputs."""
    metadata = directory / "metadata"
    targets = directory / "targets"
    names = {"1.root.json", "1.targets.json", "1.snapshot.json", "timestamp.json"}
    if (set(directory.iterdir()) != {metadata, targets}
            or set(metadata.iterdir()) != {metadata / name for name in names}
            or any(p.is_symlink() for p in [directory, metadata, targets, *metadata.iterdir()])):
        raise ValueError("unexpected signed candidate inventory")
    raw = (metadata / "1.targets.json").read_bytes()
    envelope = json.loads(raw)
    if json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode() != raw:
        raise ValueError("non-canonical targets metadata")
    index = envelope["signed"]["targets"]
    prefix, patch = version.rsplit(".", 1)
    expected = set()
    for release in (version, f"{prefix}.{int(patch) + 1}"):
        name = f"talos-languages-{release}-portable.tbnd"
        item = index[name]
        sha = item["hashes"]["sha256"]
        if not isinstance(sha, str) or re.fullmatch("[a-f0-9]{64}", sha) is None:
            raise ValueError("invalid target hash")
        path = targets / f"{sha}.{name}"
        if (set(item) != {"length", "hashes", "custom"} or set(item["hashes"]) != {"sha256"}
                or path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024**2
                or type(item["length"]) is not int or path.stat().st_size != item["length"]
                or type(item["custom"]["schema_version"]) is not int
                or item["custom"] != dict(bundle_id="talos-languages", version=release,
                                          target="portable", schema_version=2)):
            raise ValueError(f"unexpected signed identity for {name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
                raise ValueError("target digest mismatch")
        if release == version and path.read_bytes() != archive.read_bytes():
            raise ValueError("original TBND changed during signing")
        check_archive(root, release, providers, path)
        expected.add(path)
    if len(index) != 2 or set(targets.iterdir()) != expected:
        raise ValueError("unexpected signed targets")


def check(root, archive=None, signed=None):
    workspace = REPO / "Cargo.toml"
    version = tomllib.loads(workspace.read_text())["workspace"]["package"]["version"]
    providers = {}
    for language in ("rust", "python"):
        folder = root / language
        with (folder / "provider.wasm").open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        if digest in providers.values():
            raise ValueError(f"{language}: duplicate provider bytes")
        providers[language] = digest
        for filename, section in (("manifest.toml", "bundle"), ("talos-plugin.toml", "plugin")):
            path = folder / filename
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
    archive = archive or root / "talos-languages-portable.tbnd"
    check_archive(root, version, providers, archive)
    if signed is not None:
        check_signed(root, version, providers, signed, archive)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="reference directory containing rust and python")
    parser.add_argument("--archive", type=Path, help="check this TBND file against the reference packages")
    parser.add_argument("--signed", type=Path, help="check the signed output against the same inputs")
    args = parser.parse_args()
    try:
        check(args.root, args.archive, args.signed)
    except (ValueError, KeyError, TypeError, OSError, struct.error, zstd.ZstdError) as error:
        sys.exit(f"language set rejected: {error}")
