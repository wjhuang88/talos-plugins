"""List only the complete language candidate set accepted for CI upload."""
import hashlib
from pathlib import Path

from check_language_set import LANGUAGES, archive_name, check


def upload_files(root, signed):
    if root.is_symlink() or signed.is_symlink():
        raise ValueError("linked upload directory")
    packages = {root / lang for lang in LANGUAGES}
    archives = {root / archive_name(lang) for lang in LANGUAGES}
    if set(root.iterdir()) != packages | archives:
        raise ValueError("unexpected development upload inventory")
    files = list(archives)
    for folder in packages:
        entries = {folder / name for name in ("manifest.toml", "talos-plugin.toml", "provider.wasm")}
        if (folder.is_symlink() or set(folder.iterdir()) != entries
                or any(p.is_symlink() or not p.is_file() for p in entries)):
            raise ValueError("unexpected development package inventory")
        files.extend(entries)
    check(root, signed=signed)
    files.extend(signed.glob("*/metadata/*.json"))
    files.extend(signed.glob("*/targets/*.tbnd"))
    if len(files) != 20:
        raise ValueError("incomplete language upload")
    return sorted(files)


def write_record(root, signed, destination):
    paths = upload_files(root, signed)
    with destination.open("x", encoding="utf-8") as record:
        for path in paths:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            print(f"{digest}  {path}", file=record)
            print(f"{path.stat().st_size} bytes  {path}", file=record)


if __name__ == "__main__":
    write_record(Path("target/bundles"), Path("target/signed"), Path("target/language-files.txt"))
