"""Opt-in AppKit test of a fresh macOS source build in a disposable login."""
import argparse
from contextlib import contextmanager, suppress
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import time
from tempfile import TemporaryDirectory
from threading import Timer

from check_computer_session import decode, digest, require
from qualify_computer_actions import Session, change, line
from test_computer_fixture import APPLE_SILICON, COMPUTER, INTEL_MAC, REPO, check, check_session

APP = COMPUTER / "qualification/macos/actions-app.swift"
CASES = ("success", "deny", "wrong-role", "reobserve", "rename", "duplicate",
         "disable", "move", "replace", "hide", "dialog", "lost", "lost-edit")


@contextmanager
def process(*args):
    # Launch the action helper without inherited variables, as in the
    # installed caller. The AppKit test process owns its GUI environment.
    env = {} if args[1] == "--actions" else None
    with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env) as child:
        watchdog = Timer(60, child.kill)
        watchdog.start()
        try:
            yield child
        finally:
            watchdog.cancel()
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def finish(app, clicks, edits):
    app.stdin.write(b"finish\n")
    app.stdin.flush()
    require(line(app) == f"READBACK {clicks} {edits} 0", "AX readback mismatch")
    require(app.wait(timeout=5) == 0 and not app.stdout.read(1), "unexpected AppKit shutdown")


def exercise(app_binary, helper, case):
    require(case in CASES, "unknown AX case")
    clicks = edits = 0
    with process(app_binary, "--isolated") as app:
        require(line(app) == f"READY {app.pid}" and app.poll() is None, "no foreground fixture")
        with process(helper, "--actions", str(app.pid)) as child:
            client = Session(child)
            require(not client.images, "unexpected macOS capture profile")
            button, field = client.observe()
            invoke = {"invoke_element": button}
            if case == "success":
                require(client.call(invoke) == {"completed": {}} and line(app) == "INVOKED 1",
                        "button count mismatch")
                current, field = client.observe("已选择")
                require(current["observation"] != button["observation"], "stale observation")
                write = {"set_value": {"target": field, "value": "目标✓"}}
                require(client.call(write) == {"completed": {}} and line(app) == "REPLACED 1",
                        "field count mismatch")
                clicks = edits = 1
                client.call({"invoke_element": current}, error=True)
                client.stop(close=False)
            elif case == "deny":
                client.stop()
            elif case in ("lost", "lost-edit"):
                # Discard the effect receipt. Only the app can establish the outcome.
                clicks, edits = int(case == "lost"), int(case == "lost-edit")
                client.discard(invoke if clicks else {"set_value": {"target": field, "value": "目标✓"}})
                require(line(app) == ("INVOKED 1" if clicks else "REPLACED 1"), "missing effect")
                child.kill()
                child.wait(timeout=5)
            else:
                if case == "wrong-role":
                    invoke = {"invoke_element": field}
                elif case == "reobserve":
                    client.observe()
                else:
                    change(app, case)
                client.call(invoke, error=True)
                client.stop(close=False)
        finish(app, clicks, edits)
    print(f"PASS {case} clicks={clicks} edits={edits} guard=0", flush=True)


def verify_hosted(target, source, *, visual=False):
    """Require an explicit protected-main workflow and its own fresh host."""
    workflow = "qualify-computer-visual" if visual else "qualify-computer-semantic"
    env = os.environ
    required = {
        "GITHUB_REPOSITORY": "wjhuang88/talos-plugins",
        "GITHUB_REPOSITORY_ID": "1492908369",
        "GITHUB_EVENT_NAME": "workflow_dispatch",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_REF_PROTECTED": "true",
        "GITHUB_WORKFLOW_REF": ("wjhuang88/talos-plugins/.github/workflows/"
                                f"{workflow}.yml@refs/heads/main"),
        "GITHUB_ACTOR_ID": "6157210",
        "GITHUB_TRIGGERING_ACTOR": "wjhuang88",
        "CI": "true", "GITHUB_ACTIONS": "true",
        "RUNNER_ENVIRONMENT": "github-hosted", "RUNNER_OS": "macOS",
        "RUNNER_ARCH": "ARM64" if target == APPLE_SILICON else "X64",
        "COMPUTER_TARGET": target, "GITHUB_SHA": source, "GITHUB_WORKFLOW_SHA": source,
        "SOURCE": source,
    }
    require(target in (APPLE_SILICON, INTEL_MAC) and re.fullmatch(r"[0-9a-f]{40}", source)
            and all(env.get(key) == value for key, value in required.items())
            and all(re.fullmatch(r"[1-9][0-9]{0,19}", env.get(key, ""))
                    for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT")),
            "expected the protected native workflow")
    if visual:
        require(env.get("APPROVE_LOCAL_BUTTONS") == "true", "missing local image authorization")
        major = env.get("MACOS_MAJOR")
        require(major in ("15", "26") and platform.mac_ver()[0].split(".")[0] == major,
                "unexpected AppKit runner version")


# Only the disposable test executable reports these categories. Never
# copy a test transcript, application data or a native error into CI.
STAGES = frozenset("""
    access display mode metadata ambiguous geometry identity opacity sharing covered missing unknown
    bind inventory window state active points children owner child-error nonleaf title
    title-bounds title-points role inspection eligibility button-points count layout unstable filter
    decoration action parent containment hit changed ready
    own-layer zero-alpha containing-layer partial-layer containing-peer
""".split())


LEVELS = frozenset("""
    cursor-level above-maximum overlay-level saver-level above-saver dock-level
    menu-level status-level above-menu below-normal other-level maximum-level assistive-level
""".split())
ALPHAS = frozenset(("unit-alpha", "fractional-alpha", "unknown-alpha"))
SIZES = frozenset(("display-sized", "other-size"))
FILTERED = frozenset(("filtered-clear", "filtered-contained", "filtered-other"))


OBSTRUCTION_STEPS = LEVELS | ALPHAS | SIZES | FILTERED
PROBE_STEPS = OBSTRUCTION_STEPS | frozenset("""
    launch bind inventory state children leaf role action parent bounds hit inspection selection
    layout recheck filter changed release finish readback
    pool preflight display-init displays display-bounds mirror mode-copy mode-size mode-pixels mode-release
    window-list window-rows window-release access-again pool-end shareable shareable-rows
    window-filter filter-geometry
""".split())


def obstruction(markers):
    """Only the first overlap and a fixed result of a later sample."""
    start = markers.index("window-rows") + 1 if "window-rows" in markers else 0
    first = markers[start:start+4]
    if (not start or len(first) != 4 or first[0] not in LEVELS or first[1] not in ALPHAS
            or first[2] not in SIZES or first[3] != "window-release"):
        return "unclassified"
    after = markers[start+4:]
    comparison = after[0] if after and after[0] in ("filtered-clear", "filtered-other") else "no-comparison"
    if (len(after) >= 4 and after[0] in LEVELS and after[1] in ALPHAS and after[2] in SIZES
            and after[3] == "filtered-contained"):
        comparison = after[3]
    return " ".join([*first[:3], comparison])


def metadata_result(status, stdout):
    lines = [line for line in stdout.split(b"\n") if line.startswith(b"TALOS_APPKIT_STAGE=")]
    match = re.fullmatch(rb"TALOS_APPKIT_STAGE=([a-z-]+)", lines[0]) if len(lines) == 1 else None
    stage = match[1].decode("ascii") if match else None
    markers = [s.decode("ascii") for s in re.findall(
        rb"^TALOS_APPKIT_ENTER=([a-z-]+)$", stdout, re.MULTILINE)]
    if stage == "containing-layer":
        raise ValueError(f"AppKit metadata probe stopped at {stage} ({obstruction(markers)})")
    if stage == "ready":
        require(not (set(markers) & OBSTRUCTION_STEPS),
                "AppKit metadata probe contradicted an earlier refusal")
    if stage not in STAGES:
        last = markers[-1] if markers else None
        step = last if last in PROBE_STEPS else "unknown"
        # Only report fixed classifications. A partial prefix or a marker
        # can never stand in for a single, complete final receipt.
        reason = {0: "missing result", 101: "test failure"}.get(status)
        if status < 0:
            reason = next((name for name in ("SIGABRT", "SIGBUS", "SIGILL", "SIGKILL", "SIGSEGV",
                                             "SIGTERM", "SIGTRAP") if getattr(signal, name, None) == -status),
                          "signal")
        raise ValueError(f"AppKit metadata probe ended during {step} ({reason or 'exit'})")
    require(status == 0 and stage == "ready", f"AppKit metadata probe stopped at {stage}")


def run_metadata_probe(binary, directory, *, timeout=40):
    """Confine cancellation to the test and its own not-yet-ready children."""
    cancelled = False

    def cancel(*_):
        nonlocal cancelled
        cancelled = True

    # Record interrupts even while Popen is returning the new group ID.
    # Keep the handlers until the child has been reaped.
    saved = {}
    try:
        for sig in (signal.SIGTERM, signal.SIGINT):
            saved[sig] = signal.signal(sig, cancel)
        name = "macos::ax::actions::screen::probe::isolated_appkit_metadata"
        with subprocess.Popen([binary, "--ignored", "--exact", name, "--nocapture"],
                              env={"TALOS_LOCAL_BUTTON_PROBE": "approved"}, cwd=directory,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              start_new_session=True) as child:
            try:
                end = time.monotonic() + timeout
                while not cancelled:
                    left = end - time.monotonic()
                    if left <= 0:
                        raise ValueError("AppKit metadata probe timed out")
                    try:
                        out, _ = child.communicate(timeout=min(left, 0.25))
                        break
                    except subprocess.TimeoutExpired:
                        continue
            finally:
                if child.returncode is None:
                    with suppress(ProcessLookupError):
                        os.killpg(child.pid, signal.SIGKILL)
                    child.wait(timeout=5)
    finally:
        for sig, previous in saved.items():
            signal.signal(sig, previous)
    if cancelled:
        raise KeyboardInterrupt
    metadata_result(child.returncode, out)


def metadata_probe(app, fixture, target):
    """One fresh AppKit child. Check the actual native selectors without reading pixels."""
    folder = app.parent / "probe"
    require(app.name == "actions-app" and not folder.exists() and target in (APPLE_SILICON, INTEL_MAC),
            "expected a fresh AppKit test directory")
    subprocess.run(["cargo", "test", "--locked", "--lib", "--no-run", "--no-default-features",
                    "--features", "macos-visual", "--target-dir", folder, "--target", target],
                   cwd=COMPUTER, env=os.environ | {"MACOSX_DEPLOYMENT_TARGET": "15.0",
                                                    "TALOS_APPKIT_METADATA": "test"},
                   timeout=300, check=True)
    binaries = [path for path in (folder / target / "debug/deps").glob("talos_computer_helper-*")
                if re.fullmatch("talos_computer_helper-[0-9a-f]{16}", path.name)]
    require(len(binaries) == 1 and binaries[0].is_file() and not binaries[0].is_symlink()
            and not app.is_symlink() and digest(app) == fixture, "expected local AppKit test binaries")
    run_metadata_probe(binaries[0], app.parent)
    print("PASS AppKit metadata and filter only, clicks=0 guard=0", flush=True)


def qualify(output, *, hosted=False, visual=False, full=False):
    require(not full or (visual and not hosted and "CI" not in os.environ
                         and "GITHUB_ACTIONS" not in os.environ),
            "full actions require both approvals in a disposable local login")
    targets = {"arm64": APPLE_SILICON, "x86_64": INTEL_MAC}
    machine = platform.machine()
    require(platform.system() == "Darwin" and machine in targets and os.getuid() != 0
            and (hosted or not (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"))),
            "requires a disposable macOS desktop")
    target = targets[machine]
    if hosted:
        verify_hosted(target, os.environ.get("SOURCE", ""), visual=visual)
    if target == INTEL_MAC:
        translated = subprocess.run(["/usr/sbin/sysctl", "-in", "sysctl.proc_translated"],
                                    capture_output=True, check=True, timeout=5)
        require(translated.stdout.strip() in (b"", b"0"), "requires a native Intel process")
    source = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    require(os.environ.get("SOURCE", source) == source and not subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=REPO), "expected an exact clean checkout")
    if hosted:
        verify_hosted(target, source, visual=visual)
        print("Hosted AppKit fixture only. No installed-host or physical device receipt.", flush=True)
    check_session(target, output, actions=True, visual=visual)
    feature = "macos-visual" if visual else "macos-actions"
    helper = COMPUTER / "target" / target / "release/talos-computer-helper"
    record = decode((output / f"{target}.json").read_bytes())
    require(record["source"] == source and record["feature"] == feature
            and digest(helper) == record["helper_sha256"]
            and check(output / record["asset"], target, helper, session=True, actions=True,
                      visual=visual) == record["sha256"],
            "wrong source, profile or local package")
    with TemporaryDirectory() as directory:
        app = Path(directory) / "actions-app"
        fixture_source = APP.with_name("visual-app.swift") if visual else APP
        subprocess.run(["/usr/bin/swiftc", fixture_source, "-o", app], check=True)
        subprocess.run([app, "--check"], check=True, timeout=10)
        fixture = digest(app)
        print(f"Source {source} macOS {platform.mac_ver()[0]} {target} fixture {fixture}", flush=True)
        if visual:
            from qualify_computer_buttons import MAC_CASES, exercise_buttons
        for case in MAC_CASES if visual else CASES:
            print(f"Checking {case}", flush=True)
            require(not helper.is_symlink() and digest(helper) == record["helper_sha256"]
                    and digest(app) == fixture, "modified local executable")
            if visual:
                if case == "click":
                    metadata_probe(app, fixture, target)
                    require(not app.is_symlink() and digest(app) == fixture and not helper.is_symlink()
                            and digest(helper) == record["helper_sha256"], "changed during preflight")
                exercise_buttons(app, helper, case)
            else:
                exercise(app, helper, case)
        if full:
            from qualify_computer_appkit import suite
            suite(app.parent, helper, record["helper_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--isolated-macos-desktop", action="store_true", required=True)
    parser.add_argument("--output", type=Path, required=True, help="new local candidate directory")
    parser.add_argument("--hosted-appkit", action="store_true",
                        help="use only the manual protected-main AppKit qualification job")
    parser.add_argument("--approve-local-buttons", action="store_true",
                        help="authorize the listed local observations and effects on the new two-button fixture")
    parser.add_argument("--approve-local-actions", action="store_true",
                        help="also authorize the local full fixture including process-directed key pairs")
    args = parser.parse_args()
    qualify(args.output.resolve(), hosted=args.hosted_appkit, visual=args.approve_local_buttons,
            full=args.approve_local_actions)
