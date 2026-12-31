"""No-device controls for the hosted candidate handoff."""
from contextlib import nullcontext
from io import BytesIO
from itertools import product
import json
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from check_computer_notices import ACTION_FEATURES, TARGETS, WORKSPACE, notice_path
from check_computer_macos import check_pair
from check_computer_session import EXCHANGE, RUST, digest, exchange, inspect_candidate, inspect_candidates
import qualify_computer_desktop as desktop
from test_computer_fixture import APPLE_SILICON, INTEL_MAC, WINDOWS, build, check_intel_build, check_session


class SessionTests(unittest.TestCase):
    def linux_desktop(self):
        import runpy
        folder = WORKSPACE / "qualification/linux/actions"
        with patch.dict(sys.modules, {"full": SimpleNamespace(**runpy.run_path(str(folder / "full.py")))}):
            return SimpleNamespace(**runpy.run_path(str(folder / "desktop.py")))

    def test_desktop_needs_two_explicit_approvals_and_one_local_route(self):
        import runpy

        with patch("subprocess.Popen") as launch:
            desktop = self.linux_desktop()
            for route in ("x11", "wayland"):
                args = ["--isolated-linux-desktop", route, "--approve-local-images", "--approve-local-actions"]
                self.assertEqual(desktop.selection(args), route)
                for bad in ([], args[:-1], args[1:], args[:2] + args[3:], args + ["42"],
                            [args[0], "auto", *args[2:]], args + ["--helper", "file"]):
                    with self.assertRaises(SystemExit):
                        desktop.selection(bad)
            self.assertEqual(len(set(desktop.CASES)), 23)
            cases = runpy.run_path(str(WORKSPACE / "qualification/linux/actions/full.py"))["CASES"]
            self.assertEqual(desktop.CASES, tuple(case for case in cases if case != "lock"))
            launch.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_fresh_checkout_required_before_linux_desktop_handshake(self):
        import os

        desktop = self.linux_desktop()
        source = "a" * 40
        with (TemporaryDirectory() as td, patch.dict(os.environ, {"SOURCE": source}),
              patch("os.getuid", return_value=1000), patch("os.geteuid", return_value=1000),
              patch("subprocess.check_output", side_effect=[source.encode(), b""] * 4),
              patch("platform.machine", return_value="x86_64")):
            root = Path(td)
            (root / "computer").mkdir()
            with (patch.object(Path, "cwd", return_value=root),
                  patch.dict(desktop.qualify.__globals__, ROOT=root, COMPUTER=root / "computer",
                             connection=Mock(), claim_login=(claim := Mock()), check_session=(build := Mock()))):
                for path in (root / "target", root / "computer/target"):
                    path.mkdir()
                    with self.assertRaisesRegex(ValueError, "fresh pinned checkout"):
                        desktop.qualify("x11")
                    path.rmdir()
                    path.symlink_to(root / "missing")
                    with self.assertRaisesRegex(ValueError, "fresh pinned checkout"):
                        desktop.qualify("x11")
                claim.assert_not_called()
                build.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_linux_passive_child_never_receives_caller_environment(self):
        import os
        from check_computer_session import _passive_check

        with (patch.dict(os.environ, {"HOME": "private", "DISPLAY": "private", "TOKEN": "private"}),
              patch("subprocess.Popen", side_effect=RuntimeError("no launch")) as launch):
            for route, allowed in [(None, set()), ("x11", {"DISPLAY", "XDG_SESSION_TYPE"}),
                                   ("wayland", {"XDG_RUNTIME_DIR", "WAYLAND_DISPLAY", "XDG_SESSION_TYPE", "SWAYSOCK"})]:
                with self.assertRaisesRegex(RuntimeError, "no launch"):
                    _passive_check("helper", True, bool(route), route, reject=True)
                env = launch.call_args.kwargs["env"]
                self.assertEqual(set(env), allowed)
                self.assertNotIn("private", env.values())

    def test_desktop_only_forwards_a_local_bus_and_matching_display(self):
        desktop = self.linux_desktop()
        base = dict(DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus",
                    XDG_RUNTIME_DIR="/run/user/1000", HOME="private", OTHER="ignored")
        x11 = base | dict(XDG_SESSION_TYPE="x11", DISPLAY=":37")
        wayland = base | dict(XDG_SESSION_TYPE="wayland", WAYLAND_DISPLAY="wayland-1",
                              SWAYSOCK="/run/user/1000/sway-ipc.1000.123.sock")
        wrong = [dict(DBUS_SESSION_BUS_ADDRESS=value) for value in
                 ("unix:path=/tmp/bus", "tcp:host=example", "unix:path=/run/user/1000/bus;other")]
        wrong.extend({k: ""} for k in ("CI", "GITHUB_ACTIONS", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT",
                                        "SSH_CONNECTION", "SSH_TTY", "SSH_CLIENT", "WAYLAND_SOCKET",
                                        "AT_SPI_BUS_ADDRESS", "DBUS_SYSTEM_BUS_ADDRESS", "XAUTHORITY"))
        common = {"DBUS_SESSION_BUS_ADDRESS", "XDG_SESSION_TYPE"}
        for route, env, fields, conflicts in (
            ("x11", x11, {"DISPLAY"}, [{"WAYLAND_DISPLAY": ""}, {"SWAYSOCK": ""}, {"DISPLAY": ":00"},
                                      {"DISPLAY": ":65536"}, {"DISPLAY": "localhost:0"}, {"DISPLAY": ":0.0"}]),
            ("wayland", wayland, {"XDG_RUNTIME_DIR", "WAYLAND_DISPLAY", "SWAYSOCK"},
             [{"DISPLAY": ""}, {"WAYLAND_DISPLAY": "wayland-01"}, {"WAYLAND_DISPLAY": "/tmp/wayland-1"},
              {"SWAYSOCK": "/run/user/1000/sway-ipc.1000.1.sock"},
              {"SWAYSOCK": "/run/user/1000/sway-ipc.1001.123.sock"}]),
        ):
            self.assertEqual(desktop.connection(route, env, 1000), {k: env[k] for k in common | fields})
            for mismatch in wrong + conflicts + [{"XDG_SESSION_TYPE": "tty"}, {"XDG_RUNTIME_DIR": "/tmp/r"}]:
                with self.subTest(mismatch=mismatch), self.assertRaises(ValueError):
                    desktop.connection(route, env | mismatch, 1000)
            for uid in (0, 1001):
                with self.assertRaises(ValueError):
                    desktop.connection(route, env, uid)

    def test_desktop_checks_self_and_rejects_mixed_login_and_socket_state(self):
        import stat
        desktop = self.linux_desktop()
        env = dict(XDG_SESSION_TYPE="x11", DISPLAY=":37")
        directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=1000)
        socket = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o700, st_uid=1000)
        good = (b"Id=c3\nName=talos-qa\nClass=user\nUser=1000\nType=x11\nRemote=no\nActive=yes\nState=active\n"
                b"LockedHint=no\nSeat=seat0\nDisplay=:37\n")
        with (patch.object(Path, "resolve", autospec=True, side_effect=lambda path, **_: path),
              patch.object(Path, "lstat") as ls, patch("subprocess.check_output", return_value=good) as show,
              patch.dict(desktop.validate_login.__globals__, only_login=Mock())):
            ls.side_effect = [directory, socket, socket]
            desktop.validate_login(env, 1000, "c3")
            self.assertEqual(show.call_args.args[0][:4], ["/usr/bin/loginctl", "--no-pager", "show-session", "self"])
            self.assertEqual(show.call_args.kwargs["env"], {"LC_ALL": "C"})
            for bad in (b"", good + b"Active=yes\n", good.replace(b"Type=x11", b"Type=wayland"),
                        good.replace(b"c3", b"c4"), good.replace(b"talos-qa", b"user"),
                        good.replace(b"Remote=no", b"Remote=yes"), good.replace(b"Active=yes", b"Active=no"),
                        good.replace(b"LockedHint=no", b"LockedHint=yes"), good.replace(b":37", b":38")):
                ls.side_effect = [directory, socket, socket]
                show.return_value = bad
                with self.assertRaises(ValueError):
                    desktop.validate_login(env, 1000, "c3")
            show.reset_mock()
            for bad in (SimpleNamespace(st_mode=stat.S_IFLNK, st_uid=1000),
                        SimpleNamespace(st_mode=stat.S_IFSOCK, st_uid=0)):
                ls.side_effect = [directory, socket, bad]
                with self.assertRaises(ValueError):
                    desktop.validate_login(env, 1000, "c3")
            show.assert_not_called()

    def test_desktop_rejects_shared_reused_or_lingering_login(self):
        desktop = self.linux_desktop()
        good = [b"Sessions=c3", b"Linger=no", b"Display=c3"]
        manager = [b"Sessions=c3 1", *good[1:]]
        with patch.dict(desktop.only_login.__globals__, properties=(get := Mock())):
            for values in ([good], [manager, [b"Class=manager"]]):
                get.side_effect = values
                desktop.only_login(1000, "c3")
            for bad in ([[]], [[*good, b""]], [[good[0], b"Linger=yes", good[2]]],
                        [[*good[:2], b"Display=c5"]], [[b"Sessions=c3 c4 1", *good[1:]]],
                        [manager, [b"Class=user"]], [[b"Sessions=c3 c3", *good[1:]]]):
                get.side_effect = bad
                with self.assertRaises(ValueError):
                    desktop.only_login(1000, "c3")
        with (TemporaryDirectory() as td, patch.dict(desktop.claim_login.__globals__,
                                                    validate_login=Mock(), Path=Mock(return_value=Path(td)))):
            desktop.claim_login({}, 1000, "c3")
            with self.assertRaises(FileExistsError):
                desktop.claim_login({}, 1000, "c3")

    def test_desktop_binds_new_child_and_stops_on_withdrawal_or_guard_effect(self):
        desktop = self.linux_desktop()
        for failure in ("login", "changed", "pid", "guard", "early", "none"):
            target, helper = Mock(pid=4321), Mock()
            target.poll.return_value = None
            target.wait.return_value = 0
            target.stdout.read.return_value = b""
            target.stdin = BytesIO()
            env = dict(XDG_SESSION_TYPE="x11", DISPLAY=":37")
            app, binary = Path("local-gtk"), Path("helper")
            send = Mock(side_effect=[nullcontext(target), nullcontext(helper)])
            reads = ["READY 123 400 224 1" if failure == "pid" else "READY 4321 400 224 1",
                     "READBACK bad" if failure == "guard" else "READBACK expected"]
            validate = Mock(side_effect=[None, ValueError("login") if failure == "login" else None])
            exercise = Mock(return_value="expected")
            session = Mock()
            session.return_value.observations = set()
            if failure == "early":
                target.poll.return_value = 1
            with (self.subTest(failure=failure), patch("sys.stdout"),
                  patch.object(Path, "is_symlink", return_value=False),
                  patch.dict(desktop.suite.__globals__, CASES=("insert",), child=send, line=Mock(side_effect=reads),
                             validate_login=validate, exercise=exercise, Session=session,
                             digest=Mock(side_effect=["app", "app", "different" if failure == "changed" else "good"]))):
                with self.assertRaises(ValueError) if failure != "none" else nullcontext():
                    desktop.suite(env, 1000, "c3", app, binary, "good")
                self.assertEqual(send.call_args_list[0].args[0], [app, "--isolated"])
                self.assertNotIn("OTHER", send.call_args_list[0].args[1])
                if failure in ("guard", "none"):
                    self.assertEqual(send.call_count, 2)
                    self.assertEqual(send.call_args.args, ([binary, "--actions", "4321"], env, app.parent))
                    session.assert_called_once_with(helper, require_visual=True)
                    exercise.assert_called_once_with(target, session.return_value, "insert", 1)
                else:
                    self.assertEqual(send.call_count, 1)
                    session.assert_not_called()
                    exercise.assert_not_called()

    def test_producer_profiles_match_cross_platform_examples(self):
        import check_computer_session as check
        profiles = check.decode((WORKSPACE / "actions/profiles.json").read_bytes())
        self.assertEqual(check.CAPABILITIES, profiles["session"])
        self.assertEqual(check.SEMANTIC_ACTIONS, profiles["actions"])
        self.assertEqual(check.ACTION_CAPABILITIES, profiles["visual"])
        for suffix in profiles["invalid_suffixes"]:
            self.assertNotEqual(profiles["actions"] + suffix, profiles["visual"])

    def test_unexpected_exit_discloses_only_known_categories(self):
        import signal
        from qualify_computer_actions import exit_reason
        child = Mock()
        with patch("os.name", "posix"):
            for code, label in [(-signal.SIGABRT, "SIGABRT"), (-signal.SIGSEGV, "SIGSEGV"),
                                (-signal.SIGINT, "other signal"), (252, "other exit"), (1, "session error")]:
                child.wait.return_value = code
                self.assertEqual(exit_reason(child), label)
        with patch("os.name", "nt"):
            child.wait.return_value = -1073741819
            self.assertEqual(exit_reason(child), "access violation")
        child.stderr.read.assert_not_called()
        child.stdout.read.assert_not_called()

    def test_metadata_preflight_reports_fixed_categories_only(self):
        from qualify_computer_ax_actions import STAGES, metadata_result
        ready = b"TALOS_APPKIT_STAGE=ready\n"
        metadata_result(0, b"test output\n" + ready)
        for stage in STAGES - {"ready"}:
            with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "stopped at " + stage):
                metadata_result(0, b"TALOS_APPKIT_STAGE=" + stage.encode())
        for status, out in [(1, ready), (0, b""), (0, ready * 2), (0, b"TALOS_APPKIT_STAGE=private"),
                            (1, b"TALOS_APPKIT_STAGE=ready private"), (1, b"private"),
                            (0, ready + b"TALOS_APPKIT_STAGE=ready private"),
                            (0, b"TALOS_APPKIT_STAGE=\xff\n" + ready)]:
            with self.assertRaises(ValueError) as caught:
                metadata_result(status, out)
            self.assertNotIn("private", str(caught.exception))

    def test_appkit_native_markers_are_fixed_and_test_only(self):
        import re
        from qualify_computer_ax_actions import PROBE_STEPS
        actions = WORKSPACE / "src/macos/ax/actions"
        source = (actions / "screen.m").read_text()
        probe = (actions / "screen/probe.rs").read_text()
        stages = re.findall(r"TALOS_STAGE\(([0-9]+)\);", source)
        mapping = re.findall(r'([0-9]+) => "([a-z-]+)",', probe.split("// Matches the private C selector.")[0])
        self.assertTrue(stages)
        self.assertEqual(sorted(stages), sorted(key for key, _ in mapping))
        self.assertEqual(len(set(stages)), len(stages))
        self.assertTrue({value for _, value in mapping} <= PROBE_STEPS)
        self.assertIn("#else\n#define TALOS_STAGE(n) ((void)0)\n#endif", source)

    def test_appkit_overlap_codes_are_rejections_only_in_the_test_adapter(self):
        import re
        from qualify_computer_ax_actions import STAGES, metadata_result
        actions = WORKSPACE / "src/macos/ax/actions"
        source = (actions / "screen.m").read_text()
        selector = (actions / "screen/probe.rs").read_text().split("fn selection(")[1].split("fn inspect(")[0]
        names = ["OwnLayer", "ZeroAlpha", "ContainingLayer", "PartialLayer", "ContainingPeer"]
        codes = re.findall(r"Talos([A-Za-z]+)", source.split("enum TalosSelection {")[1].split("};")[0])
        self.assertEqual(codes[12:], names)
        diagnostics = re.findall(r"#ifdef TALOS_APPKIT_METADATA\n(.*?)#endif", source, re.DOTALL)
        for code, label in enumerate(names, 12):
            stage = re.sub(r"(?<!^)([A-Z])", r"-\1", label).lower()
            self.assertIn(f'{code} => "{stage}",', selector)
            self.assertIn(stage, STAGES)
            count = 4 if label == "ContainingLayer" else 2
            self.assertEqual(source.count("Talos" + label), count)
            self.assertEqual(sum(block.count("Talos" + label) for block in diagnostics), count)
            with self.assertRaisesRegex(ValueError, "stopped at " + stage):
                metadata_result(0, b"TALOS_APPKIT_STAGE=" + stage.encode())

    def test_containment_diagnostics_are_fixed_and_never_authorize(self):
        from qualify_computer_ax_actions import ALPHAS, LEVELS, SIZES, metadata_result
        for level, alpha, size in product(LEVELS, ALPHAS, SIZES):
            with self.subTest(level=level, alpha=alpha, size=size):
                first = ["window-rows", level, alpha, size, "window-release"]
                for suffix, expected in [(["filtered-clear"], "filtered-clear"),
                                         (["filtered-other"], "filtered-other"),
                                         ([level, alpha, size, "filtered-contained"], "filtered-contained"),
                                         (["test-private"], "no-comparison")]:
                    receipt = "".join(f"TALOS_APPKIT_ENTER={v}\n" for v in first + suffix)
                    receipt += "TALOS_APPKIT_STAGE=containing-layer\n"
                    with self.assertRaises(ValueError) as caught:
                        metadata_result(0, receipt.encode())
                    self.assertEqual(str(caught.exception),
                                     "AppKit metadata probe stopped at containing-layer "
                                     f"({level} {alpha} {size} {expected})")
        for i in range(1, 4):
            bad = ["window-rows", "other-level", "unit-alpha", "other-size", "window-release"]
            bad[i] = "test-private"
            receipt = "".join(f"TALOS_APPKIT_ENTER={v}\n" for v in bad)
            with self.assertRaisesRegex(ValueError, "containing-layer .*unclassified"):
                metadata_result(101, receipt.encode() + b"TALOS_APPKIT_STAGE=containing-layer\n")

    def test_metadata_progress_cannot_approve_or_reveal_a_free_form_stage(self):
        import signal
        from qualify_computer_ax_actions import OBSTRUCTION_STEPS, PROBE_STEPS, metadata_result
        marker = b"TALOS_APPKIT_ENTER="
        private = b"test-only-private-text"
        ready = b"TALOS_APPKIT_STAGE=ready\n"
        for step in PROBE_STEPS:
            out = marker + b"launch\n" + private + b"\n" + marker + step.encode() + b"\n"
            if step in OBSTRUCTION_STEPS:
                with self.assertRaisesRegex(ValueError, "contradicted"):
                    metadata_result(0, out + ready)
            else:
                metadata_result(0, out + ready)
            for status in (-signal.SIGABRT, 101, 0):
                with self.assertRaisesRegex(ValueError, f"during {step} ") as caught:
                    metadata_result(status, out)
                self.assertNotIn(private.decode(), str(caught.exception))
        with self.assertRaisesRegex(ValueError, "during unknown") as caught:
            metadata_result(1, marker + private + b"\n")
        self.assertNotIn(private.decode(), str(caught.exception))

    @unittest.skipIf(sys.platform == "win32", "POSIX private process group")
    def test_metadata_probe_reaps_only_its_own_group_on_interrupt_and_timeout(self):
        import signal
        import qualify_computer_ax_actions as ax
        for event in (None, signal.SIGINT, signal.SIGTERM, RuntimeError):
            original = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
            child = Mock(pid=57, returncode=None)

            def stalled(**_):
                if event is RuntimeError:
                    raise RuntimeError
                signal.getsignal(event)(event, None)
                raise subprocess.TimeoutExpired("probe", 1)

            child.communicate.side_effect = stalled
            expected = RuntimeError if event is RuntimeError else KeyboardInterrupt if event else ValueError
            with (self.subTest(event=event), patch.object(ax.subprocess, "Popen",
                  return_value=nullcontext(child)) as launch, patch.object(ax.os, "killpg") as kill,
                  self.assertRaises(expected)):
                if event == signal.SIGTERM:
                    kill.side_effect = ProcessLookupError
                ax.run_metadata_probe("fixture", "private", timeout=1 if event else 0)
            self.assertTrue(launch.call_args.kwargs["start_new_session"])
            kill.assert_called_once_with(57, signal.SIGKILL)
            child.wait.assert_called_once_with(timeout=5)
            self.assertEqual({sig: signal.getsignal(sig) for sig in original}, original)

    def test_visual_workflow_is_a_separate_manual_grant(self):
        text = (WORKSPACE.parent / ".github/workflows/qualify-computer-visual.yml").read_text()
        self.assertEqual(text.split("on:\n", 1)[1].splitlines()[0], "  workflow_dispatch:")
        for gate in ("default: false", "permissions:\n  contents: read", "github.ref_protected",
                     "inputs.approve_local_buttons == true", "github.event_name == 'workflow_dispatch'",
                     "github.ref == 'refs/heads/main'", "github.repository_id == '1492908369'",
                     "github.actor_id == '6157210'", "github.triggering_actor == 'wjhuang88'",
                     "persist-credentials: false", 'test "$RUNNER_ENVIRONMENT" = github-hosted',
                     "--hosted-appkit --approve-local-buttons"):
            self.assertIn(gate, text)
        for forbidden in ("-artifact@", "pull_request", "sudo", "secrets.", "--session"):
            self.assertNotIn(forbidden, text)
        passive = (WORKSPACE.parent / ".github/workflows/computer.yml").read_text()
        self.assertNotIn("--approve-local-buttons", passive)
        for entry in ("inputs.platform == 'x11'", "inputs.platform == 'macos'",
                      "--visual --output target/buttons", "run-container.sh buttons", "run-container.sh refusal"):
            self.assertIn(entry, text)
        self.assertEqual(text.count("inputs.approve_local_buttons == true"), 3)
        self.assertNotIn("run-container.sh buttons", passive)

    def test_only_linux_full_can_request_synthetic_input(self):
        workflows = WORKSPACE.parent / ".github/workflows"
        manual = (workflows / "qualify-computer-visual.yml").read_text()
        buttons, rest = manual.split("\n  linux-full:\n")
        full, mac = rest.split("\n  macos:\n")
        self.assertEqual(buttons.count("default: false"), 2)
        for job in (buttons, mac):
            self.assertIn("inputs.approve_local_actions == false", job)
            self.assertNotIn("APPROVE_LOCAL_ACTIONS", job)
        for token in ("github.event_name == 'workflow_dispatch'", "github.repository_id == '1492908369'",
                      "github.ref == 'refs/heads/main'", "github.ref_protected", "github.actor_id == '6157210'",
                      "github.triggering_actor == 'wjhuang88'", "inputs.platform == 'linux-full'",
                      "inputs.approve_local_buttons == true && inputs.approve_local_actions == true",
                      'test "$RUNNER_ENVIRONMENT" = github-hosted', 'test "$(git rev-parse HEAD)" = "$SOURCE"',
                      "persist-credentials: false", "--visual --output target/full",
                      "run-container.sh full", "run-container.sh sway", "sha256sum -c -"):
            self.assertIn(token, full)
        for target in ("x86_64-unknown-linux-musl", "aarch64-unknown-linux-musl"):
            self.assertEqual(full.count("target: " + target), 1)
        self.assertNotIn("approve_local_actions", (workflows / "computer.yml").read_text())

    def test_appkit_fixture_starts_once_without_a_dock_item(self):
        fixture = (WORKSPACE / "qualification/macos/visual-app.swift").read_text()
        start = fixture.split('case ["--isolated"]:', 1)[1]
        self.assertEqual(fixture.count("setActivationPolicy("), 1)
        self.assertLess(start.index("guard app.setActivationPolicy(.accessory)"),
                        start.index("let scene = Buttons()"))
        self.assertIn("app.activationPolicy() == .accessory", start)
        ready = fixture.split("func announce()", 1)[1].split("func command", 1)[0]
        for term in ("window.isMainWindow", "window.isKeyWindow", "window.isVisible", "NSApp.isActive",
                     "NSApp.activationPolicy() == .accessory", "window.level == .normal",
                     "window.firstResponder === button"):
            self.assertLess(ready.index(term), ready.index('event("READY'))
        for changed in ("presentationOptions", "window.level = .", "orderWindow(", "CGWindowList",
                        "CGEvent", "CGWarpMouseCursorPosition", "NSWorkspace", "NSRunningApplication",
                        ".setActivationPolicy(.regular)"):
            self.assertNotIn(changed, fixture)

    def test_appkit_bitmap_conversion_stays_between_live_checks(self):
        source = (WORKSPACE / "src/macos/ax/actions/screen.m").read_text()
        draw, capture = source.split("static bool draw_rgba(", 1)[1].split("bool talos_pixels(", 1)
        self.assertNotIn("SCScreenshotManager", draw)
        self.assertNotIn("talos_surface(", draw)
        self.assertEqual(source.count("CGContextDrawImage("), 1)
        self.assertEqual(capture.count("captureImageWithFilter:"), 1)
        self.assertEqual(capture.count("draw_rgba("), 1)
        cursor = 0
        for term in ("!current(s) || !authorized(context)", "captureImageWithFilter:",
                     "!retained || !current(s)", "draw_rgba(image, w, h, rgba, length) && current(s)"):
            cursor = capture.index(term, cursor) + len(term)

    def test_visual_app_requires_one_stable_window_after_launch(self):
        fixture = (WORKSPACE / "qualification/macos/visual-app.swift").read_text()
        run = fixture.split("func run()", 1)[1]
        self.assertLess(run.index("NSApp.delegate = self"), run.index("NSApp.run()"))
        launch, ready = fixture.split("func applicationDidFinishLaunching", 1)[1].split("func announce()", 1)
        self.assertEqual(fixture.count("makeKeyAndOrderFront("), 1)
        self.assertEqual(fixture.count("NSApp.activate("), 1)
        self.assertIn("window.makeKeyAndOrderFront(nil)", launch)
        self.assertIn("NSApp.activate(", launch)
        self.assertEqual(fixture.count('event("READY'), 1)
        prior, after = ready.split('event("READY', 1)
        for term in ("DispatchTime.now() < deadline", "NSApp.isRunning", "window.occlusionState.contains(.visible)",
                     "guard sample == nil else { exit(1) }", "window.windowNumber, window.frame, window.backingScaleFactor",
                     "sample == nil || sample == current", "remaining -= 1", "announced = true"):
            self.assertIn(term, prior)
        self.assertIn("guard announced else { exit(1) }", after)
        self.assertNotIn("announce()", after)

    def test_manual_macos_jobs_select_one_declared_system_per_architecture(self):
        workflow = (WORKSPACE.parent / ".github/workflows/qualify-computer-visual.yml").read_text()
        mac = workflow.split("\n  macos:\n")[1]
        self.assertIn("(inputs.platform == 'macos' || inputs.platform == 'macos-26') &&\n"
                      "      inputs.approve_local_buttons == true", mac)
        self.assertEqual(mac.count("          - baseline: "), 2)
        for cpu, suffix in [(APPLE_SILICON, ""), (INTEL_MAC, "-intel")]:
            self.assertIn(f"          - baseline: macos-15{suffix}\n"
                          f"            comparison: macos-26{suffix}\n"
                          f"            target: {cpu}\n", mac)
        self.assertIn("inputs.platform == 'macos-26' && matrix.comparison || matrix.baseline", mac)
        self.assertIn("inputs.platform == 'macos-26' && '26' || '15'", mac)
        self.assertIn('test "${version%%.*}" = "$MACOS_MAJOR"', mac)
        self.assertLess(mac.index("sw_vers -productVersion"), mac.index("qualify_computer_ax_actions.py"))
        self.assertEqual(mac.count("--approve-local-buttons"), 1)

    def test_visual_readback_checks_mask_color_orientation_and_png_integrity(self):
        from qualify_computer_buttons import verify_mask

        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name+data))

        areas = [(4, 8, 32, 32), (48, 96, 72, 124)]
        raw = bytearray((3*200+1)*150)
        raw[20*601+1+11*3+2] = 255
        raw[110*601+1+54*3+1] = 255

        def image(pixels):
            return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 200, 150, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(pixels, level=0)) + chunk(b"IEND", b""))

        png = image(raw)
        verify_mask(png, 200, 150, areas)
        for wrong in (png[:-1], png+b"!", png[:32]+b"!!"+png[34:], image(raw + b"\0"),
                      image(b"\0"*len(raw)), image(b"\0\xff"+raw[2:])):
            with self.assertRaises(ValueError):
                verify_mask(wrong, 200, 150, areas)
        with self.assertRaises(ValueError):
            verify_mask(png, 200, 150, areas[::-1])

    def test_button_denial_never_sends_observe_or_gesture(self):
        from qualify_computer_buttons import drive
        client = Mock()
        self.assertEqual(drive(client, Mock(), "deny", 400, 232, 1, []), 0)
        self.assertEqual(client.mock_calls, [call.stop()])

    def test_visual_artifacts_are_bound_to_the_build_profile(self):
        from check_computer_session import VISUAL_FEATURES, inspect_visual
        env = dict(SOURCE="a" * 40, GITHUB_RUN_ID="9", GITHUB_RUN_ATTEMPT="1")
        with (TemporaryDirectory() as temp, patch.dict("os.environ", env),
              patch("check_computer_session.inspect_candidate") as check):
            root = Path(temp)
            for target in VISUAL_FEATURES:
                with self.assertRaises(ValueError):
                    inspect_visual("kit", root)
                (root / f"computer-visual-{target}-1").mkdir()
            inspect_visual("kit", root)
            self.assertEqual(check.call_count, len(VISUAL_FEATURES))
            self.assertTrue(all(args.kwargs == {"actions": True, "visual": True}
                                for args in check.call_args_list))
            (root / "computer-visual-unexpected-1").mkdir()
            with self.assertRaises(ValueError):
                inspect_visual("kit", root)
        with self.assertRaises(ValueError):
            check_session(WINDOWS, actions=True, visual=True)

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_private_seat_rejects_a_checkout_before_any_operation(self):
        import os
        import runpy
        path = WORKSPACE / "qualification/linux/actions/seat.py"
        # Keep only the dependencies for loading the driver. Even the
        # opt-in form must refuse here before reading the login or display.
        modules = {name: Mock() for name in ("driver", "buttons")}
        with (patch.dict(sys.modules, modules), patch("subprocess.Popen") as child,
              patch("os.getuid", return_value=1000), patch("os.geteuid", return_value=1000),
              patch.dict(os.environ, {"HOME": "/home/fixture"}, clear=True)):
            for case in ("x11", "wayland", "x11-buttons", "x11-exit", "wayland-exit"):
                with (self.subTest(case=case), patch.object(sys, "argv", [str(path), "--approve-isolated-seat", case]),
                      self.assertRaisesRegex(ValueError, "expected private QEMU fixture")):
                    runpy.run_path(str(path), run_name="__main__")
            for args in ([], ["x11"], ["--approve-isolated-seat", "x11", "42"]):
                with patch.object(sys, "argv", [str(path), *args]), self.assertRaises(SystemExit) as error:
                    runpy.run_path(str(path), run_name="__main__")
                self.assertEqual(error.exception.code, 2)
            clock_gate = runpy.run_path(str(path))["before_expiry"]
            for elapsed in (0, 9.99, 10, 30, -1):
                with patch("time.monotonic", side_effect=[0, elapsed]):
                    if 0 <= elapsed < 10:
                        with clock_gate():
                            pass
                    else:
                        with self.assertRaisesRegex(ValueError, "timing evidence"), clock_gate():
                            pass
            child.assert_not_called()
            for module in modules.values():
                self.assertEqual(module.mock_calls, [])

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_extended_seat_requires_both_grants_and_a_dedicated_boot(self):
        import runpy

        folder = WORKSPACE / "qualification/linux/actions"
        path = folder / "seat_full.py"
        modules = {name: Mock() for name in ("driver", "buttons", "full")}
        with (patch.dict(sys.modules, modules), patch("subprocess.Popen") as process):
            seat = SimpleNamespace(**runpy.run_path(str(folder / "seat.py")))
            sys.modules["seat"] = seat
            grants = ["--approve-isolated-seat", "--approve-local-actions"]
            for args in ([], grants, ["x11-full"], [grants[0], "x11-full"], [grants[1], "x11-full"],
                         [*grants, "x11-full", "42"], [*reversed(grants), "x11-full"]):
                with patch.object(sys, "argv", [str(path), *args]), self.assertRaises(SystemExit) as error:
                    runpy.run_path(str(path), run_name="__main__")
                self.assertEqual(error.exception.code, 2)
            for case in ("x11-full", "x11-full-exit", "wayland-full", "wayland-full-exit"):
                with (patch.object(sys, "argv", [str(path), *grants, case]),
                      self.assertRaisesRegex(ValueError, "isolated guest launcher")):
                    runpy.run_path(str(path), run_name="__main__")
                with self.assertRaisesRegex(ValueError, "unknown seat case"):
                    seat.guest(case)
            for case in ("x11", "wayland", "x11-buttons", "x11-exit", "wayland-exit", "unknown"):
                with self.assertRaisesRegex(ValueError, "unknown seat case"):
                    seat.guest(case, full=True)
            process.assert_not_called()
            for module in modules.values():
                self.assertEqual(module.mock_calls, [])

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_visual_seat_denial_uses_one_binding_per_session(self):
        import runpy

        folder = WORKSPACE / "qualification/linux/actions"
        modules = {name: Mock() for name in ("driver", "buttons", "full")}
        with (patch.dict(sys.modules, modules), patch("subprocess.Popen") as process):
            sys.modules["seat"] = SimpleNamespace(**runpy.run_path(str(folder / "seat.py")))
            driver = runpy.run_path(str(folder / "seat_full.py"))
            operations = ("observe", "click", "scroll", "type_text", "press_key")
            self.assertEqual(driver["OPERATIONS"], operations)
            app = object()
            sessions = [Mock(window={"window": n}) for n in range(5)]
            clients = Mock(side_effect=[nullcontext(s) for s in sessions])
            withdraw = Mock(return_value=nullcontext())
            observe = Mock(side_effect=[1, 2, 3, 4])
            finish = Mock()
            with patch.dict(driver["operation"].__globals__, {
                    "application": Mock(return_value=nullcontext(app)), "client": clients,
                    "withdrawn": withdraw, "observe": observe, "finish": finish}):
                driver["deny"]("wayland", "seat-back")
                with self.assertRaisesRegex(ValueError, "unknown gesture"):
                    driver["operation"](sessions[0], "wrong")
            withdraw.assert_called_once_with("seat-back")
            self.assertEqual([c.args[0] for c in observe.call_args_list], sessions[1:])
            for s, command in zip(sessions, (
                    {"observe": sessions[0].window},
                    {"click": {"target": {"pixel": dict(observation=1, x=200, y=28)}}},
                    {"scroll": dict(target={"pixel": dict(observation=2, x=200, y=120)}, horizontal=2, vertical=0)},
                    {"type_text": dict(observation=3, text="中文🦀")},
                    {"press_key": dict(observation=4, key="enter")}), strict=True):
                self.assertEqual(s.mock_calls, [call.call(command, error="stale_target"), call.stop(close=False)])
            finish.assert_called_once_with(app, "0 0 0 0 5 0 0 0")
            process.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_x11_counter_includes_first_connection_until_last_close(self):
        from contextlib import contextmanager
        import runpy

        events = []

        @contextmanager
        def count(n):
            events.append(("start", n))
            yield
            events.append("stop")

        @contextmanager
        def client(*_):
            events.append("open")
            yield Mock()
            events.append("close")

        folder = WORKSPACE / "qualification/linux/actions"
        with (patch.dict(sys.modules, {k: Mock() for k in ("driver", "buttons", "full")}),
              patch("subprocess.Popen") as process):
            sys.modules["seat"] = SimpleNamespace(**runpy.run_path(str(folder / "seat.py")))
            driver = runpy.run_path(str(folder / "seat_full.py"))
            with patch.dict(driver["operation"].__globals__, {
                    "application": Mock(return_value=nullcontext(object())), "client": client,
                    "read_count": count, "observe": Mock(), "withdrawn": Mock(return_value=nullcontext()),
                    "finish": Mock(side_effect=lambda *_: events.append("readback"))}):
                driver["deny"]("x11", "hint")
            self.assertEqual(events, [("start", 4)] + ["open"] * 5 + ["readback"] + ["close"] * 5 + ["stop"])
            process.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux fixture")
    def test_seat_guards_reject_another_boot_or_display_before_launch(self):
        import os
        import runpy
        path = WORKSPACE / "qualification/linux/actions/seat.py"
        env = dict(HOME="/home/fixture", GDK_BACKEND="x11", GTK_A11Y="atspi",
                   XDG_SESSION_TYPE="x11", XDG_RUNTIME_DIR="/run/user/1000",
                   XDG_SESSION_ID="c1", DBUS_SESSION_BUS_ADDRESS="unix:path=/tmp/new",
                   DISPLAY=":37")
        files = {"/etc/hostname": "fixture", "/sys/class/dmi/id/sys_vendor": "QEMU",
                 "/sys/class/tty/tty0/active": "tty1", "/proc/cmdline": "talos.test=seat-x11"}
        modules = {name: Mock() for name in ("driver", "buttons")}
        with (patch.dict(sys.modules, modules), patch("subprocess.Popen") as child,
              patch("os.getuid", return_value=1000), patch("os.geteuid", return_value=1000)):
            guest = runpy.run_path(str(path))["guest"]
            guest.__globals__["__file__"] = "/fixture/seat.py"
            for marker, change, reason in [
                ("", {}, "private QEMU"), ("talos.test=seat-wayland", {}, "private QEMU"),
                ("talos.test=seat-x11 talos.test=seat-x11", {}, "private QEMU"),
                ("talos.test=seat-x11", {"HOME": "/home/user"}, "private QEMU"),
                ("talos.test=seat-x11", {"DBUS_SYSTEM_BUS_ADDRESS": "unix:path=/tmp/other"}, "private QEMU"),
                ("talos.test=seat-x11", {"DBUS_SESSION_BUS_ADDRESS": "unix:path=/tmp/a;unix:path=/tmp/b"},
                 "one local bus"),
                ("talos.test=seat-x11", {"WAYLAND_DISPLAY": "wayland-1"}, "unexpected display"),
                ("talos.test=seat-x11", {"DISPLAY": ":0"}, "unexpected display"),
            ]:
                files["/proc/cmdline"] = marker
                with (self.subTest(marker=marker, change=change), patch.dict(os.environ, env | change, clear=True),
                      patch.object(Path, "read_text", lambda p: files[str(p)]),
                      patch.object(Path, "iterdir", lambda p: iter({"/sys/class/net": [Path("lo")],
                                                                    "/sys/class/block": []}[str(p)])),
                      self.assertRaisesRegex(ValueError, reason)):
                    guest("x11")
            for platform, change, reason in [
                ("x11", {"SWAYSOCK": "/run/user/1000/sway-ipc.1000.3.sock"}, "mixed display"),
                ("x11", {"XAUTHORITY": ""}, "display authority"),
                ("wayland", {}, "private Sway"),
                ("wayland", {"SWAYSOCK": "/tmp/sway-ipc.1000.3.sock"}, "private Sway"),
                ("wayland", {"SWAYSOCK": "/run/user/1000/sway-ipc.1001.3.sock"}, "private Sway"),
            ]:
                case = platform + "-full"
                files["/proc/cmdline"] = "talos.test=seat-" + case
                base = env | dict(GDK_BACKEND=platform, XDG_SESSION_TYPE=platform)
                if platform == "wayland":
                    del base["DISPLAY"]
                    base["WAYLAND_DISPLAY"] = "wayland-1"
                with (self.subTest(case=case, change=change), patch.dict(os.environ, base | change, clear=True),
                      patch.object(Path, "read_text", lambda p: files[str(p)]),
                      patch.object(Path, "iterdir", lambda p: iter({"/sys/class/net": [Path("lo")],
                                                                    "/sys/class/block": []}[str(p)])),
                      self.assertRaisesRegex(ValueError, reason)):
                    guest(case, full=True)
            child.assert_not_called()
            for module in modules.values():
                self.assertEqual(module.mock_calls, [])

    def test_semantic_workflow_exercises_only_matching_manual_source_builds(self):
        workflow = WORKSPACE.parent / ".github/workflows/qualify-computer-semantic.yml"
        text = workflow.read_text()
        self.assertEqual(text.split("on:\n", 1)[1].splitlines()[0], "  workflow_dispatch:")
        self.assertIn("permissions:\n  contents: read", text)
        for gate in ("github.event_name == 'workflow_dispatch'", "github.ref_protected",
                     "github.ref == 'refs/heads/main'", "github.repository_id == '1492908369'",
                     "github.actor_id == '6157210'", "github.triggering_actor == 'wjhuang88'",
                     "persist-credentials: false", 'test "$RUNNER_ENVIRONMENT" = github-hosted'):
            self.assertEqual(text.count(gate), 2, gate)
        for target in ACTION_FEATURES.keys() - {WINDOWS}:
            self.assertEqual(text.count("target: " + target), 1)
        for forbidden in ("-artifact@", "pull_request", "--visual", "--session", "sudo", "secrets."):
            self.assertNotIn(forbidden, text)
        self.assertIn("--isolated-macos-desktop", text)
        self.assertIn("--hosted-appkit", text)
        self.assertIn("scripts/test_computer_fixture.py", text)
        self.assertIn("run-container.sh x11", text)
        self.assertIn("run-container.sh wayland", text)
        launcher = (WORKSPACE / "qualification/linux/actions/run-container.sh").read_text()
        for token in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges",
                      "GITHUB_WORKFLOW_REF", "GITHUB_WORKFLOW_SHA", ".helper_sha256 == $digest"):
            self.assertIn(token, launcher)

    @unittest.skipUnless(sys.platform == "linux" and shutil.which("jq"), "requires the Linux launcher tools")
    def test_linux_semantic_launcher_checks_before_and_after_the_container(self):
        # A private PATH prevents a test fixture from ever invoking a real Docker client.
        with TemporaryDirectory() as name:
            base = Path(name)
            launcher = Path("computer/qualification/linux/actions/run-container.sh")
            (base / launcher.parent).mkdir(parents=True)
            shutil.copyfile(WORKSPACE.parent / launcher, base / launcher)
            for utility in ("dirname", "uname", "sha256sum", "cut", "jq", "mktemp", "timeout", "rm", "rmdir"):
                (base / utility).symlink_to(shutil.which(utility))
            source = "ab" * 20
            target = subprocess.check_output(["uname", "-m"], text=True).strip() + "-unknown-linux-musl"
            helper = base / "computer/target" / target / "release/talos-computer-helper"
            helper.parent.mkdir(parents=True)
            helper.write_bytes(b"dummy")
            helper.chmod(0o700)
            receipt = base / "target/semantic" / (target + ".json")
            receipt.parent.mkdir(parents=True)
            fields = dict(feature="linux-actions", source=source, target=target,
                          run="31", attempt="2", helper_sha256=digest(helper))
            env = dict(PATH=name, TMPDIR=name, RUNNER_ENVIRONMENT="github-hosted",
                       GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REPOSITORY_ID="1492908369",
                       GITHUB_ACTOR_ID="6157210", GITHUB_TRIGGERING_ACTOR="wjhuang88",
                       GITHUB_WORKFLOW_REF=("wjhuang88/talos-plugins/.github/workflows/"
                                            "qualify-computer-semantic.yml@refs/heads/main"),
                       GITHUB_WORKFLOW_SHA=source, SOURCE=source, GITHUB_REF="refs/heads/main",
                       GITHUB_REF_PROTECTED="true", GITHUB_SHA=source, COMPUTER_TARGET=target,
                       GITHUB_RUN_ID="31", GITHUB_RUN_ATTEMPT="2", HELPER=str(helper))
            git = base / "git"
            git.write_text("""#!/bin/bash
case $1 in
    rev-parse) echo "$SOURCE" ;;
    status) if [[ $MODE == error ]]; then exit 1; elif [[ $MODE == dirty ]]; then echo change; fi ;;
    diff) exit 0 ;;
    *) exit 1 ;;
esac
""")
            docker = base / "docker"
            docker.write_text("""#!/bin/bash
echo "$@" >> calls
[[ $1 == run && $2 == --cidfile ]] || exit 1
printf '%064d' 1 > "$3"
if [[ $MODE == timeout ]]; then exit 124; fi
if [[ $MODE == mutate ]]; then echo changed >> "$HELPER"; fi
""")
            git.chmod(0o700)
            docker.chmod(0o700)

            def launch(display="x11", mode="", data=fields, **override):
                calls = base / "calls"
                calls.write_text("")
                receipt.write_text(json.dumps(data))
                result = subprocess.run(["/bin/bash", launcher, display], cwd=base,
                                        env=env | override | {"MODE": mode}, capture_output=True, timeout=10)
                self.assertFalse(list(base.glob("tmp.*")))
                return result.returncode, calls.read_text().splitlines()

            for display in ("x11", "wayland"):
                code, calls = launch(display)
                self.assertEqual((code, len(calls)), (0, 1))
                self.assertTrue(calls[0].endswith("desktop:local " + display))
                self.assertEqual(calls[0].count(":ro "), 4)
            for bad in ([{"mode": "error"}, {"mode": "dirty"}, {"display": "unknown"}]
                        + [{key: "wrong"} for key in env if key.startswith(("GITHUB_", "RUNNER_"))]
                        + [{"data": fields | {key: "wrong"}} for key in fields]):
                with self.subTest(bad=bad):
                    code, calls = launch(**bad)
                    self.assertNotEqual(code, 0)
                    self.assertEqual(calls, [])
            receipt = base / "target/buttons" / (target + ".json")
            receipt.parent.mkdir(parents=True)
            approved = dict(GITHUB_WORKFLOW_REF=env["GITHUB_WORKFLOW_REF"].replace("semantic", "visual"),
                            APPROVE_LOCAL_BUTTONS="true", display="buttons",
                            data=fields | {"feature": "linux-visual"})
            code, calls = launch(**approved)
            self.assertEqual((code, len(calls)), (0, 1))
            self.assertTrue(calls[0].endswith("desktop:local buttons"))
            self.assertEqual(calls[0].count(":ro "), 7)
            code, calls = launch(**(approved | {"display": "refusal"}))
            self.assertEqual((code, len(calls)), (0, 1))
            self.assertTrue(calls[0].endswith("desktop:local refusal"))
            self.assertEqual(calls[0].count(":ro "), 4)
            self.assertNotEqual(launch(**(approved | {"display": "refusal", "APPROVE_LOCAL_BUTTONS": ""}))[0], 0)
            for invalid in [{"GITHUB_WORKFLOW_REF": env["GITHUB_WORKFLOW_REF"]}, {"display": "x11"},
                            {"APPROVE_LOCAL_BUTTONS": ""}, {"APPROVE_LOCAL_BUTTONS": "false"},
                            {"data": fields}, {"data": approved["data"] | {"helper_sha256": "f"*64}}]:
                code, calls = launch(**(approved | invalid))
                self.assertNotEqual(code, 0)
                self.assertEqual(calls, [])
            receipt = base / "target/full" / (target + ".json")
            receipt.parent.mkdir(parents=True)
            for display in ("full", "sway"):
                full = approved | dict(display=display, APPROVE_LOCAL_ACTIONS="true")
                code, calls = launch(**full)
                self.assertEqual((code, len(calls)), (0, 1))
                self.assertTrue(calls[0].endswith("desktop:local " + display))
                self.assertIn("--ulimit core=0", calls[0])
                self.assertEqual(calls[0].count(":ro "), 7)
                for invalid in ({"APPROVE_LOCAL_ACTIONS": ""}, {"APPROVE_LOCAL_BUTTONS": "false"},
                                {"GITHUB_WORKFLOW_REF": env["GITHUB_WORKFLOW_REF"]},
                                {"GITHUB_REF_PROTECTED": "false"}, {"RUNNER_ENVIRONMENT": "self-hosted"},
                                {"data": fields}, {"data": full["data"] | {"attempt": "3"}},
                                {"data": full["data"] | {"helper_sha256": "f"*64}}):
                    with self.subTest(display=display, invalid=invalid):
                        code, calls = launch(**(full | invalid))
                        self.assertNotEqual(code, 0)
                        self.assertEqual(calls, [])
            receipt = base / "target/semantic" / (target + ".json")
            code, calls = launch(mode="timeout")
            self.assertEqual(code, 124)
            self.assertEqual(calls[1:], ["rm -f " + "1".zfill(64)])
            self.assertNotEqual(launch(mode="mutate")[0], 0)

    def test_full_appkit_requires_both_local_approvals(self):
        import qualify_computer_ax_actions as ax
        for visual, hosted, env in [(False, False, {}), (True, True, {}), (True, False, {"CI": ""}),
                                    (True, False, {"GITHUB_ACTIONS": "true"})]:
            with (self.subTest(visual=visual, hosted=hosted, env=env),
                  patch.dict("os.environ", env, clear=True),
                  patch.object(ax, "check_session") as build,
                  self.assertRaisesRegex(ValueError, "both approvals")):
                ax.qualify(Path("unused"), hosted=hosted, visual=visual, full=True)
            build.assert_not_called()

    def test_appkit_key_receipts_and_readback_are_independent(self):
        import qualify_computer_appkit as mac
        for output, good in [
            (b"DOWN tab 1\nUP tab 1\n", True),
            (b"DOWN tab 1\n", False),
            (b"DOWN tab 1\nUP tab 2\n", False),
            (b"DOWN tab 1\nUP left 1\n", False),
            (b"UP tab 1\nDOWN tab 1\n", False),
        ]:
            with (self.subTest(output=output),
                  nullcontext() if good else self.assertRaises(ValueError)):
                mac.pair(SimpleNamespace(stdout=BytesIO(output)), "tab", 1)
        for row, status, good in [(mac.PAIR, 0, True), (mac.ZERO, 0, False), (mac.PAIR, 1, False),
                                  ("0 1 0 0 5 1 1 0", 0, False), (mac.PAIR + "\nextra", 0, False)]:
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(f"READBACK {row}\n".encode()),
                                  wait=Mock(return_value=status))
            with (self.subTest(row=row, status=status),
                  nullcontext() if good else self.assertRaises(ValueError)):
                mac.finish(app, mac.PAIR)

    def test_appkit_ambiguous_actions_stop_without_another_request(self):
        import qualify_computer_appkit as mac
        for case in ("ignore-scroll", "wrong-key", "ignore-up", "lost"):
            app = Mock()
            app.stdout = BytesIO(b"DOWN enter 1\nUP enter 1\n")
            client = Mock()
            client.child.wait.return_value = 1
            client.child.stdout = BytesIO()
            with (self.subTest(case=case), patch.object(mac, "change"),
                  patch.object(mac, "observe", return_value="observation")):
                result = mac.exercise(app, client, case, 232, 2)
                client.stop.assert_not_called()
                if case == "lost":
                    client.discard.assert_called_once_with({"press_key": dict(observation="observation", key="enter")})
                    client.child.kill.assert_called_once()
                    client.call.assert_not_called()
                else:
                    client.discard.assert_not_called()
                    client.call.assert_called_once()
                    self.assertEqual(client.call.call_args.kwargs, {"error": "indeterminate"})
                self.assertEqual(result, "0 0 0 1 5 0 0 0" if case == "ignore-scroll" else mac.PAIR)

    def test_full_appkit_covers_all_eight_pairs_on_fresh_images(self):
        import qualify_computer_appkit as mac
        app = Mock()
        app.stdout = BytesIO(b"INVOKED 1\nINVOKED 2\n" + b"".join(
            f"DOWN {key} {i}\nUP {key} {i}\n".encode() for i, key in enumerate(mac.KEYS, 1)))
        client = Mock()
        client.call.return_value = {"completed": {}}
        client.observe.return_value = ("button", "edit")
        with patch.object(mac, "observe", side_effect=range(10)) as observe:
            self.assertEqual(mac.exercise(app, client, "all", 232, 2), "2 0 1 1 7 8 8 2")
            self.assertEqual(observe.call_count, 10)
            self.assertEqual(observe.call_args.args, (client, 800, 464, 2,
                [(56, 124, 312, 204), (448, 124, 704, 204), (56, 252, 744, 300)]))
        commands = [c.args[0] for c in client.call.call_args_list]
        self.assertEqual([c["press_key"] for c in commands if "press_key" in c],
                         [dict(observation=i, key=k) for i, k in enumerate(mac.KEYS, 2)])
        self.assertEqual(commands[1], {"click": {"target": {"pixel": dict(observation=0, x=184, y=164)}}})
        self.assertEqual(commands[-1], {"set_value": dict(target="edit", value="目标✓")})
        client.stop.assert_called_once_with()

    def test_ax_driver_rejects_hosted_desktops_and_other_platforms_before_build(self):
        import qualify_computer_ax_actions as ax
        with patch.object(ax, "check_session") as build:
            for system, machine, env in [("Darwin", "arm64", {"CI": "true"}),
                                         ("Darwin", "x86_64", {"GITHUB_ACTIONS": "true"}),
                                         ("Darwin", "i386", {}), ("Linux", "arm64", {})]:
                with (self.subTest(system=system, machine=machine, env=env),
                      patch.object(ax.platform, "system", return_value=system),
                      patch.object(ax.platform, "machine", return_value=machine),
                      patch.object(ax.os, "getuid", create=True, return_value=501),
                      patch.dict("os.environ", env, clear=True), self.assertRaises(ValueError)):
                    ax.qualify(Path("unused"))
            build.assert_not_called()

    def test_ax_hosted_identity_must_match_the_manual_job(self):
        import qualify_computer_ax_actions as ax
        source = "ab" * 20
        env = dict(
            CI="true", GITHUB_ACTIONS="true", GITHUB_REPOSITORY_ID="1492908369",
            GITHUB_REPOSITORY="wjhuang88/talos-plugins", GITHUB_ACTOR_ID="6157210",
            GITHUB_TRIGGERING_ACTOR="wjhuang88", GITHUB_EVENT_NAME="workflow_dispatch",
            GITHUB_REF="refs/heads/main", GITHUB_REF_PROTECTED="true",
            GITHUB_WORKFLOW_REF=("wjhuang88/talos-plugins/.github/workflows/"
                                 "qualify-computer-semantic.yml@refs/heads/main"),
            GITHUB_SHA=source, GITHUB_WORKFLOW_SHA=source, SOURCE=source, GITHUB_RUN_ID="44",
            GITHUB_RUN_ATTEMPT="1", RUNNER_OS="macOS", RUNNER_ENVIRONMENT="github-hosted")
        for cpu, target in [("ARM64", APPLE_SILICON), ("X64", INTEL_MAC)]:
            env.update(RUNNER_ARCH=cpu, COMPUTER_TARGET=target)
            with patch.dict("os.environ", env, clear=True):
                ax.verify_hosted(target, source)
                with self.assertRaises(ValueError):
                    ax.verify_hosted(target, source, visual=True)
                workflow = env["GITHUB_WORKFLOW_REF"].replace("semantic", "visual")
                with patch.dict("os.environ", GITHUB_WORKFLOW_REF=workflow):
                    with self.assertRaises(ValueError):
                        ax.verify_hosted(target, source, visual=True)
                    for major in ("15", "26"):
                        with (self.subTest(cpu=cpu, version=major),
                              patch.object(ax.platform, "mac_ver", return_value=(major + ".1", (), "")),
                              patch.dict("os.environ", MACOS_MAJOR=major)):
                            with self.assertRaises(ValueError):
                                ax.verify_hosted(target, source, visual=True)
                            with patch.dict("os.environ", APPROVE_LOCAL_BUTTONS="true"):
                                ax.verify_hosted(target, source, visual=True)
                                with self.assertRaises(ValueError):
                                    ax.verify_hosted(target, source)
                                for wrong in ("", "27", "15" if major == "26" else "26"):
                                    with (patch.dict("os.environ", MACOS_MAJOR=wrong),
                                          self.assertRaises(ValueError)):
                                        ax.verify_hosted(target, source, visual=True)
                    with (patch.dict("os.environ", APPROVE_LOCAL_BUTTONS="true", MACOS_MAJOR="27"),
                          patch.object(ax.platform, "mac_ver", return_value=("27.1", (), "")),
                          self.assertRaises(ValueError)):
                        ax.verify_hosted(target, source, visual=True)
                with self.assertRaises(ValueError):
                    ax.verify_hosted(target, "c" * 40)
            for key in env:
                for wrong in ["", "unexpected"]:
                    with (self.subTest(cpu=cpu, key=key, wrong=wrong),
                          patch.dict("os.environ", env | {key: wrong}, clear=True),
                          self.assertRaises(ValueError)):
                        ax.verify_hosted(target, source)
        with (patch.object(ax.platform, "system", return_value="Darwin"),
              patch.object(ax.platform, "machine", return_value="arm64"),
              patch.object(ax.os, "getuid", create=True, return_value=501),
              patch.dict("os.environ", {}, clear=True),
              patch.object(ax, "check_session") as build, self.assertRaises(ValueError)):
            ax.qualify(Path("unused"), hosted=True)
        build.assert_not_called()

    def test_ax_readback_requires_exact_counts_and_clean_exit(self):
        import qualify_computer_ax_actions as ax
        for output, status, success in [
            (b"READBACK 1 1 0\n", 0, True),
            (b"READBACK 1 1 1\n", 0, False),
            (b"READBACK 1 2 0\n", 0, False),
            (b"READBACK 0 1 0\n", 0, False),
            (b"READBACK 1 1 0\n", 1, False),
            (b"READBACK 1 1 0\nextra", 0, False),
        ]:
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(output), wait=Mock(return_value=status))
            with self.subTest(output=output), (nullcontext() if success else self.assertRaises(ValueError)):
                ax.finish(app, 1, 1)
            self.assertEqual(app.stdin.getvalue(), b"finish\n")

    def test_ax_lost_receipts_use_only_independent_readback(self):
        import qualify_computer_ax_actions as ax
        for case, action, reply, counts in [
            ("lost", {"invoke_element": "button"}, b"INVOKED 1\n", (1, 0)),
            ("lost-edit", {"set_value": {"target": "field", "value": "目标✓"}}, b"REPLACED 1\n", (0, 1)),
        ]:
            app, child = Mock(pid=10), Mock()
            app.poll.return_value = None
            app.stdout = BytesIO(b"READY 10\n" + reply)
            session = Mock(images=False)
            session.observe.return_value = ("button", "field")
            with (self.subTest(case=case), patch.object(ax, "Session", return_value=session),
                  patch.object(ax, "process", side_effect=[nullcontext(app), nullcontext(child)]) as start,
                  patch.object(ax, "finish") as finish, patch("builtins.print")):
                ax.exercise("local-app", "local-helper", case)
                self.assertEqual(start.call_args_list,
                                 [call("local-app", "--isolated"), call("local-helper", "--actions", "10")])
                session.discard.assert_called_once_with(action)
                session.call.assert_not_called()
                session.stop.assert_not_called()
                child.kill.assert_called_once_with()
                finish.assert_called_once_with(app, *counts)

    def test_fixture_accepts_only_lf_or_crlf_and_limits_final_cover_errors(self):
        from qualify_computer_actions import change, finish_visual
        for ending in (b"\n", b"\r\n", b"\r\r\n", b"\r", b""):
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(b"CHANGED cover" + ending))
            if ending in (b"\n", b"\r\n"):
                change(app, "cover")
            else:
                with self.assertRaises(ValueError):
                    change(app, "cover")
            self.assertEqual(app.stdin.getvalue(), b"cover\n")
        for reason in ("geometry", "private data"):
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(f"FAILED cover {reason}\r\n".encode()))
            with self.assertRaises(ValueError) as err:
                finish_visual(app, "0 0 0 0 0 0 0")
            self.assertEqual(str(err.exception), "fixture cover failed at geometry" if reason == "geometry"
                             else "visual application state or counters differ")
            self.assertEqual(app.stdin.getvalue(), b"finish\n")

    def test_ignored_messages_require_one_send_and_terminal_uncertainty(self):
        from qualify_computer_actions import exercise_visual
        for edit, status, ignored in product((True, False), (0, 1), (1, 2)):
            case = "ignore-edit" if edit else "ignore-wheel"
            before = b"CHANGED edit" if edit else b"INVOKED 1"
            replies = (b"READY 12 2 96 True\n" + before + f"\nCHANGED {case}\nIGNORED {ignored}\n"
                       f"FINAL {int(not edit)} 0 0 0 0 0 0 0 0 True\n".encode())
            app = SimpleNamespace(pid=12, stdin=BytesIO(), stdout=BytesIO(replies), stderr=BytesIO(),
                                  wait=Mock(return_value=0))
            proc = SimpleNamespace(wait=Mock(return_value=status), stdout=BytesIO())
            client = Mock(observations={"one"})
            client.observe.return_value = ("button", None)
            client.picture.return_value = "one"
            client.call.return_value = {"completed": {}}
            with (self.subTest(case=case, status=status, ignored=ignored),
                  patch("qualify_computer_actions.local_child", side_effect=[nullcontext(app), nullcontext(proc)]),
                  patch("qualify_computer_actions.Session", return_value=client), patch("sys.stdout")):
                if status == 1 and ignored == 1:
                    exercise_visual("app", "helper", case)
                else:
                    with self.assertRaisesRegex(ValueError, "unconfirmed"):
                        exercise_visual("app", "helper", case)
                self.assertEqual(client.call.call_count, 1 if edit else 2)
                self.assertEqual(client.call.call_args.kwargs, {"error": "indeterminate"})
                client.stop.assert_not_called()
                client.picture.assert_called_once_with(96)

    def test_action_fixture_checks_exact_session_and_window_receipts(self):
        import qualify_computer_actions as actions
        session = "10000000-0000-4000-8000-00000000000a"
        window = "20000000-0000-4000-8000-00000000000b"
        item = dict(session=session, window=window)
        self.assertEqual(actions.opened(dict(session_opened=session)), session)
        self.assertEqual(actions.single_window(dict(windows=[item]), session), item)
        for token in ("abc", None, 1, [window], session.upper(), window.replace("-", ""),
                      window.replace("4000", "1000"), window.replace("8000", "0000")):
            with self.subTest(token=token):
                with self.assertRaises(ValueError):
                    actions.opened(dict(session_opened=token))
                with self.assertRaises(ValueError):
                    actions.single_window(dict(windows=[dict(item, window=token)]), session)
        for bad in (None, [], {}, dict(session_opened=session, extra=0)):
            with self.assertRaises(ValueError):
                actions.opened(bad)
        for bad in (None, [], {}, dict(windows=[item], extra=1), dict(windows={}), dict(windows=[]),
                    dict(windows=[item, item]), dict(windows=[dict(session=session)]),
                    dict(windows=[dict(item, window=session)]), dict(windows=[dict(item, extra=1)]),
                    dict(windows=[dict(item, session=window)])):
            with self.assertRaises(ValueError):
                actions.single_window(bad, session)

    def test_visual_refuses_downgrade_before_open_or_semantic_effect(self):
        import qualify_computer_actions as actions
        profiles = json.loads((WORKSPACE / "actions/profiles.json").read_bytes())
        for suffix in [[], *profiles["invalid_suffixes"]]:
            seen = []

            def pipe(child, nonce, data):
                seen.append(data["type"])
                if data["type"] == "hello":
                    return dict(type="ready", session=nonce, **actions.HELLO)
                operation = json.loads(data["payload"])["operation"]
                self.assertEqual(operation, {"capabilities": {}})
                return dict(type="result", session=nonce, id=1,
                            payload=json.dumps(dict(capabilities=profiles["actions"] + suffix)))

            app = SimpleNamespace(pid=12, stdin=BytesIO(), stdout=BytesIO(b"READY 12 2 96 True\n"))
            with (self.subTest(suffix=suffix), patch("sys.stdout"),
                  patch.object(actions, "local_child", side_effect=[nullcontext(app), nullcontext(object())]),
                  patch.object(actions, "exchange", side_effect=pipe),
                  self.assertRaisesRegex(ValueError, "unexpected capabilities")):
                actions.exercise_visual("app", "helper", "success")
            self.assertEqual(seen, ["hello", "request"])
            self.assertEqual(app.stdin.getvalue(), b"")

    def test_occlusion_requires_cover_before_and_after_image_before_dispatch(self):
        from qualify_computer_actions import exercise_visual
        for receipt in (b"CHANGED check-cover\n", b"CHANGED cover\n", b"FAILED cover focus\n", b"\xff\n"):
            with self.subTest(receipt=receipt):
                app = SimpleNamespace(pid=12, stdin=BytesIO(), stderr=BytesIO(), wait=Mock(return_value=0),
                                      stdout=BytesIO(b"READY 12 2 96 True\nCHANGED cover\n" + receipt
                                                     + b"FINAL 0 0 0 0 0 0 0 0 0 True\n"))
                client = Mock(observations={"obs"})

                def picture(dpi):
                    self.assertEqual(dpi, 96)
                    self.assertEqual(app.stdin.getvalue(), b"cover\n")
                    return "obs"

                client.picture.side_effect = picture
                with (patch("qualify_computer_actions.local_child",
                            side_effect=[nullcontext(app), nullcontext(object())]),
                      patch("qualify_computer_actions.Session", return_value=client), patch("sys.stdout")):
                    if receipt == b"CHANGED check-cover\n":
                        exercise_visual("app", "helper", "occlusion")
                        client.call.assert_called_once_with(
                            {"click": {"target": {"pixel": {"observation": "obs", "x": 81, "y": 140}}}},
                            error=True)
                        client.stop.assert_called_once_with(close=False)
                        self.assertEqual(app.stdin.getvalue(), b"cover\ncheck-cover\nfinish\n")
                    else:
                        with self.assertRaises(ValueError):
                            exercise_visual("app", "helper", "occlusion")
                        client.call.assert_not_called()
                        client.stop.assert_not_called()
                        self.assertEqual(app.stdin.getvalue(), b"cover\ncheck-cover\n")
                client.picture.assert_called_once_with(96)

    def test_cover_requires_exact_receipt_and_reports_only_known_stages(self):
        from qualify_computer_actions import change
        for event in ("cover", "disabled-overlay", "check-cover"):
            for stage in ("placement", "flush", "focus", "geometry", "hit", "state", "private data"):
                app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(
                    f"FAILED cover {stage}\nCHANGED {event}\n".encode()))
                with self.assertRaises(ValueError) as err:
                    change(app, event)
                expected = ("application mutation failed" if stage == "private data"
                            else "fixture cover failed at " + stage)
                self.assertEqual(str(err.exception), expected)
                self.assertEqual(app.stdin.getvalue(), f"{event}\n".encode())
                self.assertEqual(app.stdout.read(), f"CHANGED {event}\n".encode())

    def test_short_fixture_frames_report_only_a_fixed_stage_and_process_outcome(self):
        from qualify_computer_actions import Session
        for data, code, stage, outcome in [
                (b"", 1, "EOF before Computer prefix", "session error"),
                (b"", -1073741819, "EOF before Computer prefix", "access violation"),
                (b"x", 0xc0000409, "short Computer prefix", "fast fail"),
                (b"secret", 0x12345678, "invalid Computer frame length", "other exit"),
                (b"\0\0\0\x10secret", None, "truncated Computer frame", "still running")]:
            wait = Mock(return_value=code, side_effect=subprocess.TimeoutExpired("child", 1) if code is None else None)
            child = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data), wait=wait)
            client = SimpleNamespace(nonce="ours", count=6, child=child)
            with self.assertRaises(ValueError) as raised:
                Session.call(client, {"observe": {"private": "secret"}})
            self.assertEqual(str(raised.exception), f"fixture request 7 failed: {stage} ({outcome})")
            wait.assert_called_once_with(timeout=1)
            sent = child.stdin.getvalue()
            self.assertEqual(int.from_bytes(sent[:4], "big"), len(sent) - 4)

    def test_fixture_errors_only_report_matching_fixed_categories(self):
        from qualify_computer_actions import Session
        for session, raw, expected in [("ours", '"unsupported"', "fixture request 7 failed with unsupported"),
                                       ("ours", '"stale_target"', "fixture request 7 failed with stale_target"),
                                       ("other", '"stale_target"', "unexpected reply at request 7"),
                                       ("ours", '"untrusted label"', "unexpected reply at request 7")]:
            client = SimpleNamespace(nonce="ours", count=6, child=None)
            reply = dict(type="error", session=session, id=7, payload=raw)
            with patch("qualify_computer_actions.exchange", return_value=reply):
                with self.assertRaisesRegex(ValueError, "^" + expected + "$"):
                    Session.call(client, {"observe": {}})

    def test_visual_fixture_requires_complete_exact_rgb_pixels(self):
        from qualify_computer_actions import readback
        decoder = readback()

        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

        def png(rows, width=2, height=1, *, inner=b"", extra=b""):
            return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(rows) + inner) + extra + chunk(b"IEND", b""))

        raw = b"\0\x00\xff\x00\x00\x00\xff"
        valid = png(raw)
        self.assertEqual(len(valid), 72)
        self.assertEqual(decoder.decode_png(valid, 2, 1), raw[1:])
        self.assertEqual([decoder.predict(mode, 9, 20, 14) for mode in range(5)], [0, 9, 20, 14, 14])
        for data in [valid[:-1], valid + valid, b"not PNG", valid[:-6] + b"x" + valid[-5:],
                     png(raw, 1, 2), png(b"\x05" + raw[1:]), png(raw[:-1]), png(raw + bytes(2048)),
                     png(raw, inner=zlib.compress(raw)), png(raw, extra=chunk(b"tEXt", b"hidden"))]:
            with self.assertRaises((ValueError, zlib.error)):
                decoder.decode_png(data, 2, 1)

        def form(guard=False, field=False):
            rows = bytearray()
            for y in range(260):
                row = bytearray(b"\0\0\xff" * 400)
                if not field and 205 <= y < 225:
                    row[60:1020] = bytes(960)
                if guard and y == 140:
                    row[240] = 255
                rows.extend(b"\x00" + row)
            return png(bytes(rows), 400, 260)

        decoder.inspect_fixture(form(), b"\0\0\xff")
        for bad in [form(guard=True), form(field=True)]:
            with self.assertRaises(ValueError):
                decoder.inspect_fixture(bad, b"\0\0\xff")

    def test_visual_fixture_rejects_replayed_effects_and_guard_input(self):
        from qualify_computer_actions import finish_visual
        expected = "1 1 1 1 1 1 1"
        for row, valid in [(expected + " 0 0 True", True), (expected + " 0 1 True", False),
                           (expected + " 0 0 False", False), ("1 2 1 1 1 1 1 0 0 True", False),
                           ("1 1 1 0 1 1 1 0 0 True", False)]:
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(f"FINAL {row}\n".encode()),
                                  stderr=BytesIO(), wait=Mock(return_value=0))
            if valid:
                finish_visual(app, expected)
            else:
                with self.assertRaises(ValueError):
                    finish_visual(app, expected)

    def test_actions_count_distinct_changes_separately_from_notifications(self):
        from qualify_computer_actions import finish
        for row, edits, valid in [("1 1 0 0 True 2", 1, True), ("1 1 0 0 True 1", 1, True),
                                  ("1 1 0 0 True 0", 1, False), ("1 2 0 0 True 2", 1, False),
                                  ("1 1 0 1 True 1", 1, False), ("1 0 0 0 True 1", 0, False),
                                  ("1 0 0 0 True 0", 0, True)]:
            app = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(f"READBACK {row}\n".encode()),
                                  stderr=BytesIO(), wait=Mock(return_value=0))
            if valid:
                self.assertEqual(finish(app, 1, edits), int(row[-1]))
            else:
                with self.assertRaises(ValueError):
                    finish(app, 1, edits)

    def test_intel_cross_build_is_static_only(self):
        with (patch("test_computer_fixture.subprocess.check_output") as rustc,
              patch("test_computer_fixture.compile_helper", return_value=("helper", "sha")) as compile_,
              patch("test_computer_fixture.package_session", return_value="digest") as pack,
              patch("check_computer_session.handshake") as handshake,
              patch("check_computer_session.record") as record, patch("sys.stdout")):
            rustc.return_value = f"host: {APPLE_SILICON}\n"
            with self.assertRaisesRegex(ValueError, "native runner"):
                build(INTEL_MAC, session=True)
            for target in TARGETS:
                if target != INTEL_MAC:
                    with self.assertRaises(ValueError):
                        check_intel_build(target)
            check_intel_build(INTEL_MAC)
            rustc.return_value = f"host: {INTEL_MAC}\n"
            with self.assertRaises(ValueError):
                check_intel_build(INTEL_MAC)
            compile_.assert_called_once()
            self.assertEqual(compile_.call_args.args[:2], (INTEL_MAC, True))
            pack.assert_called_once()
            self.assertEqual(pack.call_args.args[:2], (INTEL_MAC, "helper"))
            self.assertFalse(pack.call_args.args[2].exists())
            handshake.assert_not_called()
            record.assert_not_called()

    def test_mac_pair_checks_each_original_export_without_device_claims(self):
        with TemporaryDirectory() as temp, patch("check_computer_macos.inspect") as inspect:
            pair = {}
            for target, source, run in [(APPLE_SILICON, "a" * 40, None), (INTEL_MAC, "b" * 40, "42")]:
                folder = Path(temp) / target
                folder.mkdir()
                asset = folder / f"talos-computer-0.1.0-{target}.tbnd"
                asset.write_bytes(target.encode())
                pair[target] = folder, source, digest(asset)
                data = dict(source=source, target=target, feature="macos-ax", run=run,
                            attempt="1" if run else None, rust=RUST, asset=asset.name,
                            bytes=asset.stat().st_size, sha256=digest(asset), helper_bytes=8,
                            helper_sha256="c" * 64, lock_sha256=digest(WORKSPACE / "Cargo.lock"),
                            notices_sha256=digest(notice_path(target)), exchange=EXCHANGE,
                            device=False, installed_host=False)
                (folder / f"{target}.json").write_text(json.dumps(data))
            result = check_pair(pair, "cli", "kit")
            self.assertTrue(result["static_only"])
            self.assertEqual(result["packages"][INTEL_MAC]["support"], "secondary")
            self.assertEqual(result["packages"][APPLE_SILICON]["support"], "primary")
            self.assertEqual([call.args[2] for call in inspect.call_args_list], [APPLE_SILICON, INTEL_MAC])
            for call in inspect.call_args_list:
                self.assertEqual(call.args[:2], (Path.cwd() / "cli", Path.cwd() / "kit"))
            with self.assertRaisesRegex(ValueError, "separate"):
                check_pair(pair, "./cli", Path.cwd() / "cli")
            for target, (folder, source, pin) in pair.items():
                for wrong in [{target: pair[target]}, pair | {WINDOWS: pair[target]},
                              pair | {target: (folder, "d" * 40, pin)},
                              pair | {target: (folder, source, "0" * 64)}]:
                    with self.assertRaises(ValueError):
                        check_pair(wrong, "cli", "kit")
            receipt = pair[INTEL_MAC][0] / f"{INTEL_MAC}.json"
            for change in [dict(device=True), dict(installed_host=True), dict(attempt=None)]:
                receipt.write_text(json.dumps(data | change))
                with self.assertRaises(ValueError):
                    check_pair(pair, "cli", "kit")

    def test_installed_runner_matches_os_and_cpu(self):
        for target, system, arch in [(WINDOWS, "Windows", "X64"),
                                     ("aarch64-apple-darwin", "macOS", "ARM64"),
                                     ("x86_64-apple-darwin", "macOS", "X64")]:
            env = dict(RUNNER_OS=system, RUNNER_ARCH=arch, ImageVersion="20261224.1")
            with self.subTest(target=target), patch.dict("os.environ", env):
                self.assertEqual(desktop.runner_info(target),
                                 dict(os=system, arch=arch, image_version="20261224.1"))
                for key in ["RUNNER_OS", "RUNNER_ARCH"]:
                    with patch.dict("os.environ", {key: "other"}), self.assertRaises(ValueError):
                        desktop.runner_info(target)

    def test_windows_inputs_bind_the_linker_libraries_and_pe_version(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            tools = root / "VC/14.52.37025"
            version = "10.0.26100.0"
            sdk = root / "Lib" / version
            linker = tools / "bin/Hostx64/x64/link.exe"
            imports = [tools / "lib/x64/msvcrt.lib", sdk / "um/x64/kernel32.lib",
                       sdk / "ucrt/x64/ucrt.lib"]
            for path in [linker, *imports]:
                path.parent.mkdir(parents=True)
                path.write_bytes(path.name.encode())
            helper = root / "helper.exe"
            pe = b"MZ" + bytes(58) + (64).to_bytes(4, "little")
            pe += b"PE\0\0\x64\x86" + bytes(20) + bytes([14, 52])
            helper.write_bytes(pe)
            env = dict(VCToolsInstallDir=str(tools), WindowsSdkDir=str(root),
                       WindowsSDKVersion=version + "\\", LIB=";".join(str(p.parent) for p in imports),
                       CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_LINKER=str(linker))
            with patch.dict("os.environ", env):
                self.assertEqual(desktop.windows_inputs(helper), dict(
                    msvc=tools.name, sdk=version, linker_sha256=digest(linker),
                    msvcrt_sha256=digest(imports[0]), kernel32_sha256=digest(imports[1]),
                    ucrt_sha256=digest(imports[2])))
                for key in env:
                    with patch.dict("os.environ", {key: "other"}), self.assertRaises(ValueError):
                        desktop.windows_inputs(helper)
                for wrong in [pe[:-1], pe[:-1] + bytes([44]), pe.replace(b"\x64\x86", b"\x64\xaa"),
                              pe[:60] + b"\xff" * 4 + pe[64:], b"", b"xx" + pe[2:]]:
                    helper.write_bytes(wrong)
                    with self.assertRaises(ValueError):
                        desktop.windows_inputs(helper)

    def test_host_acceptance_requires_the_tested_package_cli_and_all_checks(self):
        build = dict(source="a" * 40, target=WINDOWS, sha256="b" * 64)
        cli = "c" * 64
        rows = [f"Local producer {build['source']} {WINDOWS} {build['sha256']}",
                f"Installed Talos {cli}", *desktop.CHECKS]
        log = "build log\r\n" + "\r\n".join(rows) + "\r\n"
        self.assertEqual(desktop.host_checks(log, build, cli), desktop.CHECKS)
        for value in [*build.values(), cli]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                desktop.host_checks(log.replace(value, "wrong"), build, cli)
        for changed in [rows[:-1], rows[::-1], rows + [rows[-1]], rows + ["PASS unexpected"]]:
            with self.subTest(rows=changed), self.assertRaises(ValueError):
                desktop.host_checks("\n".join(changed), build, cli)

    def test_installed_reports_match_the_whole_static_receipt(self):
        report = "static-only\n"
        with patch("qualify_computer_desktop.subprocess.run") as run:
            run.return_value = SimpleNamespace(stdout=report.encode(), stderr=b"")
            desktop.inspect("cli", "kit", WINDOWS, "test.tbnd", report)
            tail = ["inspect-native", "--target", WINDOWS, "test.tbnd"]
            self.assertEqual([call.args[0] for call in run.call_args_list],
                             [["cli", "bundle", *tail], ["kit", *tail]])
            for bad in [SimpleNamespace(stdout=b"", stderr=b""),
                        SimpleNamespace(stdout=b"static-only\nextra", stderr=b""),
                        SimpleNamespace(stdout=report.encode(), stderr=b"error")]:
                for pair in [(bad, run.return_value), (run.return_value, bad)]:
                    run.side_effect = pair
                    with self.subTest(pair=pair), self.assertRaises(ValueError):
                        desktop.inspect("cli", "kit", WINDOWS, "test.tbnd", report)

    def test_no_installed_host_check_on_a_local_machine(self):
        with patch.dict("os.environ", clear=True), self.assertRaisesRegex(ValueError, "hosted"):
            desktop.main()

    def test_withdrawal_requires_rejection_and_identical_restoration(self):
        faults = (None, "wrong pin", "missing rejection", "changed source", "pending", "staging",
                  "pending on withdrawal")
        for windows, fault in product((False, True), faults):
            with (self.subTest(windows=windows, fault=fault), TemporaryDirectory() as temp,
                  patch("sys.stdout"), patch.object(Path, "home", return_value=Path(temp) / "account")):
                profile = Path.home()
                if windows:
                    store = profile / ".talos/computer"
                    store.mkdir(parents=True)
                    (store / "pending").write_bytes(b"")
                source = Path(temp) / "fresh.tbnd"
                source.write_bytes(b"reviewed")
                pin = digest(source)
                cli = Path("/local/talos")
                events = []

                def exercise(binary, home, cwd, path, checksum, *, lose_target):
                    self.assertFalse(lose_target)
                    self.assertEqual(home, profile if windows else cwd)
                    self.assertEqual((binary, path, checksum), (cli, cwd / source.name, pin))
                    self.assertEqual(path.read_bytes(), b"reviewed")
                    root = home / ".talos/computer"
                    root.mkdir(parents=True, exist_ok=True)
                    (root / "pending").write_bytes(b"")
                    events.append(("exercise", cwd))

                terminal = Mock()

                def missing(command, home, cwd):
                    self.assertEqual(home, profile if windows else cwd)
                    path = cwd / source.name
                    self.assertFalse(path.exists())
                    self.assertEqual(command[:-1], [str(cli), "computer", "session", "--bundle",
                                                    str(path), "--sha256", pin, "--pid"])
                    events.append(("absent", cwd))
                    if fault == "missing rejection":
                        terminal.expect.side_effect = ValueError("no rejection")
                    if fault == "changed source":
                        source.write_bytes(b"changed")
                    if fault == "pending on withdrawal":
                        (home / ".talos/computer/pending").write_bytes(b"unresolved")
                    return terminal

                def chat(binary, home, cwd, path, checksum):
                    self.assertEqual(home, profile if windows else cwd)
                    self.assertEqual((binary, path, checksum), (cli, cwd / source.name, pin))
                    self.assertEqual(digest(path), checksum)
                    events.append(("chat", cwd))
                    if fault == "pending":
                        (home / ".talos/computer/pending").write_bytes(b"unresolved")
                    if fault == "staging":
                        (home / ".talos/computer/run-stale").mkdir()

                driver = dict(exercise=exercise, Console=missing, chat=chat)
                if fault:
                    with self.assertRaises(ValueError):
                        desktop.restore(driver, cli, source, "0" * 64 if fault == "wrong pin" else pin,
                                        windows=windows)
                    if fault == "wrong pin":
                        self.assertEqual(events, [])
                    if fault in ("missing rejection", "changed source", "pending on withdrawal"):
                        self.assertEqual(len(events), 2)
                        terminal.close.assert_called_once_with()
                    continue
                desktop.restore(driver, cli, source, pin, windows=windows)
                cwd = events[0][1]
                self.assertEqual(events, [(key, cwd) for key in ("exercise", "absent", "exercise", "chat")])
                terminal.expect.assert_called_once_with(desktop.PACKAGE_ERROR)
                terminal.finish.assert_called_once_with(False)
                terminal.close.assert_called_once_with()
                terminal.confirm.assert_not_called()
                self.assertFalse(cwd.exists())
                self.assertEqual(profile.exists(), windows)
                self.assertEqual(digest(source), pin)

    def test_windows_restore_never_clears_an_existing_journal(self):
        with TemporaryDirectory() as temp, patch.object(Path, "home", return_value=Path(temp)):
            root = Path(temp) / ".talos/computer"
            root.mkdir(parents=True)
            journal = root / "pending"
            journal.write_bytes(b"unresolved")
            with self.assertRaisesRegex(ValueError, "journal"):
                desktop.restore({}, None, Path("absent.tbnd"), "0" * 64, windows=True)
            self.assertEqual(journal.read_bytes(), b"unresolved")

    def test_desktop_handoff_requires_fresh_identical_build_and_package(self):
        profiles = [(target, False, False) for target in (WINDOWS, APPLE_SILICON, INTEL_MAC)]
        profiles.extend((target, True, False) for target in ACTION_FEATURES)
        profiles.extend((target, True, True) for target in ACTION_FEATURES if target != WINDOWS)
        for (platform, actions, expected_visual), mismatch in product(profiles, ("helper", "archive", None)):
            with (self.subTest(platform=platform, mismatch=mismatch), TemporaryDirectory() as temp,
                  patch("test_computer_fixture.build") as build,
                  patch("test_computer_fixture.package_session") as package,
                  patch("check_computer_session.handshake") as handshake,
                  patch("check_computer_session.record", return_value={}) as record,
                  patch("sys.stdout")):
                root = Path(temp)
                output = root / "output"

                expected_actions = actions

                def compile_helper(target, *, session, actions, visual, target_dir=None):
                    self.assertEqual(visual, expected_visual)
                    self.assertEqual(actions, expected_actions)
                    self.assertEqual(target, platform)
                    self.assertTrue(session)
                    if target_dir is not None:
                        self.assertFalse(target_dir.exists())
                        target_dir.mkdir()
                    path = (target_dir or root) / "helper.exe"
                    path.write_bytes(b"changed" if target_dir and mismatch == "helper" else b"helper")
                    return path, digest(path)

                def pack(target, helper, archive, *, actions, visual):
                    self.assertEqual(visual, expected_visual)
                    self.assertEqual(actions, expected_actions)
                    self.assertEqual(helper.read_bytes(), b"helper")
                    archive.write_bytes(b"changed" if package.call_count == 2 and mismatch == "archive"
                                        else b"package")
                    return digest(archive)

                build.side_effect = compile_helper
                package.side_effect = pack
                receipt = output / f"{platform}.json"
                if mismatch:
                    with self.assertRaisesRegex(ValueError, "rebuild differs"):
                        check_session(platform, output, actions=actions, visual=expected_visual)
                    record.assert_not_called()
                    self.assertFalse(output.exists())
                else:
                    check_session(platform, output, actions=actions, visual=expected_visual)
                    record.assert_called_once()
                    self.assertTrue(receipt.is_file())
                    version = "0.2.0" if actions else "0.1.0"
                    self.assertEqual((output / f"talos-computer-{version}-{platform}.tbnd").read_bytes(), b"package")
                calls = [call(root / "helper.exe")]
                if actions:
                    linux = expected_visual and platform.endswith("-linux-musl")
                    calls.append(call(root / "helper.exe", actions=True,
                                      visual=platform == WINDOWS or (expected_visual and not linux)))
                    if linux:
                        for display in ("x11", "wayland"):
                            calls.append(call(root / "helper.exe", actions=True, visual=True, display=display))
                self.assertEqual(handshake.call_args_list, calls)
                self.assertEqual(build.call_count, 2)
                self.assertEqual(package.call_count, 1 if mismatch == "helper" else 2)

    def test_unbound_and_truncated_replies(self):
        def read(data, kind="stop"):
            child = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(data))
            return exchange(child, "correct", {"type": kind})

        for body in (b"{}", b"[]", b'{"session":"wrong"}'):
            with self.assertRaisesRegex(ValueError, "wrong Computer session"):
                read(len(body).to_bytes(4, "big") + body)
        for wire in (b"", b"\x00" * 4, b"\xff" * 4, b"\0\0\0\5{}"):
            with self.assertRaises(ValueError):
                read(wire)
        for extra in ('"session":"correct"', '"type":"ready","type":"ready"', '"id":true',
                      '"major":true', '"minor":false', '"max_frame":65536.0', '"id":NaN'):
            body = ('{"session":"correct",' + extra + '}').encode()
            with self.assertRaises(ValueError):
                read(len(body).to_bytes(4, "big") + body)
        with self.assertRaisesRegex(ValueError, "length"):
            read((1025).to_bytes(4, "big"), "hello")

    def test_require_complete_matrix(self):
        with TemporaryDirectory() as temp, patch.dict("os.environ", GITHUB_RUN_ATTEMPT="1"):
            with self.assertRaisesRegex(ValueError, "missing or extra"):
                inspect_candidates("kit", Path(temp))

    def test_action_artifacts_bind_all_targets_and_the_exact_attempt(self):
        self.assertEqual(set(ACTION_FEATURES), set(TARGETS))
        from check_computer_session import inspect_actions
        env = dict(SOURCE="a" * 40, GITHUB_RUN_ID="9", GITHUB_RUN_ATTEMPT="2")
        with (TemporaryDirectory() as temp, patch.dict("os.environ", env),
              patch("check_computer_session.inspect_candidate") as check):
            root = Path(temp)
            for target, profile in ACTION_FEATURES.items():
                with self.assertRaises(ValueError):
                    inspect_actions("kit", root)
                key = "windows" if profile == "windows-actions" else target
                (root / f"computer-actions-{key}-2").mkdir()
            check.assert_not_called()
            inspect_actions("kit", root)
            self.assertEqual(check.call_count, len(ACTION_FEATURES))
            self.assertEqual({args.args[2] for args in check.call_args_list}, set(ACTION_FEATURES))
            self.assertTrue(all(args.args[3:] == ("a" * 40, "9", "2") and args.kwargs == {"actions": True}
                                for args in check.call_args_list))
            (root / "computer-actions-windows-1").mkdir()
            with self.assertRaises(ValueError):
                inspect_actions("kit", root)

    def test_actions_require_both_modes_and_a_separate_identity(self):
        for platform, profile in ACTION_FEATURES.items():
            with self.subTest(platform=platform), TemporaryDirectory() as temp:
                self.check_action_report(Path(temp), platform, profile)

        from check_computer_session import VISUAL_FEATURES
        for platform, profile in VISUAL_FEATURES.items():
            with self.subTest(platform=platform), TemporaryDirectory() as temp:
                self.check_action_report(Path(temp), platform, profile, visual=True)

    def check_action_report(self, root, platform, profile, visual=False):
        from check_computer_session import candidate_report
        archive = root / f"talos-computer-0.2.0-{platform}.tbnd"
        archive.write_bytes(b"test")
        receipt = root / f"{platform}.json"
        data = dict(source="a" * 40, target=platform, feature=profile, run="9", attempt="1",
                    lock_sha256=digest(WORKSPACE / "Cargo.lock"), asset=archive.name,
                    bytes=4, sha256=digest(archive), helper_sha256="b" * 64,
                    helper_bytes=8, rust=RUST, notices_sha256=digest(notice_path(platform, visual=visual)),
                    exchange={"--actions": EXCHANGE, "--session": EXCHANGE}, device=False, installed_host=False)
        args = (root, platform, data["source"], "9", "1")
        receipt.write_text(json.dumps(data))
        self.assertIn("talos-computer 0.2.0", candidate_report(*args, actions=True, visual=visual)[2])
        with self.assertRaises(ValueError):
            candidate_report(*args)
        with self.assertRaises(ValueError):
            candidate_report(*args, actions=True, visual=not visual)
        for wrong in [dict(feature=TARGETS[platform]), dict(feature="other-actions"), dict(exchange=EXCHANGE),
                      dict(exchange={"--actions": EXCHANGE}), dict(device=True), dict(sha256="a" * 64)]:
            receipt.write_text(json.dumps(data | wrong))
            with self.assertRaises(ValueError):
                candidate_report(*args, actions=True, visual=visual)

    def test_require_exact_source_kit_report_and_no_device_claim(self):
        for target, feature in TARGETS.items():
            if feature == "atspi":
                continue
            with self.subTest(target=target), TemporaryDirectory() as temp:
                root = Path(temp)
                archive = root / f"talos-computer-0.1.0-{target}.tbnd"
                archive.write_bytes(b"test")
                receipt = root / f"{target}.json"
                data = dict(source="a" * 40, target=target, feature=feature, run="9", attempt="1",
                            lock_sha256=digest(WORKSPACE / "Cargo.lock"), asset=archive.name,
                            bytes=4, sha256=digest(archive), helper_sha256="b" * 64,
                            helper_bytes=8, rust=RUST, notices_sha256=digest(notice_path(target)),
                            exchange=EXCHANGE, device=False, installed_host=False)
                args = ("kit", root, target, data["source"], "9", "1")
                receipt.write_text(json.dumps(data))
                with patch("verify_language_bundles.require_output") as report, patch("sys.stdout"):
                    inspect_candidate(*args)
                    command, expected, _ = report.call_args.args
                    self.assertEqual(command, ["kit", "inspect-native", "--target", target, archive])
                    suffix = ".exe" if feature == "windows-uia" else ""
                    self.assertIn(f"plugins/talos-computer/helper{suffix} 8 sha256:", expected)
                    self.assertIn(data["notices_sha256"], expected)
                    report.side_effect = ValueError("wrong static inspection")
                    with self.assertRaisesRegex(ValueError, "wrong static"):
                        inspect_candidate(*args)
                for changed in [dict(source="f" * 40), dict(run="8"), dict(attempt="2"),
                                dict(device=True), dict(installed_host=0), dict(exchange=EXCHANGE[:-1]),
                                dict(sha256="0" * 64), dict(notices_sha256="1" * 64),
                                dict(helper_bytes=True), dict(rust="other"), dict(extra="x")]:
                    receipt.write_text(json.dumps(data | changed))
                    with self.assertRaises(ValueError):
                        inspect_candidate(*args)


if __name__ == "__main__":
    unittest.main()
