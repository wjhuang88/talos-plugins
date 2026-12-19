"""Check two CI language candidates in one disposable Linux preview session."""
import argparse
import hashlib
import http.server
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import threading

from check_computer_host import PINS, digest, unpack
from check_language_set import LANGUAGES, archive_name, bundle_version
from check_testkit_release import TARGET, unique_fields
from verify_language_downloads import compare, read_record, under
from verify_published_kit import download


def run_cli(operation, command, *, cwd, env, timeout):
    try:
        return subprocess.run(command, cwd=cwd, env=env, timeout=timeout, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True)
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


def check_result(languages, replies, stderr, *, active):
    trace = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", stderr)
    calls = re.findall(r'provider: "(\w+)", operation: "list_symbols"', trace)
    expected = [name for name in languages if name in LANGUAGES] if active else []
    if calls != expected or trace.count("language dispatch") != len(expected):
        raise ValueError("unexpected language dispatch")
    for language, reply in zip(languages, replies, strict=True):
        if not re.search(rf"\b{language}_sample\b", reply):
            raise ValueError("wrong symbol result")


def probe(cli, env, workspace, languages, flags, private):
    """A local model requests only list_symbols on the three files in this workspace."""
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
            if any(value.encode() in raw for value in private):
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
            run = run_cli("session", [cli, "--no-context", "--no-init", *flags, "--print", "probe"],
                          cwd=workspace, env=env, timeout=90)
        finally:
            server.shutdown()
            thread.join()
    if (run.returncode or requests != len(languages) + 1 or "SESSION_OK" not in run.stdout
            or any(value in run.stdout + run.stderr for value in private)):
        raise ValueError("language session failed or disclosed private evidence")
    check_result(languages, replies, run.stderr, active=bool(flags))


def exercise(cli, root, rows, work, order):
    profile = work / "profile"
    workspace = work / "workspace"
    profile.mkdir(mode=0o700)
    workspace.mkdir(mode=0o700)
    (workspace / "sample.rs").write_text("fn rust_sample() {}\n")
    (workspace / "sample.py").write_text("def python_sample():\n    pass\n")
    (workspace / "sample.go").write_text("package main\nfunc go_sample() {}\n")
    env = dict(HOME=str(profile), PATH="", RUST_LOG="off,talos_plugin::language=trace")
    store = profile / ".talos/bundles"
    private = [str(store), str(root), "approval_sha256", "initial_root_sha256"]

    def admin(*args):
        result = run_cli(args[0], [cli, "bundle", *args], cwd=workspace, env=env, timeout=45)
        if result.returncode:
            raise ValueError(f"bundle {args[0]} failed")
        return result.stdout

    flags = []
    for language in order:
        name = "talos-language-" + language
        version = bundle_version(language)
        source = root / "signed" / name
        pin = rows[f"signed/{name}/metadata/1.root.json"][0]
        archive, size = rows[f"bundles/{archive_name(language)}"]
        module = rows[f"bundles/{language}/provider.wasm"][0]
        common = dict(bundle_id=name, initial_root_sha256=pin, source=str(source))
        args = ["install", name, "--source", source, "--root-sha256", pin, "--version", version]
        plan = json.loads(admin(*args), object_pairs_hook=unique_fields)
        decision = approval(plan, dict(**common, operation={"install": version}, blocked=None,
                                       destination=str(store), prior_selection=None))
        release = plan["preview"]["proposed_selection"]["current"]["release"]
        if (release["hashes"]["sha256"] != archive or release["length"] != size
                or release["custom"] != dict(schema_version=2, bundle_id=name, version=version, target="portable")):
            raise ValueError("unexpected signed language selection")
        if "Selected inactive bundle" not in admin(*args, "--approve", decision):
            raise ValueError("missing inactive installation")
        preview = json.loads(admin("session", language), object_pairs_hook=unique_fields)
        choice = approval(preview, dict(**common, store=str(store), operation="use_language_for_session",
                                        language=language, component_id=name, capability="language." + language,
                                        carrier="wasm", abi=2, target="portable", version=version,
                                        archive_sha256=archive, archive_bytes=size, module_sha256=module))
        private.extend([pin, archive, decision, choice])
        flags.extend(["--use-language", f"{language}={choice}"])

    def inventory():
        return {p: digest(p) for p in store.rglob("*") if p.is_file()}

    before = inventory()
    sequence = [*order, "go", *order]
    for choices in ([], flags):
        probe(cli, env, workspace, sequence, choices, private)
        if inventory() != before:
            raise ValueError("session changed the installed packages")
    print(f"Passed {order[0]} first, inactive control and four guest calls with built-in Go")


def check_roots(rows, signatures):
    pins = []
    for language in LANGUAGES:
        match = re.findall(rf"^{language} disposable test root SHA-256 ([0-9a-f]{{64}}) expires ", signatures, re.M)
        if match != [rows[f"signed/talos-language-{language}/metadata/1.root.json"][0]]:
            raise ValueError("missing or mismatched signing receipt")
        pins.extend(match)
    if len(set(pins)) != len(LANGUAGES):
        raise ValueError("expected distinct language signing roots")


def verify(root, record, signatures, archive_dir):
    rows = read_record(record)
    check_roots(rows, signatures)
    for folder in ("bundles", "signed"):
        compare(root / folder, under(rows, folder + "/"))
    pins = json.loads(PINS.read_bytes(), object_pairs_hook=unique_fields)
    kit = json.loads(PINS.with_name("testkit-release.json").read_bytes(), object_pairs_hook=unique_fields)
    if (not re.fullmatch("[0-9a-f]{40}", pins["source_commit"])
            or any(pins[field] != kit[field] for field in ("version", "source_commit"))):
        raise ValueError("CLI and Kit refer to different releases")
    pin = pins["targets"][TARGET]
    if pin["archive"] != "talos-x86_64-linux.tar.gz" or pin["binary"] != "talos":
        raise ValueError("unexpected CLI archive name")
    with TemporaryDirectory() as directory:
        work = Path(directory).resolve()
        if archive_dir is None:
            download(work, pin["archive"], pins["version"], pin["archive_bytes"])
            archive_dir = work
        cli = unpack(archive_dir / pin["archive"], pin, work)
        print(f"Talos {pins['version']} {TARGET} SHA-256 {pin['sha256']}, build record SHA-256 {digest(record)}")
        for order in (LANGUAGES, LANGUAGES[::-1]):
            with TemporaryDirectory(dir=work) as test:
                exercise(cli, root, rows, Path(test), order)
    for folder in ("bundles", "signed"):
        compare(root / folder, under(rows, folder + "/"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--archive-dir", type=Path, help="directory containing the pinned Linux CLI archive")
    args = parser.parse_args()
    root = Path("target").resolve(strict=True)
    verify(root, root / "language-files.txt", (root / "language-signing.txt").read_text(), args.archive_dir)
