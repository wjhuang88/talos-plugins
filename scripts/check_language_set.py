"""Compare the portable ZIP and both schema 1 packages with their producer inputs."""
import argparse
import hashlib
from pathlib import Path
import sys
import tomllib
import zipfile


REPO = Path(__file__).resolve().parents[1]


def check_archive(root, version, providers, archive):
    manifest = dict(schema_version=2,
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
            carrier="wasm", abi=2, target="portable", entry=entry, digest=digest))
    for source in ("LICENSE", "THIRD-PARTY-NOTICES.txt"):
        path = REPO / source
        entry = "assets/" + source.lower()
        expected[entry] = path
        digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
        manifest["assets"].append(dict(entry=entry, digest=digest))
    with zipfile.ZipFile(archive) as bundle:
        if bundle.namelist() != ["manifest.toml", *expected]:
            raise ValueError("unexpected ZIP contents or ordering")
        for item in bundle.infolist():
            if (item.date_time != (1980, 1, 1, 0, 0, 0)
                    or item.compress_type != zipfile.ZIP_DEFLATED
                    or item.external_attr >> 16 != 0o100644):
                raise ValueError(f"{item.filename}: unexpected ZIP entry metadata")
        if bundle.getinfo("manifest.toml").file_size > 1024 * 1024:
            raise ValueError("oversized ZIP manifest")
        actual = tomllib.loads(bundle.read("manifest.toml").decode("utf-8"))
        if (actual != manifest or type(actual["schema_version"]) is not int
                or type(actual["bundle"]["host_protocol_min"]) is not int
                or type(actual["bundle"]["host_protocol_max"]) is not int
                or any(type(c["abi"]) is not int for c in actual["components"])):
            raise ValueError("unexpected ZIP manifest or entry digest")
        for entry, source in expected.items():
            if (bundle.getinfo(entry).file_size != source.stat().st_size
                    or bundle.read(entry) != source.read_bytes()):
                raise ValueError(f"{entry}: ZIP payload differs from producer input")
    with archive.open("rb") as stream:
        print(f"{hashlib.file_digest(stream, 'sha256').hexdigest()}  {archive.name}")


def check(root, archive=None):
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
                if data.get("schema_version") != 1 or data[section].get("digest") != digest:
                    raise ValueError(f"{path}: unexpected schema or provider digest")
            if not expected.items() <= data[section].items():
                raise ValueError(f"{path}: unexpected {language} package identity")
            if data["language_provider"] != dict(language=language, artifact="provider.wasm"):
                raise ValueError(f"{path}: unexpected {language} provider")
    check_archive(root, version, providers, archive or root / "talos-languages-portable.zip")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="reference directory containing rust and python")
    parser.add_argument("--archive", type=Path, help="check this ZIP against the reference packages")
    args = parser.parse_args()
    try:
        check(args.root, args.archive)
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as error:
        sys.exit(f"language set rejected: {error}")
