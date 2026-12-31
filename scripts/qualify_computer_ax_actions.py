"""Opt-in AppKit test of a fresh macOS source build in a disposable login."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import platform
import re
import subprocess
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


def qualify(output, *, hosted=False, visual=False):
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
            and digest(helper) == record["helper_sha256"] and check(
                output / record["asset"], target, helper, session=True, actions=True) == record["sha256"],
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
                exercise_buttons(app, helper, case)
            else:
                exercise(app, helper, case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--isolated-macos-desktop", action="store_true", required=True)
    parser.add_argument("--output", type=Path, required=True, help="new local candidate directory")
    parser.add_argument("--hosted-appkit", action="store_true",
                        help="use only the manual protected-main AppKit qualification job")
    parser.add_argument("--approve-local-buttons", action="store_true",
                        help="authorize the listed local observations and effects on the new two-button fixture")
    args = parser.parse_args()
    qualify(args.output.resolve(), hosted=args.hosted_appkit, visual=args.approve_local_buttons)
