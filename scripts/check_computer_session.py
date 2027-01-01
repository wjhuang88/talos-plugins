"""Exercise the local framed helper without requesting any desktop access."""
from hashlib import sha256
import json
import os
import subprocess
import sys
import threading
import uuid

from check_computer_notices import ACTION_FEATURES, TARGETS, VISUAL_FEATURES, WORKSPACE, notice_path
from check_language_set import REPO

CAPABILITIES = ["capabilities", "open_session", "list_windows", "observe_semantic",
                "set_value", "close_session"]
EXCHANGE = ["hello", "capabilities", "open_session", "close_session", "stop"]
RUST = "rustc 1.99.0 (b940084d7 2026-09-28)"


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def decode(data):
    def fields(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate Computer field")
        return result

    def reject(value):
        raise ValueError("unexpected Computer number")

    if isinstance(data, bytes):
        data = data.decode("utf-8")
    return json.loads(data, object_pairs_hook=fields, parse_float=reject, parse_constant=reject)


class FrameReadError(ValueError):
    """Only fixed descriptions. A partial response can contain sensitive bytes."""


def exchange(child, session, message):
    data = json.dumps({"session": session, **message}).encode()
    child.stdin.write(len(data).to_bytes(4, "big") + data)
    child.stdin.flush()
    prefix = child.stdout.read(4)
    if len(prefix) != 4:
        raise FrameReadError("short Computer prefix" if prefix else "EOF before Computer prefix")
    size = int.from_bytes(prefix, "big")
    limit = 1024 if message["type"] == "hello" else 65536
    if not 1 <= size <= limit:
        raise FrameReadError("invalid Computer frame length")
    body = child.stdout.read(size)
    if len(body) != size:
        raise FrameReadError("truncated Computer frame")
    reply = decode(body)
    require(type(reply) is dict and reply.get("session") == session, "wrong Computer session")
    for key in ("id", "major", "minor", "max_frame"):
        require(key not in reply or type(reply[key]) is int, "invalid Computer integer")
    return reply


SEMANTIC_ACTIONS = [*CAPABILITIES[:4], "invoke_element", *CAPABILITIES[4:]]
ACTION_CAPABILITIES = [*SEMANTIC_ACTIONS, "observe", "click", "scroll", "type_text", "press_key"]


def handshake(helper, *, actions=False, visual=False, display=None):
    require(display in (None, "x11", "wayland") and (not display or actions and visual),
            "invalid passive display profile")
    _passive_check(helper, actions, visual, display, reject=False)
    if actions:
        # A separate connection exercises a typed failure. Never inventory or
        # touch any application window, even on a graphical build.
        _passive_check(helper, actions, visual, display, reject=True)


def _passive_check(helper, actions, visual, display, *, reject):
    # The live target is this non-graphical parent. No lookup of any other application.
    nonce = uuid.uuid4().hex
    # The Linux helper is self-contained. Give passive probes only
    # synthetic route names, including on a disposable graphical login.
    env = {} if sys.platform == "linux" else os.environ.copy()
    for key in ("DBUS_SESSION_BUS_ADDRESS", "DISPLAY", "WAYLAND_DISPLAY", "WAYLAND_SOCKET",
                "XDG_SESSION_TYPE", "SWAYSOCK", "XDG_RUNTIME_DIR", "AT_SPI_BUS_ADDRESS"):
        env.pop(key, None)
    # Names only. No display connection or window selection on this path.
    if display == "x11":
        env.update(DISPLAY=":37", XDG_SESSION_TYPE="x11")
    elif display == "wayland":
        runtime = "/run/talos-passive"
        env.update(XDG_SESSION_TYPE="wayland", WAYLAND_DISPLAY="wayland-1", XDG_RUNTIME_DIR=runtime,
                   SWAYSOCK=f"{runtime}/sway-ipc.{os.getuid()}.42.sock")
    with subprocess.Popen([helper, "--actions" if actions else "--session", str(os.getpid())], env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        timer = threading.Timer(20, child.kill)
        timer.start()
        try:
            hello = dict(major=1, minor=0, capability="computer", max_frame=65536)
            ready = exchange(child, nonce, dict(type="hello", **hello))
            require(ready == dict(type="ready", session=nonce, **hello), "unexpected Computer ready")

            def call(number, operation, kind="result"):
                request = dict(version="talos.computer.executor/v1", operation=operation)
                reply = exchange(child, nonce, dict(type="request", id=number, timeout_ms=5000,
                                                    payload=json.dumps(request)))
                payload = reply.pop("payload", None)
                require(reply == dict(type=kind, session=nonce, id=number)
                        and isinstance(payload, str) and 1 <= len(payload.encode()) <= 16384,
                        "unexpected Computer result frame")
                return decode(payload)

            caps = call(1, {"capabilities": {}})
            expected = (SEMANTIC_ACTIONS,) if actions else (CAPABILITIES,)
            if display:
                expected = (ACTION_CAPABILITIES,)
            elif actions and visual:
                # Windows and macOS check existing native permission/support.
                expected += (ACTION_CAPABILITIES,)
            require(any(caps == {"capabilities": cap} for cap in expected), "unexpected Computer capabilities")
            if actions and not reject:
                print("Computer actions visual support:", "observe" in caps["capabilities"])
            result = call(2, {"open_session": {}})
            identifier = result["session_opened"]
            value = uuid.UUID(identifier)
            require(value.version == 4 and str(value) == identifier and len(result) == 1,
                    "invalid Computer session identity")
            if reject:
                other = str(uuid.UUID(int=value.int ^ 1))
                require(call(3, {"close_session": {"session": other}}, kind="error") == "stale_target",
                        "Computer accepted unrelated session or lost typed refusal")
            else:
                require(call(3, {"close_session": {"session": identifier}}) == {"completed": {}},
                        "Computer close failed")
            stopped = exchange(child, nonce, dict(type="stop"))
            require(stopped == dict(type="stopped", session=nonce), "Computer stop failed")
            child.stdin.close()
            require(child.wait(timeout=5) == 0 and not child.stderr.read(1)
                    and not child.stdout.read(1), "unexpected Computer shutdown")
        finally:
            timer.cancel()
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def record(target, helper, archive, tested, checksum, *, actions=False, visual=False):
    profiles = VISUAL_FEATURES if visual else ACTION_FEATURES if actions else TARGETS
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    require(source == os.environ.get("SOURCE", source), "wrong Computer source")
    require(not subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO),
            "candidate requires a clean checkout")
    return dict(source=source, target=target, feature=profiles[target],
                run=os.environ.get("GITHUB_RUN_ID"), attempt=os.environ.get("GITHUB_RUN_ATTEMPT"),
                rust=subprocess.check_output(["rustc", "--version"], cwd=WORKSPACE, text=True).strip(),
                lock_sha256=digest(WORKSPACE / "Cargo.lock"),
                helper_sha256=tested, helper_bytes=helper.stat().st_size,
                asset=archive.name, bytes=archive.stat().st_size, sha256=checksum,
                notices_sha256=digest(notice_path(target, visual=visual)), exchange=exchanges(actions),
                device=False, installed_host=False)


def exchanges(actions):
    return {"--session": EXCHANGE, "--actions": EXCHANGE} if actions else EXCHANGE


def candidate_report(directory, target, source, run, attempt, *, actions=False, visual=False):
    """Validate the producer receipt and derive the exact expected static report."""
    require(not actions or target in ACTION_FEATURES, "expected an action target")
    require(not visual or (actions and target in VISUAL_FEATURES), "expected a native visual target")
    profiles = VISUAL_FEATURES if visual else ACTION_FEATURES if actions else TARGETS
    version = "0.2.0" if actions else "0.1.0"
    name = f"talos-computer-{version}-{target}.tbnd"
    archive = directory / name
    receipt = directory / f"{target}.json"
    require(not directory.is_symlink() and directory.is_dir()
            and set(directory.iterdir()) == {archive, receipt}, "unexpected session artifact")
    for path, limit in [(archive, 128 * 1024**2), (receipt, 4096)]:
        require(not path.is_symlink() and path.is_file() and 0 < path.stat().st_size <= limit,
                "expected bounded session files")
    data = decode(receipt.read_bytes())
    expected = dict(source=source, target=target, feature=profiles[target],
                    run=run, attempt=attempt,
                    rust=RUST,
                    lock_sha256=digest(WORKSPACE / "Cargo.lock"), asset=name,
                    bytes=archive.stat().st_size, sha256=digest(archive),
                    notices_sha256=digest(notice_path(target, visual=visual)), exchange=exchanges(actions),
                    device=False, installed_host=False)
    require(type(data) is dict and set(data) == set(expected) | {"helper_sha256", "helper_bytes"}
            and all(type(data[k]) is type(v) and data[k] == v for k, v in expected.items()),
            "unexpected Computer candidate record")
    size, tested = data["helper_bytes"], data["helper_sha256"]
    require(type(size) is int and 0 < size <= 64 * 1024**2
            and isinstance(tested, str) and len(tested) == 64
            and all(c in "0123456789abcdef" for c in tested), "invalid Computer helper record")
    suffix = ".exe" if target.endswith("-msvc") else ""
    report = (f"static-only publisher=unverified talos-computer {version} {target} sha256:{expected['sha256']}\n"
              f"component talos-computer computer 1.0.0 ABI 1 plugins/talos-computer/helper{suffix} "
              f"{size} sha256:{tested}\n")
    for entry, path in [("license", REPO / "LICENSE"), ("third-party-notices.txt", notice_path(target, visual=visual))]:
        report += f"asset assets/{entry} {path.stat().st_size} sha256:{digest(path)}\n"
    return archive, data, report


def inspect_candidate(kit, directory, target, source, run, attempt, *, actions=False, visual=False):
    """Check a runner's package with the pinned Kit. Never launch a downloaded helper."""
    from verify_language_bundles import require_output

    archive, _, report = candidate_report(directory, target, source, run, attempt, actions=actions, visual=visual)
    require_output([kit, "inspect-native", "--target", target, archive], report,
                   f"unexpected Computer Test Kit report for {target}")
    print(report, end="")


def inspect_candidates(kit, directory):
    targets = [target for target, feature in TARGETS.items() if feature in ("macos-ax", "windows-uia")]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    paths = {target: directory / f"computer-session-{target}-{attempt}" for target in targets}
    require(set(directory.iterdir()) == set(paths.values()), "missing or extra Computer session packages")
    for target, path in paths.items():
        inspect_candidate(kit, path, target, os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"], attempt)


def inspect_actions(kit, directory):
    """Require one independent passive build record for every supported action target."""
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    paths = {}
    for target, feature in ACTION_FEATURES.items():
        key = "windows" if feature == "windows-actions" else target
        paths[target] = directory / f"computer-actions-{key}-{attempt}"
    require(set(directory.iterdir()) == set(paths.values()), "missing or extra Computer actions packages")
    for target, path in paths.items():
        inspect_candidate(kit, path, target, os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"],
                          attempt, actions=True)


def inspect_visual(kit, directory):
    """Keep optional visual builds distinct from the default semantic set."""
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    paths = {target: directory / f"computer-visual-{target}-{attempt}" for target in VISUAL_FEATURES}
    require(set(directory.iterdir()) == set(paths.values()), "missing or extra visual packages")
    for target, path in paths.items():
        inspect_candidate(kit, path, target, os.environ["SOURCE"], os.environ["GITHUB_RUN_ID"],
                          attempt, actions=True, visual=True)
