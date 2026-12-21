"""Qualify the two immutable 0.3.0 previews in disposable Talos stores."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from check_computer_host import check_file, digest
from check_language_sessions import (ENTRY_POINTS, approval, edit_choice, probe, published_cli, run_cli,
                                     session_profile, session_workspace)
from check_testkit_release import unique_fields

VERSION = "0.3.0"
EXPIRES = "2027-01-19T14:10:19Z"
GRANT_END = datetime(2027, 1, 19, 14, 10, tzinfo=timezone.utc)
# Reviewed public files from docs/releases/language-0.3.0.md, independent of producer CI.
PREVIEWS = {
    "rust": dict(
        root="4fafb8ce84db659168b8f0ea69049ffc157a47dab3c9cb0e343ebe3b4443fec9",
        timestamp="ae4388fbf774cb7622ddf95c589a2db66c5954633c49bd85ac96b5c1c1d414d9",
        snapshot="bcff1be61d0ddffbca1bac88309a61e45942d69f9499ae4660a142a0540ea03b",
        targets="a5495e5b4629eaec4ca7fb09e4b7acfb373b6a12aa0fc53928645c26151644d3",
        archive="c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210", size=535922,
        module="9fc56d315df56ca4a26eddce40ed24ad97cfc559ef656d70070c95ba26531fd5"),
    "python": dict(
        root="ff2ad26832da95a882287914348324686770e66d8058a53f84cd75306a332c58",
        timestamp="6e3c6fb8784b7aff6fd9aba3de19cbd171ea145f3f8d8735d69728a71cc9bed6",
        snapshot="48fc3f28411f88819e6121e147e2f8057b6e46f8a2b308de730412f8350c535a",
        targets="d92c0a03593959709dbcb7cfa93b683fc3d1c1d024edfa6293943933f439c25b",
        archive="fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645", size=430942,
        module="ecb167f943fb30997eff752d97341225f11021fab396c96bdcd51f9f1a1932ef"),
}


def check_deadline():
    if datetime.now(timezone.utc) >= GRANT_END:
        raise ValueError("expired preview authorization")


def origin(name):
    return f"https://github.com/wjhuang88/talos-plugins/releases/download/bundle-{name}-v{VERSION}/"


def download_approval(report, language, store):
    """Check the released CLI's authenticated metadata before requesting the archive."""
    check_deadline()
    pin = PREVIEWS[language]
    name = "talos-language-" + language
    chain = report["preview"]["verified_chain"]
    if report["archive_verified"] is not False or len(chain) != 4:
        raise ValueError("expected a metadata-only first installation")
    for proof, role in zip(chain, ("root", "timestamp", "snapshot", "targets"), strict=True):
        expires = "2027-12-20T14:10:19Z" if role == "root" else EXPIRES
        count = 2 if role in ("root", "targets") else 1
        if (proof["role"] != role or proof["sha256"] != pin[role] or proof["version"] != 1
                or proof["expires"] != expires or len(proof["signers"]) != count
                or len(set(proof["signers"])) != count):
            raise ValueError("unexpected signed metadata")
    release = dict(custom=dict(schema_version=2, bundle_id=name, version=VERSION, target="portable"),
                   hashes=dict(sha256=pin["archive"]), length=pin["size"])
    selected = dict(schema_version=3, https_source=origin(name), pin=pin["root"], release=release,
                    root_sha256=pin["root"], root_version=1, signers=chain[-1]["signers"])
    download = dict(domain="talos.language-download.v1", abi=2, carrier="wasm", target="portable",
                    component_id=name, language=language, capability="language." + language,
                    file=f"targets/{pin['archive']}.{name}-{VERSION}-portable.tbnd")
    if set(report) != {"archive_verified", "preview", "approval_sha256"}:
        raise ValueError("unexpected download report")
    return approval(report, dict(schema_version=3, source=origin(name), bundle_id=name, destination=str(store),
                                 download=download, operation=dict(install=VERSION), initial_root_sha256=pin["root"],
                                 earliest_expiry=EXPIRES, final_root=chain[0], prior_selection=None,
                                 prior_trust_sha256=None, blocked=None,
                                 proposed_selection=dict(schema_version=3, current=selected, previous=None)))


def session_choice(report, status, offer, language, store):
    check_deadline()
    pin = PREVIEWS[language]
    name = "talos-language-" + language
    folder = store / name
    version = folder / "versions" / VERSION
    check_file(version / "bundle.tbnd", pin["size"], pin["archive"])
    selection = folder / "selection.json"
    if json.loads(selection.read_bytes(), object_pairs_hook=unique_fields) != offer["proposed_selection"]:
        raise ValueError("wrong installed selection")
    identity = dict(bundle_id=name, initial_root_sha256=pin["root"], language=language, component_id=name,
                    capability="language." + language, capability_version="1.0.0", carrier="wasm", abi=2,
                    target="portable", version=VERSION, archive_sha256=pin["archive"], archive_bytes=pin["size"],
                    module_sha256=pin["module"], earliest_expiry=EXPIRES)
    if status != dict(**identity, comparison="no_record"):
        raise ValueError("unexpected installed publisher or package")
    return approval(report, dict(**identity, schema_version=1, store=str(store), source=origin(name),
                                 operation="use_language_for_session", current_root=offer["final_root"],
                                 selection_sha256=digest(selection), trust_sha256=digest(folder / "trust.json"),
                                 receipt_sha256=digest(version / "receipt.json")))


def exercise(cli, work, profile, order):
    workspace, env, store = session_workspace(work, profile)
    private = [str(store), "approval_sha256", "initial_root_sha256"]
    flags = ["--bundle-root", store]

    def inventory():
        return {p: digest(p) if p.is_file() else None for p in store.rglob("*")}

    def admin(*args, default=False):
        check_deadline()
        command = [cli, "bundle", *args]
        if not default:
            command.extend(["--root", store])
        run = run_cli(args[0], command, cwd=workspace, env=env, timeout=180)
        if run.returncode:
            raise ValueError(f"bundle {args[0]} failed")
        return run.stdout

    def read(*args):
        before = inventory()
        result = json.loads(admin(*args), object_pairs_hook=unique_fields)
        if inventory() != before:
            raise ValueError("read changed the store")
        return result

    names = set()
    identities = {}
    for language in order:
        name = "talos-language-" + language
        pin = PREVIEWS[language]
        args = ["download", language, "--source", "github", "--version", VERSION, "--root-sha256", pin["root"]]
        before = inventory()
        offer = read(*args)
        decision = download_approval(offer, language, store)
        result = admin(*args, "--approve", decision)
        names.add(name)
        if (f"Selected inactive bundle {name}." not in result or {p.name for p in store.iterdir()} != names
                or not before.items() <= inventory().items()):
            raise ValueError("expected only one new inactive language")
        status = read("status", name, "--publisher")
        choice = session_choice(read("session", language), status, offer["preview"], language, store)
        identities[language] = dict(status, store=str(store), source=origin(name))
        del identities[language]["comparison"]
        flags.extend(["--use-language", f"{language}={choice}"])
        private.extend([pin["root"], pin["archive"], decision, choice, origin(name)])

    def session(options, active, modes=("print",)):
        for mode in modes:
            check_deadline()
            before = inventory()
            probe(cli, env, workspace, [*order, "go", *order], options, private, active, mode=mode)
            if inventory() != before:
                raise ValueError("session changed the installed packages")

    session([], (), ENTRY_POINTS)
    session(flags, order, ENTRY_POINTS)
    session([], ())
    print(f"Public {VERSION} {order[0]} first, two inactive controls, four guest calls and built-in Go")
    for identity in identities.values():
        edit_choice(admin, inventory, private, identity, "prepare-choice", None)
    session([], ())
    for identity in identities.values():
        edit_choice(admin, inventory, private, identity, "remember", 1)
    session([], order, ENTRY_POINTS)
    session(["--no-saved-languages"], (), ENTRY_POINTS)
    print(f"Public {VERSION} {order[0]} first passed print, pipe, inline and RPC in all four states")
    session([], order)
    first, other = order
    edit_choice(admin, inventory, private, identities[first], "forget", 2)
    session([], [other])
    edit_choice(admin, inventory, private, identities[other], "forget", 2)
    session([], ())
    print(f"Public {VERSION} saved, bypassed, restarted and forgot {first} then {other}")


def verify(target):
    check_deadline()
    with published_cli(target) as (work, cli, version, checksum):
        if version != "0.12.0-preview.2":
            raise ValueError("review the host before changing preview versions")
        print(f"Public Talos {version} {target} SHA-256 {checksum}")
        for order in (("rust", "python"), ("python", "rust")):
            with TemporaryDirectory(dir=work) as test:
                with session_profile(Path(test), windows=os.name == "nt") as profile:
                    exercise(cli, Path(test), profile, order)
        for language, pin in PREVIEWS.items():
            print(f"Public {language} {VERSION} TBND SHA-256 {pin['archive']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    verify(parser.parse_args().target)
