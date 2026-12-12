"""Check the two schema 1 producer outputs before upload and Kit verification."""
import hashlib
from pathlib import Path
import sys
import tomllib


def check(root):
    workspace = Path(__file__).resolve().parents[1] / "Cargo.toml"
    version = tomllib.loads(workspace.read_text())["workspace"]["package"]["version"]
    seen = set()
    for language in ("rust", "python"):
        folder = root / language
        with (folder / "provider.wasm").open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        if digest in seen:
            raise ValueError(f"{language}: duplicate provider bytes")
        seen.add(digest)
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


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]))
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"language set rejected: {error}")
