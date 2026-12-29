"""Exercise inert Computer fixtures with the matching pinned Talos CLI in CI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import time
import zipfile

from test_computer_fixture import PLUGIN, TARGETS
from verify_published_kit import download

PINS = Path(__file__).resolve().parents[1] / ".github/computer-hosts.json"
VERSIONS = ("0.1.0", "0.1.1")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_file(path, size, expected):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != size
            or digest(path) != expected):
        raise ValueError(f"unexpected size or digest for {path.name}")


def unpack(archive, pin, folder):
    """Accept only the single release binary. Never extract paths from an archive."""
    check_file(archive, pin["archive_bytes"], pin["archive_sha256"])
    name = pin["binary"]
    size = pin["bytes"]
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as source:
            item, = source.infolist()
            if (name != "talos.exe" or item.filename != name or item.file_size != size
                    or stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError("unexpected Windows release entry")
            data = source.read(item)
    else:
        with tarfile.open(archive, "r:gz") as source:
            item, = source.getmembers()
            if name != "talos" or item.name != name or not item.isfile() or item.size != size:
                raise ValueError("unexpected Unix release entry")
            with source.extractfile(item) as stream:
                data = stream.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != pin["sha256"]:
        raise ValueError("unexpected published CLI bytes")
    cli = folder / name
    with cli.open("xb") as stream:
        stream.write(data)
    check_file(cli, size, pin["sha256"])
    cli.chmod(0o700)
    return cli


def build_record(target, row, source, run, attempt):
    revision, build, retry, triple, helper, length, original, count = row.split(" ")
    if ([revision, build, retry, triple] != [source, run, attempt, target]
            or not re.fullmatch("[0-9a-f]{40}", revision)
            or not all(re.fullmatch("[1-9][0-9]*", n) for n in (build, retry, length, count))
            or not all(re.fullmatch("[0-9a-f]{64}", h) for h in (helper, original))):
        raise ValueError("wrong Computer build record")
    return original, int(count)


def exercise(cli, source, work, target, root_pin, original):
    profile = work / "profile"
    profile.mkdir(mode=0o700)
    store = profile / "store"
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(HOME=str(profile), USERPROFILE=str(profile), PATH="", TEMP=str(profile),
               TMP=str(profile), TMPDIR=str(profile), APPDATA=str(profile), LOCALAPPDATA=str(profile))

    def run(operation, *args, reject=False):
        result = subprocess.run([cli, "bundle", operation, *args, "--root", store], cwd=profile,
                                env=env, timeout=45, capture_output=True, encoding="utf-8")
        if result.returncode != int(reject):
            raise ValueError(f"unexpected {operation} exit {result.returncode}: {result.stderr[:240]}")
        return result.stdout

    def report(*args):
        return json.loads(run(*args))

    common = [PLUGIN, "--native", "--source", source, "--root-sha256", root_pin]
    first, upgrade = VERSIONS
    initial = [*common, "--version", first]
    run("verify", *common[:-1], "0" * 64, "--version", first, reject=True)
    # Use a fresh private copy for the corrupted file. Leave the CI download intact.
    changed = work / "changed"
    (changed / "metadata").mkdir(parents=True)
    for role in ("1.root", "1.targets", "1.snapshot", "timestamp"):
        name = role + ".json"
        (changed / "metadata" / name).write_bytes((source / "metadata" / name).read_bytes())
    (changed / "targets").mkdir()
    archive = source / "targets" / f"{original}.{PLUGIN}-{first}-{target}.tbnd"
    data = archive.read_bytes()
    sample = changed / "targets" / archive.name
    sample.write_bytes(data)
    control = [PLUGIN, "--native", "--source", changed, "--root-sha256", root_pin,
               "--version", first]
    run("verify", *control)
    sample.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    run("verify", *control, reject=True)
    verified = report("verify", *initial)
    if not verified["archive_verified"] or store.exists():
        raise ValueError("expected a read-only check of the original archive")

    for op, version in (("install", first), ("install", upgrade), ("rollback", first)):
        args = common if op == "rollback" else [*common, "--version", version]
        offer = report(op, *args)
        preview = offer["preview"]
        approval = hashlib.sha256(json.dumps(preview, sort_keys=True, ensure_ascii=False,
                                             separators=(",", ":")).encode()).hexdigest()
        if (approval != offer["approval_sha256"] or preview["blocked"] is not None
                or preview["initial_root_sha256"] != root_pin or preview["bundle_id"] != PLUGIN):
            raise ValueError("unexpected Computer preview")
        release = preview["proposed_selection"]["current"]["release"]
        sha = release["hashes"]["sha256"]
        if (release["custom"]["target"] != target or release["custom"]["version"] != version
                or not re.fullmatch("[0-9a-f]{64}", sha) or version == first and sha != original):
            raise ValueError("unexpected Computer version, target or digest")
        check_file(source / "targets" / f"{sha}.{PLUGIN}-{version}-{target}.tbnd", release["length"], sha)
        run(op, *args, "--approve", approval)
        state = report("status", PLUGIN)
        if state["selection"]["current"]["release"] != release or state["eligibility"] != "eligible":
            raise ValueError("stored release differs from preview")
        folder = store / PLUGIN / "versions" / version
        if sorted(p.name for p in folder.iterdir()) != ["bundle.tbnd", "receipt.json"]:
            raise ValueError("unexpected materialized file")
        check_file(folder / "bundle.tbnd", release["length"], sha)
        listing = report("list")
        row, = (item for item in listing["rows"] if item["bundle_id"] == PLUGIN)
        if (listing["issues"] or row["carrier"] != "helper" or row["eligible"] is not False
                or row["evidence"] != "verified" or row["version"] != version):
            raise ValueError("expected the selected Computer version to stay inactive")
        print(f"Checked inactive {target} {op} {version} SHA-256 {sha}", flush=True)


def remove_windows_cli(work):
    """A finished CLI can briefly leave its private image locked on Windows."""
    cli = work / "talos.exe"
    for delay in (0.025, 0.05, 0.1, 0.2, 0.4, 0.8):
        try:
            cli.unlink()
            return
        except PermissionError as error:
            if getattr(error, "winerror", None) != 32:
                raise
            time.sleep(delay)
    cli.unlink()


def verify(target, signed, root_pin, row, source, run, attempt, *, archive_dir=None):
    records = json.loads(PINS.read_text(encoding="utf-8"))
    if not re.fullmatch("[0-9a-f]{40}", records["source_commit"]):
        raise ValueError("invalid release commit")
    if set(records["targets"]) != set(TARGETS):
        raise ValueError("expected all five Talos CLI pins")
    pin = records["targets"][target]
    digest_0, length = build_record(target, row, source, run, attempt)
    if not re.fullmatch("[0-9a-f]{64}", root_pin):
        raise ValueError("missing root pin")
    repository = signed.resolve(strict=True)
    root = repository / "metadata/1.root.json"
    if digest(root) != root_pin:
        raise ValueError("Computer signing root mismatch")
    check_file(repository / "targets" / f"{digest_0}.{PLUGIN}-0.1.0-{target}.tbnd", length, digest_0)

    with TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        if archive_dir is None:
            download(work, pin["archive"], records["version"], pin["archive_bytes"])
            archive_dir = work
        cli = unpack(archive_dir / pin["archive"], pin, work)
        print(f"Talos {records['version']} {records['source_commit']} {target} SHA-256 {pin['sha256']}")
        print(f"Producer {source} run {run} attempt {attempt} root SHA-256 {root_pin}")
        try:
            exercise(cli, repository, work, target, root_pin, digest_0)
        finally:
            if os.name == "nt" and cli == work / "talos.exe":
                remove_windows_cli(work)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=sorted(TARGETS))
    parser.add_argument("signed", type=Path)
    parser.add_argument("--archive-dir", type=Path)
    options = parser.parse_args()
    verify(options.target, options.signed, os.environ["ROOT_PIN"], os.environ["BUILD_RECORD"],
           os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"],
           archive_dir=options.archive_dir)
