"""Check two CI language candidates in a disposable preview session."""
import argparse
from contextlib import contextmanager
import hashlib
import http.server
import json
import os
import platform
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import threading

from check_computer_host import PINS, digest, unpack
from check_language_set import LANGUAGES, bundle_version, candidate_versions
from check_testkit_release import TARGET, unique_fields
from verify_language_downloads import compare, read_record, under
from verify_published_kit import download


def host_target(system, machine):
    targets = {("Linux", "x86_64"): TARGET, ("Linux", "aarch64"): "aarch64-unknown-linux-musl",
               ("Darwin", "arm64"): "aarch64-apple-darwin", ("Darwin", "x86_64"): "x86_64-apple-darwin",
               ("Windows", "AMD64"): "x86_64-pc-windows-msvc"}
    if (system, machine) not in targets:
        raise ValueError("unsupported language session runner")
    return targets[system, machine]


def session_receipt(source, run, attempt, record, signatures):
    """Pass the verified text between jobs without changing the three public artifacts."""
    return json.dumps(dict(source=source, run=run, attempt=attempt, record=record.decode("ascii"),
                           sha256=hashlib.sha256(record).hexdigest(), signatures=signatures))


def receive(receipt, source, run, attempt):
    data = json.loads(receipt, object_pairs_hook=unique_fields)
    record = data["record"].encode("ascii")
    if (not re.fullmatch("[a-f0-9]{40}", source)
            or not all(re.fullmatch("[1-9][0-9]*", n) for n in (run, attempt))
            or [data["source"], data["run"], data["attempt"]] != [source, run, attempt]
            or hashlib.sha256(record).hexdigest() != data["sha256"]):
        raise ValueError("expected the current producer attempt and exact build record")
    return record, data["signatures"]


def run_cli(operation, command, *, cwd, env, timeout, input_text=None):
    try:
        return subprocess.run(command, cwd=cwd, env=env, timeout=timeout, input=input_text,
                              stdin=subprocess.DEVNULL if input_text is None else None,
                              capture_output=True, encoding="utf-8")
    except subprocess.TimeoutExpired:
        # Raise outside the handler so the exception chain cannot retain the arguments.
        pass
    raise ValueError(f"{operation} timed out") from None


def approval(report, expected):
    preview = report["preview"]
    encoded = json.dumps(preview, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    decision = hashlib.sha256(encoded).hexdigest()
    if (decision != report["approval_sha256"]
            or any(preview[key] != value for key, value in expected.items())):
        raise ValueError("unexpected language preview or approval")
    return decision


def version_approval(report, identity, action, prior):
    name = identity["bundle_id"]
    version = identity["version"]
    operation = {"install": {"install": version}, "rollback": "rollback"}[action]
    decision = approval(report, dict(bundle_id=name, source=identity["source"], destination=identity["store"],
                                     initial_root_sha256=identity["initial_root_sha256"], operation=operation,
                                     prior_selection=prior, blocked=None))
    proposed = report["preview"]["proposed_selection"]
    release = dict(custom=dict(schema_version=2, bundle_id=name, version=version, target="portable"),
                   hashes={"sha256": identity["archive_sha256"]}, length=identity["archive_bytes"])
    if (proposed["current"]["release"] != release or "saved_choice" in proposed
            or proposed["previous"] != (prior["current"] if prior and action == "install" else None)
            or proposed.get("generation") != (prior["generation"] + 1 if prior else None)):
        raise ValueError("unexpected version, history or saved choice")
    return decision


def choice_approval(report, action, identity, prior, generation):
    operations = {"prepare-choice": "prepare_language_choice_v1",
                  "remember": "remember_language_v1", "forget": "forget_language_v1"}
    expected = {key: identity[key] for key in ("store", "bundle_id", "language")}
    decision = approval(report, dict(**expected, operation=operations[action], prior_generation=generation,
                                     proposed_generation=(generation or 0) + 1, prior_selection_sha256=prior))
    proposed = report["preview"]["proposed_selection_sha256"]
    if proposed == prior or not re.fullmatch("[0-9a-f]{64}", proposed):
        raise ValueError("expected a changed selection")
    inspected = report["preview"]["identity"]
    if action == "forget":
        if inspected is not None:
            raise ValueError("unexpected identity on forget")
    elif (not isinstance(inspected, dict) or inspected.get("operation") != "inspect_installed_language"
          or inspected.get("selection_sha256") != prior
          or any(inspected.get(key) != value for key, value in identity.items())):
        raise ValueError("unexpected saved language identity")
    return decision


def check_result(languages, replies, stderr, *, active):
    trace = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", stderr)
    calls = re.findall(r'provider: "(\w+)", operation: "list_symbols"', trace)
    expected = [name for name in languages if name in active]
    if calls != expected or trace.count("language dispatch") != len(expected):
        raise ValueError("unexpected language dispatch")
    for language, reply in zip(languages, replies, strict=True):
        if not re.search(rf"\b{language}_sample\b", reply):
            raise ValueError("wrong symbol result")


ENTRY_POINTS = ("print", "pipe", "inline", "rpc")


def session_input(mode):
    if mode == "print":
        return ["--print", "probe"], None
    if mode == "pipe":
        return [], "probe\n"
    if mode == "inline":
        return ["--inline"], "probe\n/quit\n"
    if mode == "rpc":
        request = dict(jsonrpc="2.0", id=2, method="agent.run", params=dict(prompt="probe", stream=False))
        return ["--mode", "rpc"], json.dumps(request) + "\n"
    raise ValueError("unknown language session mode")


def check_reply(mode, output):
    if mode in ("print", "pipe") and output.strip() == "SESSION_OK":
        return
    if mode == "inline" and output.strip() == "Talos inline mode. Type /quit to exit.\n\n> SESSION_OK\n>":
        return
    if mode == "rpc" and len(output.splitlines()) == 1:
        # Non-streaming agent.run must return one success for our request.
        try:
            reply = json.loads(output, object_pairs_hook=unique_fields)
        except (ValueError, RecursionError):
            reply = None
        if isinstance(reply, dict) and set(reply) == {"jsonrpc", "id", "result"}:
            result = reply["result"]
            if (reply["jsonrpc"] == "2.0" and type(reply["id"]) is int and reply["id"] == 2
                    and isinstance(result, dict) and set(result) == {"turn_id", "result"}
                    and result["result"] == "SESSION_OK" and isinstance(result["turn_id"], str)
                    and re.fullmatch(r"turn-[0-9]{1,20}", result["turn_id"])):
                return
    raise ValueError("unexpected language session reply")


def probe(cli, env, workspace, languages, flags, private, active, *, mode="print"):
    """A local model requests only list_symbols on the three files in this workspace."""
    extra, input_text = session_input(mode)
    replies = []
    requests = 0
    paths = {"rust": "sample.rs", "python": "sample.py", "go": "sample.go"}

    class Model(http.server.BaseHTTPRequestHandler):
        timeout = 5

        def log_message(self, *args):
            pass

        def do_POST(self):
            nonlocal requests
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2**20:
                self.send_error(400)
                return
            raw = self.rfile.read(length)
            if any(value.encode() in raw or json.dumps(value)[1:-1].encode() in raw for value in private):
                self.send_error(400)
                return
            last = json.loads(raw)["messages"][-1]
            if not requests and last["role"] == "user":
                pass
            elif (0 < requests <= len(languages) and last["role"] == "tool"
                  and last["tool_call_id"] == f"probe{len(replies)}"):
                replies.append(last["content"])
            else:
                self.send_error(400)
                return
            requests += 1
            index = len(replies)
            if index < len(languages):
                arguments = json.dumps({"path": paths[languages[index]]})
                call = dict(index=0, id=f"probe{index}", type="function",
                            function=dict(name="list_symbols", arguments=arguments))
                delta, reason = {"tool_calls": [call]}, "tool_calls"
            else:
                delta, reason = {"content": "SESSION_OK"}, "stop"
            data = "".join("data: " + json.dumps({"choices": [
                dict(index=0, delta=part, finish_reason=end)]}) + "\n\n"
                for part, end in ((delta, None), ({}, reason)))
            body = (data + "data: [DONE]\n\n").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with http.server.HTTPServer(("127.0.0.1", 0), Model) as server:
        config = Path(env["HOME"]) / ".talos/config.toml"
        config.write_text('provider = "openai"\nmodel = "gpt-4o"\n[providers.openai]\n'
                          f'base_url = "http://127.0.0.1:{server.server_port}/v1"\n'
                          'api_key = "local-fixture-placeholder"\n[auto]\nenabled = false\n')
        thread = threading.Thread(target=server.serve_forever, args=(0.05,))
        thread.start()
        try:
            run = run_cli("session", [cli, "--no-context", "--no-init", *flags, *extra],
                          cwd=workspace, env=env, timeout=90, input_text=input_text)
        finally:
            server.shutdown()
            thread.join()
    if (run.returncode or requests != len(languages) + 1
            or any(value in run.stdout + run.stderr for value in private)):
        raise ValueError(f"{mode} session failed or disclosed private evidence")
    check_reply(mode, run.stdout)
    check_result(languages, replies, run.stderr, active=active)


@contextmanager
def session_profile(work, *, windows):
    if not windows:
        profile = work / "profile"
        profile.mkdir(mode=0o700)
        yield profile
        return

    # The pinned CLI uses Windows' known profile folder, ignoring a temporary HOME.
    if (os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
            or os.environ.get("RUNNER_OS") != "Windows" or os.environ.get("GITHUB_ACTIONS") != "true"):
        raise ValueError("use an ephemeral hosted Windows runner")
    profile = Path(os.environ.get("TALOS_TEST_PROFILE", ""))
    if (not profile.is_absolute() or profile != Path(os.environ["USERPROFILE"])
            or profile.resolve(strict=True) != profile):
        raise ValueError("unexpected Windows profile")
    state = profile / ".talos"
    state.mkdir(mode=0o700)  # Refuse any existing file, directory or link.
    created = state.lstat()
    yield profile
    # Keep cleanup on the same volume. On failure leave the VM to dispose of its state.
    if not os.path.samestat(created, state.lstat()):
        raise ValueError("runner state changed identity")
    with TemporaryDirectory(dir=profile) as retired:
        state.rename(Path(retired) / "state")


def session_workspace(work, profile):
    workspace = work / "workspace"
    workspace.mkdir(mode=0o700)
    (workspace / "sample.rs").write_text("fn rust_sample() {}\n")
    (workspace / "sample.py").write_text("def python_sample():\n    pass\n")
    (workspace / "sample.go").write_text("package main\nfunc go_sample() {}\n")
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(HOME=str(profile), USERPROFILE=str(profile))
    for key in ("TEMP", "TMP", "TMPDIR", "APPDATA", "LOCALAPPDATA"):
        env[key] = str(work)
    env.update(PATH="", RUST_LOG="off,talos_plugin::language=trace")
    return workspace, env, profile / ".talos/bundles"


def edit_choice(admin, inventory, private, identity, action, generation):
    """Change one selection in the disposable default store after checking its exact preview."""
    language = identity["language"]
    store = Path(identity["store"])
    selection = store / identity["bundle_id"] / "selection.json"
    before = inventory()
    report = json.loads(admin(action, language, default=True), object_pairs_hook=unique_fields)
    decision = choice_approval(report, action, identity, before[selection], generation)
    if inventory() != before:
        raise ValueError("choice preview changed the store")
    proposed = report["preview"]["proposed_selection_sha256"]
    private.extend([decision, before[selection], proposed])
    admin(action, language, "--approve", decision, default=True)
    if inventory() != {**before, selection: proposed}:
        raise ValueError("expected only the approved selection to change")


def exercise(cli, root, rows, work, order, profile):
    workspace, env, store = session_workspace(work, profile)
    private = [str(store), str(root), "approval_sha256", "initial_root_sha256"]

    def admin(*args, default=False):
        command = [cli, "bundle", *args]
        if not default:
            command.extend(["--root", store])
        result = run_cli(args[0], command, cwd=workspace, env=env, timeout=45)
        if result.returncode:
            raise ValueError(f"bundle {args[0]} failed")
        return result.stdout

    def inventory():
        return {p: digest(p) for p in store.rglob("*") if p.is_file()}

    def select(language, version, action, *, initial=False):
        name = "talos-language-" + language
        source = root / "signed" / name
        pin = rows[f"signed/{name}/metadata/1.root.json"][0]
        (archive, size), = (value for path, value in rows.items()
                            if path == f"signed/{name}/targets/{value[0]}.{name}-{version}-portable.tbnd")
        module = rows[f"bundles/{language}/provider.wasm"][0]
        identity = dict(bundle_id=name, initial_root_sha256=pin, source=str(source), store=str(store),
                        language=language, component_id=name, capability="language." + language,
                        carrier="wasm", abi=2, target="portable", version=version,
                        archive_sha256=archive, archive_bytes=size, module_sha256=module)
        args = [action, name, "--source", source, "--root-sha256", pin]
        if action == "install":
            args.extend(["--version", version])
        selection = store / name / "selection.json"
        before = inventory()
        if initial != (selection not in before):
            raise ValueError("unexpected starting selection")
        prior = None if initial else json.loads(selection.read_bytes(), object_pairs_hook=unique_fields)
        plan = json.loads(admin(*args), object_pairs_hook=unique_fields)
        decision = version_approval(plan, identity, action, prior)
        if inventory() != before:
            raise ValueError("version preview changed the store")
        if "Selected inactive bundle" not in admin(*args, "--approve", decision):
            raise ValueError("missing inactive installation")
        stored = json.loads(selection.read_bytes(), object_pairs_hook=unique_fields)
        if stored != plan["preview"]["proposed_selection"]:
            raise ValueError("stored selection differs from preview")
        private.extend([pin, archive, decision])
        return identity

    flags = []
    identities = {}
    for language in order:
        identities[language] = select(language, bundle_version(language), "install", initial=True)
        preview = json.loads(admin("session", language), object_pairs_hook=unique_fields)
        choice = approval(preview, dict(**identities[language], operation="use_language_for_session"))
        private.append(choice)
        flags.extend(["--use-language", f"{language}={choice}"])

    def session(options, active, modes=("print",)):
        for mode in modes:
            before = inventory()
            probe(cli, env, workspace, [*order, "go", *order], options, private, active, mode=mode)
            if inventory() != before:
                raise ValueError("session changed the installed packages")

    session([], (), ENTRY_POINTS)
    session(["--bundle-root", store, *flags], order, ENTRY_POINTS)
    print(f"Passed {order[0]} first, inactive control and four guest calls with built-in Go")

    def edit(action, language, generation):
        edit_choice(admin, inventory, private, identities[language], action, generation)

    for language in order:
        edit("prepare-choice", language, None)
    session([], ())
    for language in order:
        edit("remember", language, 1)
    session([], order, ENTRY_POINTS)
    session(["--no-saved-languages"], (), ENTRY_POINTS)
    print(f"Passed print, pipe, inline and RPC with {order[0]} first: inactive, explicit, saved and bypass")
    session([], order)

    first, other = order
    original, upgrade = candidate_versions(bundle_version(first))
    other_dir = store / identities[other]["bundle_id"]

    def other_files():
        return {p: sha for p, sha in inventory().items() if p.is_relative_to(other_dir)}

    retained = other_files()
    for action, version, generation in (("install", upgrade, 3), ("rollback", original, 5)):
        identities[first] = select(first, version, action)
        if other_files() != retained:
            raise ValueError("version change affected the other language")
        session([], [other])
        edit("remember", first, generation)
        session([], order)
    print(f"Passed upgrade and rollback of {first} with fresh choices and {other} still active")
    edit("forget", first, 6)
    session([], [other])
    print(f"Passed saved restart, bypass, restart and forget {first} with {other} still active")


def check_roots(rows, signatures):
    pins = []
    for language in LANGUAGES:
        match = re.findall(rf"^{language} disposable test root SHA-256 ([0-9a-f]{{64}}) expires ", signatures, re.M)
        if match != [rows[f"signed/talos-language-{language}/metadata/1.root.json"][0]]:
            raise ValueError("missing or mismatched signing receipt")
        pins.extend(match)
    if len(set(pins)) != len(LANGUAGES):
        raise ValueError("expected distinct language signing roots")


@contextmanager
def published_cli(target, archive_dir=None):
    """Check the native target and both CLI digests before using a temporary executable."""
    if target != host_target(platform.system(), platform.machine()):
        raise ValueError("CLI target differs from the runner")
    pins = json.loads(PINS.read_bytes(), object_pairs_hook=unique_fields)
    kit = json.loads(PINS.with_name("testkit-release.json").read_bytes(), object_pairs_hook=unique_fields)
    if (not re.fullmatch("[0-9a-f]{40}", pins["source_commit"])
            or any(pins[field] != kit[field] for field in ("version", "source_commit"))):
        raise ValueError("CLI and Kit refer to different releases")
    pin = pins["targets"][target]
    arch, system = target.split("-")[:2]
    suffix = {"unknown": "linux.tar.gz", "apple": "darwin.tar.gz", "pc": "windows.zip"}[system]
    if pin["archive"] != f"talos-{arch}-{suffix}" or pin["binary"] != ("talos.exe" if system == "pc" else "talos"):
        raise ValueError("unexpected CLI archive name")
    with TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        if archive_dir is None:
            download(work, pin["archive"], pins["version"], pin["archive_bytes"])
            archive_dir = work
        cli = unpack(archive_dir / pin["archive"], pin, work)
        yield work, cli, pins["version"], pin["sha256"]


def verify(root, record, signatures, archive_dir, target=TARGET):
    rows = read_record(record)
    check_roots(rows, signatures)
    for folder in ("bundles", "signed"):
        compare(root / folder, under(rows, folder + "/"))
    with published_cli(target, archive_dir) as (work, cli, version, checksum):
        print(f"Talos {version} {target} SHA-256 {checksum}, build record SHA-256 {digest(record)}")
        for order in (LANGUAGES, LANGUAGES[::-1]):
            with TemporaryDirectory(dir=work) as test:
                with session_profile(Path(test), windows=os.name == "nt") as profile:
                    exercise(cli, root, rows, Path(test), order, profile)
    for folder in ("bundles", "signed"):
        compare(root / folder, under(rows, folder + "/"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--archive-dir", type=Path, help="directory containing the pinned CLI archive")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--producer", action="store_true", help="pass verified inputs to other CI jobs")
    mode.add_argument("--consumer", metavar="TARGET", help="check CI downloads on this target")
    args = parser.parse_args()
    root = Path("target").resolve(strict=True)
    record = root / "language-files.txt"
    if args.consumer or args.producer:
        identity = os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"]
    if args.consumer:
        if args.consumer != host_target(platform.system(), platform.machine()):
            raise ValueError("expected the native CI target")
        raw, signatures = receive(os.environ["LANGUAGE_RECEIPT"], *identity)
        with record.open("xb") as stream:
            stream.write(raw)
    else:
        signatures = (root / "language-signing.txt").read_text(encoding="ascii")
    verify(root, record, signatures, args.archive_dir, args.consumer or TARGET)
    if args.producer:
        receipt = session_receipt(*identity, record.read_bytes(), signatures)
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            print("receipt=" + receipt, file=output)
