"""Regression checks using the two actual wasm32 build outputs."""
from compression import zstd
from contextlib import chdir
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import struct
import tomllib
from unittest.mock import patch

from check_language_set import LANGUAGES, REPO, archive_name, bundle_version, candidate_versions, check, check_contents
from record_language_files import write_record
import verify_language_bundles as wrapper


def check_build_flags(temp):
    # Exercise the real Cargo resolver without rebuilding the language dependencies.
    project = temp / "flag-probe"
    (project / "src").mkdir(parents=True)
    (project / ".cargo").mkdir()
    shutil.copyfile(REPO / "rust-toolchain.toml", project / "rust-toolchain.toml")
    (project / "Cargo.toml").write_text(
        '[workspace]\n[package]\nname="talos-language-rust"\nversion="0.0.0"\nedition="2024"\n')
    (project / "src/lib.rs").write_text(
        '#[cfg(all(target_arch="wasm32", producer_probe))]\ncompile_error!("guest flag received");\n')
    env = os.environ.copy()
    for key in ("CARGO_ENCODED_RUSTFLAGS", "RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS",
                "CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS"):
        env.pop(key, None)
    env.update(CARGO_HOME=str(project / "cargo home"), CARGO_TARGET_DIR=str(project / "target"),
               CARGO_TERM_COLOR="never")
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=project, env=env, check=True)
    flag = "--cfg=producer_probe"
    cases = {
        "CARGO_BUILD_RUSTFLAGS": flag,
        "RUSTFLAGS": f"  -Cdebuginfo=0   {flag}  ",
        "CARGO_ENCODED_RUSTFLAGS": f"-Cdebuginfo=0\x1f{flag}",
        "CARGO_TARGET_WASM32_UNKNOWN_UNKNOWN_RUSTFLAGS": flag,
        "config": flag,
    }
    for key, value in cases.items():
        if key == "config":
            (project / ".cargo/config.toml").write_text(f'[build]\nrustflags=["{value}"]\n')
        result = subprocess.run(
            [REPO / "scripts/build-language-guests.sh", "out"], cwd=project,
            env=env if key == "config" else env | {key: value}, text=True, capture_output=True)
        if result.returncode == 0 or "error: guest flag received" not in result.stderr:
            raise ValueError(f"guest did not receive {key}: {result.stderr}")


def check_upload_record(root, signed, temp):
    from hashlib import sha256

    development = temp / "development"
    shutil.copytree(root, development)
    record = temp / "checked.txt"
    write_record(development, signed, record)
    expected = []
    paths = (p for directory in (development, signed) for p in directory.rglob("*") if p.is_file())
    for path in sorted(paths):
        data = path.read_bytes()
        expected.extend([f"{sha256(data).hexdigest()}  {path}", f"{len(data)} bytes  {path}"])
    if len(expected) != 40 or record.read_text(encoding="utf-8").splitlines() != expected:
        raise ValueError("incorrect upload record")

    def reject():
        output = temp / "rejected.txt"
        try:
            write_record(development, signed, output)
        except (ValueError, OSError):
            if output.exists():
                raise ValueError("recorded an invalid upload")
            return
        raise ValueError("accepted a changed upload inventory")

    for extra in (development / "extra", development / "python/.extra", signed / "extra"):
        extra.write_text("unexpected")
        reject()
        extra.unlink()
    rust = signed / "talos-language-rust/metadata"
    python = signed / "talos-language-python/metadata"
    for name in ("1.root.json", "1.targets.json", "1.snapshot.json", "timestamp.json"):
        path = rust / name
        original = path.read_bytes()
        path.write_bytes((python / name).read_bytes())
        reject()
        try:
            check(development, signed=signed, selected="rust")
        except ValueError:
            pass
        else:
            raise ValueError(f"accepted mixed {name} for Rust alone")
        path.write_bytes(original)
    for name in ("1.snapshot.json", "timestamp.json"):
        path = rust / name
        original = path.read_bytes()
        path.unlink()
        reject()
        for field, value in (("length", 1), ("version", True), ("hashes", {"sha256": "0" * 64})):
            envelope = json.loads(original)
            link, = envelope["signed"]["meta"].values()
            link[field] = value
            path.write_bytes(json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode())
            reject()
        path.write_bytes(original)
    manifest = development / "rust/manifest.toml"
    manifest.unlink()
    reject()
    try:
        manifest.symlink_to(root / "rust/manifest.toml")
    except OSError as error:
        if getattr(error, "winerror", None) != 1314:
            raise
    else:
        reject()


def check_downloads(root, signed, temp):
    staging = temp / "checked files"
    full = staging / "target"
    shutil.copytree(root, full / "bundles")
    shutil.copytree(signed, full / "signed")
    record = staging / "record.txt"
    with chdir(staging):
        write_record(Path("target/bundles"), Path("target/signed"), record)

    def run(directory, *args, count=None, reject="", fault="exit"):
        result = subprocess.run(
            [sys.executable, "-B", REPO / "scripts/verify_language_downloads.py", record, directory, *args],
            cwd=staging, text=True, capture_output=True,
            env=os.environ | {"CALLS": str(log), "REJECT": str(reject), "FAULT": fault})
        if count is None:
            if result.returncode == 0 or "Traceback" in result.stderr or result.stdout:
                raise ValueError(f"expected download rejection: {result}")
        elif result.returncode or f"{count} files" not in result.stdout:
            raise ValueError(f"failed download verification: {result}")
        elif ("--kit" in args) != ("Both Test Kit reports match." in result.stdout):
            raise ValueError(f"unexpected Kit result: {result}")

    # Reuse the recording Kit from check_kit_inputs. No development directory is passed.
    log = staging / "calls"
    kit = temp / "test kit"
    pin = ["--kit", kit, "1.2.3", hashlib.sha256(kit.read_bytes()).hexdigest()]
    run(full, "--github-assets")
    run(full, *pin)
    run(full, count=20)
    for language, other in (LANGUAGES, LANGUAGES[::-1]):
        single = staging / language
        shutil.copytree(full / "signed" / f"talos-language-{language}", single)
        run(single, "--language", language, count=6)
        run(single, "--language", other)
        run(single)
        run(full, "--language", language)
        run(single, "--language", other, "--language", language)
        _, upgrade = candidate_versions(bundle_version(language))
        flat = staging / f"bundle-talos-language-{language}-v{upgrade}"
        flat.mkdir()
        for asset in single.glob("*/*"):
            shutil.copyfile(asset, flat / asset.name)
        args = ["--language", language]
        run(flat, *args)
        run(flat, "--github-assets", "--language", other)
        run(flat, *args, "--github-assets", count=6)
        for path, flags in ((single, []), (flat, ["--github-assets"])):
            files = sorted(path.rglob("*.tbnd"))
            log.write_text("")
            run(path, *args, *flags, *pin, count=6)
            if sorted(log.read_text().splitlines()) != list(map(str, files)):
                raise ValueError("Kit must check exactly the two downloaded targets")
            for target in files:
                run(path, *args, *flags, *pin, reject=target, fault="1 4")
            run(path, *args, *flags, *pin, reject=files[0])
        log.with_suffix(".version").unlink()
        run(flat, *args, "--github-assets", *pin, *pin)
        run(flat, *args, "--github-assets", *pin[:-1], "0" * 64)
        (flat / "timestamp.json").unlink()
        run(flat, *args, "--github-assets", *pin)
        if log.with_suffix(".version").exists():
            raise ValueError("Kit ran before inventory and digest validation")
    run(full, "--language", "go")

    original = record.read_text()
    lines = original.splitlines(keepends=True)
    path = lines[0].split("  ")[1].strip()
    archive = next(line for line in lines if "  target/bundles/talos-language-" in line and " bytes" not in line)
    for malformed in (original[:-2], original + lines[0], "".join(lines[2:]),
                      original.replace(archive[:64], "0" * 64, 1),
                      "".join(lines[2:] + lines[2:4]), "x" * 65537,
                      original.replace(path, "target/../record.txt"),
                      original.replace(path, "target/bundles/unknown", 1),
                      original.replace(lines[0][:64], "F" * 64),
                      original.replace(lines[1].split()[0] + " bytes", "0 bytes"),
                      original.replace(lines[-2][:64] + ".", "0" * 64 + ".")):
        record.write_text(malformed)
        run(staging / "rust", "--language", "rust")
    record.write_bytes(original.replace("\n", "\r\n").encode())
    run(full, count=20)
    record.write_text(original)

    single = staging / "rust"
    args = ["--language", "rust"]
    extra = single / ".extra"
    extra.mkdir()
    run(single, *args)
    extra.rmdir()
    for path in (single / "metadata/1.root.json", next((single / "targets").iterdir()),
                 full / "bundles/python/provider.wasm"):
        case = (single, *args) if single in path.parents else (full,)
        data = path.read_bytes()
        path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
        run(*case)
        path.write_bytes(data[:-1])
        run(*case)
        path.unlink()
        run(*case)
        path.write_bytes(data)
    linked = staging / "linked"
    linked.hardlink_to(single / "metadata/timestamp.json")
    run(single, *args)
    linked.unlink()
    for path in (single / "metadata/timestamp.json", single / "targets", single, record):
        moved = path.rename(staging / "saved")
        try:
            path.symlink_to(moved, target_is_directory=moved.is_dir())
            run(single, *args)
            path.unlink()
        except OSError as error:
            if getattr(error, "winerror", None) != 1314:
                raise
        moved.rename(path)
    run(single, *args, count=6)


def check_notices():
    required = set()
    grammars = {f"arborium-{language}" for language in LANGUAGES}
    for language in LANGUAGES:
        # Match the separate Cargo builds. A combined tree unifies grammar features.
        output = subprocess.check_output([
            "cargo", "tree", "--locked", "--target", "wasm32-unknown-unknown",
            "-p", f"talos-language-{language}", "--color", "never",
            "--prefix", "none", "--no-dedupe", "-e", "normal,no-proc-macro",
        ], text=True, cwd=REPO)
        dependencies = {line for line in output.splitlines()
                        if line and not line.startswith("talos-language-")}
        selected = grammars & {line.split()[0] for line in dependencies}
        if selected != {f"arborium-{language}"}:
            raise ValueError(f"{language}: unexpected grammar selection {sorted(selected)}")
        required.update(dependencies)
    notices = (REPO / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    listed = {line.strip() for line in notices.split("\nSources\n")[0].splitlines()
              if line.startswith("  ")}
    if required != listed:
        raise ValueError(f"review guest notice changes: {sorted(required ^ listed)}")


def package(language, guest, output, failure=None):
    result = subprocess.run(
        ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--",
         "archive", language, guest, output], cwd=REPO, text=True, capture_output=True)
    if failure is None:
        result.check_returncode()
    elif result.returncode == 0 or failure not in result.stderr:
        raise ValueError(f"expected {failure}, got {result}")


def check_author(root, temp, language):
    work = temp / f"author {language}"
    work.mkdir()
    guest = root / language / "provider.wasm"
    license_path, notices = work / "license", work / "notices"
    license_path.write_bytes((REPO / "LICENSE").read_bytes() + b"\r\n")
    notices.write_bytes(b"Example build\n" + (REPO / "THIRD-PARTY-NOTICES.txt").read_bytes())
    plugin = f"example-{language}"
    version = "1.2.3"
    output = work / "example.tbnd"
    command = ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--",
               "author-archive", plugin, language, version, guest, license_path, notices]
    subprocess.run([*command, output], cwd=REPO, check=True)
    check_contents(output, plugin, version, language, guest, license_path, notices)
    wrong = work / "example.zip"
    result = subprocess.run([*command, wrong], cwd=REPO, capture_output=True)
    if result.returncode != 1 or wrong.exists() or result.stdout:
        raise ValueError("accepted a non-TBND author destination")


def check_one(root, temp, language, other):
    temp.mkdir()
    single = temp / "single language"
    subprocess.run([REPO / "scripts/build-language-guests.sh", single, "--language", language],
                   cwd=REPO, check=True)
    if set(single.iterdir()) != {single / language, single / archive_name(language)}:
        raise ValueError(f"unexpected output for {language} alone")
    check(single, selected=language)
    if (single / archive_name(language)).read_bytes() != (root / archive_name(language)).read_bytes():
        raise ValueError(f"single-language build changed the {language} archive")
    path = temp / archive_name(language)
    guest = root / language / "provider.wasm"
    cargo_home = Path(os.environ.get("CARGO_HOME") or Path.home() / ".cargo")
    module = guest.read_bytes()
    for home in {cargo_home.absolute(), cargo_home.resolve()}:
        if os.fsencode(home / "registry" / "src") in module:
            raise ValueError(f"{language}: embedded local Cargo registry path")
    # Add a valid custom section with an empty name and a local registry path.
    payload = b"\0" + os.fsencode(cargo_home.absolute() / "registry" / "src")
    size = len(payload)
    section = bytearray([0])
    while size >= 128:
        section.append(128 | (size & 127))
        size >>= 7
    section.append(size)
    leaked = temp / "leaked.wasm"
    leaked.write_bytes(module + section + payload)
    package(language, leaked, path, "embedded local Cargo registry path")
    retired = temp / "legacy.zip"
    package(language, guest, retired, ".tbnd")
    if retired.exists():
        raise ValueError("created a retired ZIP output")
    package("unknown", guest, path, "unknown language package")
    package(language, REPO / "LICENSE", path, f"{language}:")
    if path.exists():
        raise ValueError("rejected package created an output")
    package(language, guest, path)
    original = root / path.name
    if original.read_bytes() != path.read_bytes():
        raise ValueError("archive bytes differ for identical inputs")
    shutil.copytree(root / language, temp / language)
    check(temp, selected=language)
    swapped = temp / "swapped.tbnd"
    package(language, root / other / "provider.wasm", swapped)
    result = subprocess.run(
        [sys.executable, REPO / "scripts/check_language_set.py", temp,
         "--language", language, "--archive", swapped], text=True, capture_output=True)
    if result.returncode == 0 or "unexpected TBND manifest" not in result.stderr:
        raise ValueError(f"expected rejection of swapped TBND provider: {result}")
    path.write_bytes(b"preserve")
    package(language, guest, path, "AlreadyExists")
    if path.read_bytes() != b"preserve":
        raise ValueError("packager overwrote existing archive")

    def reject(label, wire, output=path):
        output.write_bytes(wire)
        try:
            check(temp, output, selected=language)
        except (ValueError, zstd.ZstdError):
            return
        raise ValueError(f"producer verification accepted {label}")

    wire = original.read_bytes()
    _, _, m, p = struct.unpack_from("<4sIII", wire)
    text = wire[16:16 + m]
    frame = wire[16 + m:]
    payload = zstd.decompress(frame)

    def encode(manifest=text, data=frame):
        return struct.pack("<4sIII", b"TBND", 1, len(manifest), len(data)) + manifest + data

    reject("retired extension", wire, retired)
    reject("renamed ZIP", b"PK\x03\x04" + bytes(32))
    reject("naked frame", frame)
    for offset in [0, 4, 8, 12, 16, 16 + m, 16 + m + 4]:
        changed = bytearray(wire)
        changed[offset] ^= 1
        reject(f"changed byte {offset}", changed)
    reject("truncation", wire[:-1])
    reject("oversize", struct.pack("<4sIII", b"TBND", 1, 2**32-1, p) + text + frame)
    # Re-encode the frame header with a valid but excessive window.
    window = frame[:4] + bytes([frame[4] & ~0x20, 105]) + frame[5 if frame[4] & 0x20 else 6:]
    if zstd.decompress(window) != payload:
        raise ValueError("invalid window fixture")
    reject("window above 8 MiB", encode(data=window))
    reject("trailing junk", encode(data=frame + b"x"))
    reject("second frame", encode(data=frame + frame))
    reject("wrong language", encode(manifest=text.replace(f"language.{language}".encode(),
                                                         f"language.{other}".encode())))
    component = text[text.index(b"[[components]]"):text.index(b"[[assets]]")]
    reject("extra provider", encode(manifest=text + component))
    reject("missing notices", encode(manifest=text[:text.rindex(b"[[assets]]")]))
    reject("old schema", encode(manifest=text.replace(b"schema_version = 3", b"schema_version = 2")))
    reject("repeated key", encode(manifest=b"schema_version = 3\n" + text))
    reject("wrong length", encode(data=zstd.compress(payload[:-1])))
    reject("extra byte", encode(data=zstd.compress(payload + b"x")))
    manifest = tomllib.loads(text.decode())
    cursor = 0
    for item in sorted(manifest["components"] + manifest["assets"], key=lambda row: row["entry"]):
        altered = bytearray(payload)
        altered[cursor] ^= 1
        reject(item["entry"], encode(data=zstd.compress(altered)))
        cursor += item["size"]

    build = Path(os.environ.get("CARGO_TARGET_DIR", "target")).resolve() / "wasm32-unknown-unknown/release"
    command = ["cargo", "run", "--quiet", "--locked", "-p", "talos-plugin-package", "--"]
    bad = temp / "rejected"
    path.write_bytes(swapped.read_bytes())
    shutil.copyfile(root / other / "provider.wasm", temp / language / "provider.wasm")
    result = subprocess.run(command + ["sign-candidate", language, temp, build, bad], cwd=REPO, capture_output=True)
    if result.returncode == 0 or bad.exists():
        raise ValueError("signed a relabeled build")
    shutil.copyfile(guest, temp / language / "provider.wasm")
    path.write_bytes(wire)
    signed = temp / "signed"
    signed.mkdir()
    repo = signed / f"talos-language-{language}"
    subprocess.run(command + ["sign-candidate", language, temp, build, repo], cwd=REPO, check=True)
    check(temp, signed=signed, selected=language)
    try:
        check(temp, signed=signed, selected=language, root_sha256="0"*64)
    except ValueError as error:
        if "unexpected root digest" not in str(error):
            raise
    else:
        raise ValueError("accepted a wrong root digest")
    index = repo / "metadata/1.targets.json"
    original_index = index.read_bytes()
    for field, replacement in (("schema_version", 1), ("target", "other"), ("version", "0.1.0"),
                               ("bundle_id", "other"), ("extra", True)):
        metadata = json.loads(original_index)
        targets = metadata["signed"]["targets"]
        targets[sorted(targets)[-1]]["custom"][field] = replacement
        index.write_text(json.dumps(metadata, sort_keys=True, separators=(",", ":")))
        try:
            check(temp, signed=signed, selected=language)
        except ValueError as error:
            if "unexpected signed identity" in str(error):
                continue
            raise
        raise ValueError(f"accepted changed signed target {field}")
    index.write_bytes(original_index)


def check_kit_limits():
    # Exercise both pipe EOF and process exit with a real child and short test deadline.
    prefix = "import os,time; os.write(1, b'abc'); "
    command = [sys.executable, "-c"]
    wrapper.require_output(command + [prefix + "os.write(1, b'd')"], "abcd", "wrong report")
    with patch.object(wrapper, "KIT_TIMEOUT", 1):
        for action, reason in (
            ("", "timed out"),
            ("os.close(1); ", "timed out"),
            ("os.write(1, b'x'); ", "wrong report"),
        ):
            try:
                wrapper.require_output(command + [prefix + action + "time.sleep(5)", "test.tbnd"],
                                       "abc", "wrong report")
            except ValueError as error:
                if reason not in str(error) or (not action and "test.tbnd" not in str(error)):
                    raise
            else:
                raise ValueError(f"accepted stalled or oversized Test Kit output: {action}")


def check_kit_inputs(root, signed, temp):
    # Simulate the Kit from the actual manifests, independently of the producer checker.
    kit = temp / "test kit"
    kit.write_text(r"""#!/usr/bin/env python3
import hashlib, os, sys, tomllib
from pathlib import Path

if sys.argv[1:] == ["--version"]:
    Path(os.environ["CALLS"]).with_suffix(".version").write_text(sys.argv[0])
    print("talos-plugin-testkit 1.2.3")
    sys.exit(0)
if len(sys.argv) != 3 or sys.argv[1] != "verify":
    sys.exit(2)
path = Path(sys.argv[2]).resolve()
with open(os.environ["CALLS"], "a") as log:
    print(path, file=log)
if path.is_dir():
    bundle = tomllib.loads((path / "manifest.toml").read_text())["bundle"]
    lines = [f"{bundle['name']} {bundle['version']} {bundle['digest']}"]
else:
    wire = path.read_bytes()
    manifest = tomllib.loads(wire[16:16 + int.from_bytes(wire[8:12], 'little')].decode())
    bundle = manifest["bundle"]
    component, = manifest["components"]
    lines = [f"{bundle['id']} {bundle['version']} sha256:{hashlib.sha256(wire).hexdigest()}",
             f"{component['id']} {component['capability']} ABI {component['abi']} {component['digest']}"]
if str(path) == os.environ["REJECT"]:
    fault = os.environ["FAULT"]
    if fault == "exit":
        print(*lines, sep="\n")
        sys.exit(1)
    if fault == "empty":
        sys.exit(0)
    if fault == "missing":
        lines.pop()
    elif fault == "extra":
        lines.append("")
    else:
        row, field = map(int, fault.split())
        fields = lines[row].split()
        fields[field] = "wrong"
        lines[row] = " ".join(fields)
print(*lines, sep="\n")
""")
    log = temp / "calls"
    command = [REPO / "scripts/verify-language-bundles.sh", kit, "1.2.3",
               hashlib.sha256(kit.read_bytes()).hexdigest()]
    expected = [REPO / "examples/plain-text"]
    for language in LANGUAGES:
        expected.extend([root / language, root / archive_name(language)])
    signed = signed.resolve()
    targets = sorted(signed.glob("*/targets/*.tbnd"))
    if len(targets) != 4:
        raise ValueError("expected two signed targets per language")

    def verify(extra, files, reject="", *, fault="exit", incomplete=False, bundles=root):
        log.write_text("")
        result = subprocess.run(command + [bundles] + extra, capture_output=True, text=True,
                                env=os.environ | {"CALLS": str(log), "REJECT": str(reject), "FAULT": fault})
        if (result.returncode != 0) != bool(reject or incomplete):
            raise ValueError(f"unexpected Kit wrapper result: {result}")
        actual = [Path(line).resolve() for line in log.read_text().splitlines()]
        if reject:
            if fault != "exit" and f"Test Kit report mismatch for {reject}" not in result.stderr:
                raise ValueError(f"expected report rejection at {reject}: {result.stderr}")
            if not actual or actual[-1] != reject:
                raise ValueError(f"Kit did not stop at {reject}: {actual}")
        elif sorted(actual) != sorted(files):
            raise ValueError(f"unexpected Kit inputs: {actual}")

    checked_kit = log.with_suffix(".version")
    for version, pin, message in (("1.2.3", "0"*64, "SHA-256"), ("1.2.4", command[3], "version")):
        result = subprocess.run(command[:2] + [version, pin, root], capture_output=True, text=True,
                                env=os.environ | {"CALLS": str(log)})
        if (not result.returncode or f"Test Kit {message} mismatch" not in result.stderr
                or log.exists() or checked_kit.exists() != (message == "version")):
            raise ValueError(f"unexpected pin check: {result}")
    if Path(checked_kit.read_text()).resolve() == kit.resolve():
        raise ValueError("ran the supplied executable directly")

    verify([], expected)
    verify([signed], expected + targets)
    verify([], [], expected[0], fault="empty")
    for field in range(3):
        verify([], [], expected[1], fault=f"0 {field}")
    for fault in ("missing", "extra", "0 0", "0 1", "0 2", "1 0", "1 1", "1 3", "1 4"):
        verify([], [], expected[2], fault=fault)
    for target in targets:
        verify([signed], [], target, fault="0 1")
    for language in LANGUAGES:
        single = temp / language / "single language"
        one_signed = temp / language / "signed"
        name = f"talos-language-{language}"
        selected = ["--language", language]
        inputs = [expected[0], single / language, single / archive_name(language)]
        releases = sorted((signed / name / "targets").glob("*.tbnd"))
        # Prove that the other development package and repository can both be absent.
        shutil.copytree(signed / name, one_signed / name)
        isolated = [one_signed / name / "targets" / path.name for path in releases]
        verify(selected, inputs, bundles=single)
        verify([one_signed] + selected, inputs + isolated, bundles=single)
        verify([one_signed] + selected, [], isolated[-1], bundles=single)
        verify([one_signed] + selected, [], isolated[0], fault="1 4", bundles=single)
        verify([one_signed], [], incomplete=True, bundles=single)
        verify([signed] + selected, [expected[0], root / language, root / archive_name(language)]
               + releases)
    for extra in (["--language"], ["--language", ""], ["--language", "yaml"], ["--language", "js"],
                  ["--language", "jsdoc"], ["--language", "guest"], ["--language", "../go"],
                  ["--language", "c_sharp"], ["--language", "Go"], ["--language", "--help"],
                  ["--language", "rust", "python"], ["--language", "rust", "--language", "python"],
                  ["--language=rust"]):
        verify(extra, [], incomplete=True)
        unused = temp / "invalid"
        result = subprocess.run([REPO / "scripts/build-language-guests.sh", unused, *extra],
                                cwd=REPO, capture_output=True)
        if result.returncode == 0 or unused.exists():
            raise ValueError(f"accepted invalid build selection {extra}")
    for args in ([], ["--language"], ["--language", "rust"], ["--language=python"],
                 ["", "--language", "python"]):
        for script in ([REPO / "scripts/build-language-guests.sh"], command):
            result = subprocess.run(script + args, cwd=temp, capture_output=True)
            if result.returncode == 0 or b"usage:" not in result.stderr:
                raise ValueError(f"expected usage for missing directory: {script + args}")
    verify([""], [], incomplete=True)
    verify([signed, "--language", "go"], [], incomplete=True)
    upgrade = next(path for path in targets if "talos-language-python-" in path.name
                   and not path.name.endswith(archive_name("python")))
    verify([signed], [], upgrade)
    missing = temp / "missing.tbnd"
    upgrade.rename(missing)
    try:
        verify([signed], [], incomplete=True)
        verify([signed, "--language", "python"], [], incomplete=True)
        verify([signed, "--language", "rust"],
               [expected[0], root / "rust", root / archive_name("rust")]
               + sorted((signed / "talos-language-rust/targets").glob("*.tbnd")))
    finally:
        missing.rename(upgrade)


def run(root, temp):
    check_kit_limits()
    check_build_flags(temp)
    check_notices()
    check(root)
    for language, other in (LANGUAGES, LANGUAGES[::-1]):
        check_author(root, temp, language)
        check_one(root, temp / language, language, other)
    signed = temp / "signed"
    signed.mkdir()
    for language in LANGUAGES:
        name = f"talos-language-{language}"
        (temp / language / "signed" / name).rename(signed / name)
    check(root, signed=signed)
    check_kit_inputs(root, signed, temp)
    check_downloads(root, signed, temp)
    check_upload_record(root, signed, temp)


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        # Match the resolved Kit paths when the system temp directory is a symlink.
        run(Path(sys.argv[1]).resolve(), Path(work).resolve())
    print("Archive reproduction, rejection and notice checks passed")
