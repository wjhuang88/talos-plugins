"""Passive tests for the local visual handoff. Loaded by scripts/test_computer_session.py."""
from contextlib import nullcontext
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from check_computer_notices import WORKSPACE
from test_computer_fixture import APPLE_SILICON, WINDOWS


class VisualTests(unittest.TestCase):
    def visual_filter(self):
        import runpy
        return SimpleNamespace(**runpy.run_path(str(WORKSPACE / "qualification/visual_receipt.py")))

    def test_filter_checks_the_exact_output_and_local_helper(self):
        report = self.visual_filter()
        with TemporaryDirectory() as temp:
            repo = Path(temp)
            helper = repo / "computer/target" / WINDOWS / "release/talos-computer-helper.exe"
            helper.parent.mkdir(parents=True)
            helper.write_bytes(b"fixture")
            data = dict(sha256="e"*64, helper_sha256=report.digest(helper), helper_bytes=7,
                        lock_sha256="b"*64, notices_sha256="c"*64)
            receipt = Mock(return_value=("archive", data, ""))
            inspect = Mock(return_value=data["sha256"])
            with (patch("sys.stdout"), patch.dict(report.artifacts.__globals__,
                  REPO=repo, COMPUTER=repo / "computer", candidate_report=receipt, check=inspect)):
                report.artifacts("windows-second", "a"*40, WINDOWS)
                receipt.assert_called_once_with(repo / "target/tested-win-full", WINDOWS, "a"*40,
                                                None, None, actions=True, visual=False)
                inspect.assert_called_once_with("archive", WINDOWS, helper, session=True, actions=True, visual=False)
                inspect.return_value = "f"*64
                with self.assertRaises(ValueError):
                    report.artifacts("windows", "a"*40, WINDOWS)
                inspect.return_value = data["sha256"]
                helper.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    report.artifacts("windows", "a"*40, WINDOWS)

    def test_local_filter_requires_all_linux_receipts_and_never_echoes_private_data(self):
        from contextlib import redirect_stdout
        from io import StringIO

        report = self.visual_filter()
        source = "a" * 40
        self.assertEqual(tuple(report.GTK), self.linux_desktop().CASES)
        for route in ("x11", "wayland"):
            target = "aarch64-unknown-linux-musl"
            lines = [f"Source {source} Linux {target} {route}",
                     f"Local {route} GTK fixture SHA-256 " + "b" * 64]
            for case in report.GTK:
                images = {"all": 10, "sample": 4, "plain": 3}.get(case, 0 if case.startswith(("rich-", "tail-")) else 1)
                lines.append(f"PASS {route} {case} scale=1 images={images} guard=0")
            lines.append("Qualification exit=0")
            text = "\n".join(lines) + "\n"
            with redirect_stdout(StringIO()) as log:
                self.assertEqual(report.summarize(BytesIO(text.encode()), route, source), (target, 1, 24))
                for bad in [text.replace("guard=0", "guard=1"), text.replace("images=3", "images=2"),
                            text.replace("images=4", "images=3"), text.replace(lines[7] + "\n", ""),
                            text.replace("scale=1", "scale=2", 1), text.replace(source, "f"*40),
                            text.replace("exit=0", "exit=1"), text.replace("Qualification exit=0\n", ""),
                            text + "Qualification exit=0\n", text[:-1], text + "sample-sensitive-value\n",
                            text.replace("PASS", "PASS sample-sensitive-value\nPASS", 1), text.replace(lines[4], lines[3]),
                            text.replace(lines[3], ""), text.replace(lines[4], "Traceback (most recent call last):")]:
                    self.assertIsNone(report.summarize(BytesIO(b"sample-sensitive-value\n" + bad.encode()), route, source))
            self.assertNotIn("sample-sensitive-value\n", log.getvalue())

    def test_local_filter_separates_mac_preflight_and_action_coverage(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from qualify_computer_buttons import MAC_CASES
        from qualify_computer_appkit import CASES

        report = self.visual_filter()
        source = "c" * 40
        fixture = "b" * 64
        prefix = f"Source {source} macOS 26.5.2 {APPLE_SILICON} fixture {fixture}"
        lines = [prefix]
        for case in MAC_CASES:
            if case == "click":
                lines.append("PASS AppKit metadata and filter only, clicks=0 guard=0")
            images = 0 if case in ("deny", "secure-before", "cover-before") else 2 if case == "stale" else 1
            clicks = int(case in ("click", "lost"))
            lines.append(f"PASS buttons {case} scale=2 images={images} clicks={clicks} guard=0")
        lines.append("Local full AppKit fixture SHA-256 " + fixture)
        for case in CASES:
            images = {"all": 10, "sample": 4}.get(case, 1)
            lines.append(f"PASS full AppKit {case} scale=2 images={images} guard=0")
        lines.append("Qualification exit=0")
        with redirect_stdout(StringIO()) as log:
            def check(data):
                return report.summarize(BytesIO(("\n".join(data)+"\n").encode()), "macos", source)
            self.assertEqual(check(lines), (APPLE_SILICON, 2, 32))
            self.assertIsNone(check([s for s in lines if " sample " not in s]))
            self.assertIsNone(check(lines[:4] + lines[5:]))
            self.assertIsNone(check(lines[:4] + ["ValueError: AppKit metadata probe stopped at "
                                                "containing-layer (private)", "Qualification exit=1"]))
            self.assertIsNone(check(lines[:20] + lines[-1:]))
        self.assertIn("Stopped at containing-layer", log.getvalue())
        self.assertNotIn("private", log.getvalue())

    def test_local_filter_keeps_windows_session_private_and_requires_requested_monitor(self):
        from contextlib import redirect_stdout
        from io import StringIO

        report = self.visual_filter()
        source = "d" * 40
        fixture = "e" * 64
        prefix = f"Source {source} Windows 10.0.26100 "
        lines = [prefix + "fixture " + fixture]
        for case in report.SEMANTIC:
            clicks = int(case in ("success", "lost"))
            edit = int(case == "success")
            lines.append(f"PASS {case} session=29415 dpi=96 clicks={clicks} edits={edit} "
                         f"notifications={edit} other=0 guard=0")
        lines.append(prefix + "visual fixture " + fixture)
        for case in [*report.VISUAL, "other-monitor"]:
            pics = {"password": 0, "stale": 2, "success": 4, "sample": 4}.get(case, 1)
            counts = {"success": "1 1 1 1 1 1 1", "sample": "0 1 1 1 1 1 1", "ignore-wheel": "1 0 0 0 0 0 0",
                      "lost": "1 1 0 0 0 0 0"}.get(case, "0 0 0 0 0 0 0")
            lines.append(f"PASS visual {case} session=29415 dpi=192 pictures={pics} "
                         f"counts={counts} other=0 guard=0")
        with redirect_stdout(StringIO()) as log:
            def check(route, data):
                raw = "\r\n".join(data) + "\r\nQualification exit=0\r\n"
                return report.summarize(BytesIO(raw.encode()), route, source)
            self.assertEqual(check("windows", lines[:-1]), (WINDOWS, 192, 39))
            self.assertEqual(check("windows-second", lines), (WINDOWS, 192, 40))
            self.assertIsNone(check("windows-second", [s for s in lines if " sample " not in s]))
            self.assertIsNone(check("windows-second", [s.replace("0 1 1 1 1 1 1", "1 1 1 1 1 1 1") for s in lines]))
            self.assertEqual(check("windows", [s.replace("dpi=192", "dpi=144") for s in lines[:-1]]),
                             (WINDOWS, 144, 39))
            for i, old, new in [(1, "96", "144"), (16, "192", "144"), (17, "29415", "200"),
                                (14, "10.0.26100", "10.0.26200")]:
                changed = lines.copy()
                changed[i] = changed[i].replace(old, new)
                self.assertIsNone(check("windows-second", changed))
            self.assertIsNone(check("windows-second", [s.replace("dpi=192", "dpi=90") for s in lines]))
            self.assertIsNone(check("windows-second", [s.replace("dpi=96", "dpi=47") for s in lines]))
            self.assertIsNone(check("windows-second", lines[:-1]))
            self.assertIsNone(check("windows", lines))
            lines[15] = lines[15].replace("1 1 1 1 1 1 1", "1 1 1 1 1 1 0")
            self.assertIsNone(check("windows-second", lines))
        self.assertNotIn("29415", log.getvalue())
        self.assertNotIn("session=", log.getvalue())

    def linux_desktop(self):
        import runpy
        folder = WORKSPACE / "qualification/linux/actions"
        with patch.dict(sys.modules, {"full": SimpleNamespace(**runpy.run_path(str(folder / "full.py")))}):
            return SimpleNamespace(**runpy.run_path(str(folder / "desktop.py")))

    def test_sample_requires_each_receiver_checkpoint_before_the_next_observation(self):
        import qualify_computer_actions as actions
        import qualify_computer_appkit as mac

        gtk = self.linux_desktop()
        names = ("scroll", "click", "press_key", "type_text")
        for route in ("windows", "gtk", "macos"):
            for failure in (*names, "early-key", None):
                with self.subTest(route=route, failure=failure):
                    events = []
                    if route == "windows":
                        events.append("READY 12 2 96 True")
                    for name in names:
                        if route == "windows":
                            events.append(dict(scroll="SCROLLED 1", click="DETAILS 1",
                                               press_key="KEY 1", type_text="INSERTED 1")[name])
                        elif name == "click":
                            events.append("CLICK 1" if route == "gtk" else "INVOKED 1")
                        elif name == "press_key":
                            right = "Right" if route == "gtk" else "right"
                            events.extend([f"DOWN {right} 1", f"UP {right} 1"])
                        if failure == "early-key" and name == "click":
                            events.append("KEY 1")
                        events.append("FAILED" if failure == name else "CHANGED check-" + name)
                        if name == "press_key" and route != "gtk":
                            events.append("CHANGED edit")
                    if route == "windows":
                        events.append("FINAL 0 1 1 1 1 1 1 0 0 True")
                    app = SimpleNamespace(pid=12, stdin=BytesIO(), stdout=BytesIO(("\n".join(events) + "\n").encode()),
                                          stderr=BytesIO(), wait=Mock(return_value=0))
                    client = Mock(images=True, count=3, observations=set())

                    def picture(*args):
                        client.count += 1
                        client.observations.add(client.count)
                        return client.count

                    def complete(command):
                        client.count += 1
                        return {"completed": {}}

                    client.call.side_effect = complete
                    client.picture.side_effect = picture
                    with (patch.object(actions, "local_child", side_effect=[nullcontext(app), nullcontext(object())]),
                          patch.object(actions, "Session", return_value=client) as launch,
                          patch.object(mac, "observe", side_effect=picture),
                          patch.dict(gtk.exercise.__globals__, observe=picture), patch("sys.stdout"),
                          self.assertRaisesRegex(ValueError, "application mutation failed") if failure else nullcontext()):
                        if route == "windows":
                            actions.exercise_visual("fixture", "helper", "sample")
                        elif route == "gtk":
                            self.assertEqual(gtk.exercise(app, client, "sample", 1), "1 0 1 1 6 1 1 3")
                        else:
                            self.assertEqual(mac.exercise(app, client, "sample", 232, 2), "1 0 1 1 6 1 1 3")
                    if route == "windows":
                        self.assertTrue(launch.call_args.kwargs["require_visual"])
                    last = "click" if failure == "early-key" else failure or names[-1]
                    steps = names[:names.index(last) + 1]
                    self.assertEqual(client.count, 3 + 2*len(steps))
                    self.assertEqual([next(iter(c.args[0])) for c in client.call.call_args_list], list(steps))
                    self.assertEqual([s for s in app.stdin.getvalue().decode().splitlines() if s.startswith("check-")],
                                     ["check-" + step for step in steps])
                    if failure:
                        client.stop.assert_not_called()
                    else:
                        client.stop.assert_called_once_with()

    def x11_cases(self, section, count):
        from check_computer_session import decode

        data = decode((WORKSPACE / "actions/vectors/x11.json").read_bytes())
        self.assertIs(data["fixtures_only"], True)
        self.assertEqual(len(data[section]), count)
        self.assertEqual(len({row["id"] for row in data[section]}), count)
        return data[section]

    def test_x11_rejects_before_login_claim_or_build_without_reading_credentials(self):
        desktop = self.linux_desktop()
        bus = "unix:path=/run/user/1000/bus"

        class Parent:
            # A presence check is possible. Reading a value or copying the parent is not.
            def __init__(self, signals, override):
                self.public = dict(signals, DBUS_SESSION_BUS_ADDRESS=bus, XDG_RUNTIME_DIR="/run/user/1000")
                self.override = override

            def __contains__(self, key):
                return self.override if key == "XAUTHORITY" else key in self.public

            def get(self, key, default=None):
                if key not in ("XDG_SESSION_TYPE", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "DISPLAY"):
                    raise AssertionError("unexpected parent lookup")
                return self.public.get(key, default)

            def __getitem__(self, key):
                return self.get(key)

        rows = self.x11_cases("display", 29)
        self.assertEqual([r["number"] for r in rows if r["number"] is not None], [0, 37, 65535])
        for row in rows:
            with self.subTest(case=row["id"]):
                if row["number"] is not None:
                    expected = dict(XDG_SESSION_TYPE="x11", DISPLAY=f":{row['number']}", DBUS_SESSION_BUS_ADDRESS=bus)
                    self.assertEqual(desktop.connection("x11", Parent(row["env"], False), 1000), expected)
                # Invalid signals veto by themselves. The device driver also vetoes an
                # authority override on each otherwise valid display, without opening it.
                env = Parent(row["env"], row["number"] is not None)
                system = SimpleNamespace(environ=env, getuid=lambda: 1000, geteuid=lambda: 1000)
                blocked = Mock(side_effect=AssertionError("unexpected process or login claim"))
                with (patch.object(Path, "cwd", return_value=desktop.ROOT),
                      patch("platform.machine", return_value="x86_64"),
                      patch.dict(desktop.qualify.__globals__, os=system, claim_login=blocked, check_session=blocked,
                                 subprocess=SimpleNamespace(check_output=blocked), child=blocked),
                      self.assertRaisesRegex(ValueError, "local X11|local user bus")):
                    desktop.qualify("x11")
                blocked.assert_not_called()

    def test_x11_revalidates_login_after_app_ready_before_helper_launch(self):
        import stat

        desktop = self.linux_desktop()
        env = dict(XDG_SESSION_TYPE="x11", DISPLAY=":37", DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus")
        original = dict(Id="c3", Name="talos-qa", Class="user", User="1000", Type="x11", Remote="no",
                        Active="yes", State="active", LockedHint="no", Seat="seat0", Display=":37")
        user = [b"Sessions=c3", b"Linger=no", b"Display=c3"]
        directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=1000)
        socket = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o700, st_uid=1000)

        def fields(record):
            return [f"{k}={v}".encode() for k, v in record.items() if v is not None]

        for row in self.x11_cases("after_ready", 12):
            self.assertIn(row["key"], original)
            changed = original | {row["key"]: row["value"]}
            target = Mock(pid=4321)
            target.poll.return_value = None
            launch = Mock(side_effect=[nullcontext(target)])
            login = Mock(side_effect=[user, fields(original), user, fields(changed)])
            ready = Mock(return_value="READY 4321 400 224 1")
            timeline = Mock()
            timeline.attach_mock(launch, "launch")
            timeline.attach_mock(login, "login")
            timeline.attach_mock(ready, "ready")
            with (self.subTest(case=row["id"]), patch("sys.stdout"),
                  patch.object(Path, "is_symlink", return_value=False),
                  patch.object(Path, "resolve", autospec=True, side_effect=lambda path, **_: path),
                  patch.object(Path, "lstat", side_effect=[directory, socket, socket] * 2),
                  patch.dict(desktop.suite.__globals__, child=launch, properties=login, line=ready,
                             digest=Mock(return_value="app"), exercise=(exercise := Mock())),
                  self.assertRaisesRegex(ValueError, "inactive or unconfirmed")):
                desktop.suite(env, 1000, "c3", Path("private/test-app"), Path("helper"), "helper")
            ready.assert_called_once_with(target)
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0], [Path("private/test-app"), "--isolated"])
            self.assertEqual([name for name, _, _ in timeline.mock_calls],
                             ["login", "login", "launch", "ready", "login", "login"])
            self.assertEqual([c.args[:2] for c in login.call_args_list],
                             [("show-user", "1000"), ("show-session", "self")] * 2)
            target.stdin.write.assert_not_called()
            exercise.assert_not_called()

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
            self.assertEqual(len(set(desktop.CASES)), 24)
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
                    path.unlink()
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
