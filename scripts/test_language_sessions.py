"""Reject plausible output without the matching language routes and preview."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import traceback
import unittest
from unittest.mock import patch

from check_language_sessions import (ENTRY_POINTS, approval, check_reply, check_result, check_roots,
                                     choice_approval, host_target, session_input,
                                     receive, run_cli, session_profile, session_receipt, version_approval)


def report(preview):
    data = json.dumps(preview, sort_keys=True, separators=(",", ":")).encode()
    return {"preview": preview, "approval_sha256": hashlib.sha256(data).hexdigest()}


class LanguageSession(unittest.TestCase):
    def test_windows_profile_requires_a_clean_hosted_runner(self):
        with TemporaryDirectory() as folder:
            profile = Path(folder).resolve()
            state = profile / ".talos"
            env = dict(RUNNER_ENVIRONMENT="github-hosted", RUNNER_OS="Windows", GITHUB_ACTIONS="true",
                       TALOS_TEST_PROFILE=str(profile), USERPROFILE=str(profile))
            for wrong in (dict(RUNNER_ENVIRONMENT="self-hosted"), dict(TALOS_TEST_PROFILE=""),
                          dict(USERPROFILE=str(profile.parent)), dict(GITHUB_ACTIONS="false")):
                with patch.dict(os.environ, {**env, **wrong}), self.assertRaises(ValueError):
                    with session_profile(profile, windows=True):
                        self.fail("unexpected profile accepted")
                self.assertFalse(state.exists())
            with patch.dict(os.environ, env):
                for _ in range(2):
                    with session_profile(profile, windows=True) as current:
                        self.assertEqual(current, profile)
                        (state / "config.toml").write_text("fixture")
                    self.assertFalse(state.exists())
                state.mkdir()
                existing = state / "config.toml"
                existing.write_text("preserve")
                with self.assertRaises(FileExistsError), session_profile(profile, windows=True):
                    self.fail("existing profile accepted")
                self.assertEqual(existing.read_text(), "preserve")

    def test_windows_profile_keeps_a_replacement_directory(self):
        with TemporaryDirectory() as folder:
            profile = Path(folder).resolve()
            state = profile / ".talos"
            with patch.dict(os.environ, RUNNER_ENVIRONMENT="github-hosted", RUNNER_OS="Windows",
                            GITHUB_ACTIONS="true", TALOS_TEST_PROFILE=str(profile), USERPROFILE=str(profile)):
                with self.assertRaisesRegex(ValueError, "changed identity"), session_profile(profile, windows=True):
                    state.rename(profile / "original")
                    state.mkdir()
                self.assertTrue(state.is_dir())

    def test_cross_platform_receipt_is_bound_to_the_same_build_attempt(self):
        source = "d" * 40
        record = b"one line\nanother\n"
        signatures = "two disposable signing receipts"
        receipt = session_receipt(source, "42", "3", record, signatures)
        self.assertEqual(receive(receipt, source, "42", "3"), (record, signatures))
        for different in [("a" * 40, "42", "3"), (source, "43", "3"), (source, "42", "4"),
                          ("", "42", "3"), (source, "42", "")]:
            with self.subTest(different=different), self.assertRaises(ValueError):
                receive(receipt, *different)
        with self.assertRaises(ValueError):
            receive(receipt.replace("one line", "changed"), source, "42", "3")

    def test_runner_must_match_the_pinned_target(self):
        for system, cpu, expected in [
                ("Linux", "x86_64", "x86_64-unknown-linux-musl"),
                ("Linux", "aarch64", "aarch64-unknown-linux-musl"),
                ("Windows", "AMD64", "x86_64-pc-windows-msvc"),
                ("Darwin", "arm64", "aarch64-apple-darwin"),
                ("Darwin", "x86_64", "x86_64-apple-darwin")]:
            with self.subTest(system=system, cpu=cpu):
                self.assertEqual(host_target(system, cpu), expected)
        for system, cpu in [("Windows", "ARM64"), ("Linux", "i686"), ("unknown", "x86_64")]:
            with self.assertRaises(ValueError):
                host_target(system, cpu)

    def test_timeout_does_not_disclose_arguments_or_child_output(self):
        for operation, args in [("install", ["bundle", "install", "--source", "/private/repo",
                                             "--approve", "a" * 64]),
                                ("session", ["--use-language", "python=" + "b" * 64])]:
            failure = subprocess.TimeoutExpired(["talos", *args], 90, output=b"sensitive", stderr=b"private")
            with self.subTest(operation=operation), patch("subprocess.run", side_effect=failure):
                try:
                    run_cli(operation, ["talos", *args], cwd=".", env={}, timeout=90)
                except ValueError as error:
                    self.assertEqual(str(error), f"{operation} timed out")
                    self.assertIsNone(error.__cause__)
                    self.assertIsNone(error.__context__)
                    shown = "".join(traceback.format_exception(error))
                    for value in ("--approve", "--use-language", "/private/repo", "a" * 64, "b" * 64,
                                  "sensitive", "TimeoutExpired"):
                        self.assertNotIn(value, shown)
                else:
                    self.fail("timeout must fail the job")

    def test_signing_receipts_must_match_each_language_once(self):
        pins = {"rust": "a" * 64, "python": "b" * 64}
        rows = {f"signed/talos-language-{lang}/metadata/1.root.json": (pin, 100)
                for lang, pin in pins.items()}
        log = "".join(f"{lang} disposable test root SHA-256 {pin} expires tomorrow\n"
                      for lang, pin in pins.items())
        check_roots(rows, log)
        for wrong in ("", log + log, log.replace(pins["rust"], pins["python"])):
            with self.assertRaises(ValueError):
                check_roots(rows, wrong)
        rows["signed/talos-language-python/metadata/1.root.json"] = (pins["rust"], 100)
        with self.assertRaises(ValueError):
            check_roots(rows, log.replace(pins["python"], pins["rust"]))

    def test_rejects_wrong_binding_even_with_a_consistent_digest(self):
        expected = {"module_sha256": "a" * 64, "initial_root_sha256": "b" * 64,
                    "bundle_id": "talos-language-rust", "abi": 2}
        correct = report(expected)
        self.assertEqual(approval(correct, expected), correct["approval_sha256"])
        for key, replacement in (("module_sha256", "b" * 64), ("initial_root_sha256", "a" * 64),
                                 ("bundle_id", "talos-language-python"), ("abi", 1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                approval(report({**expected, key: replacement}), expected)
        with self.assertRaises(ValueError):
            approval({**correct, "approval_sha256": "c" * 64}, expected)

    def test_version_change_cannot_keep_permission_or_swap_the_release(self):
        name = "talos-language-python"
        identity = dict(bundle_id=name, source="/test", store="/private", initial_root_sha256="a" * 64,
                        version="0.3.1", archive_sha256="b" * 64, archive_bytes=43)
        old = dict(release={"version": "0.3.0"})
        prior = dict(current=old, generation=2, saved_choice="c" * 64)
        release = dict(custom=dict(schema_version=2, bundle_id=name, version="0.3.1", target="portable"),
                       hashes={"sha256": "b" * 64}, length=43)
        selected = dict(current=dict(release=release), generation=3, previous=old)
        preview = dict(bundle_id=name, initial_root_sha256="a" * 64, operation={"install": "0.3.1"},
                       source="/test", destination="/private", blocked=None, prior_selection=prior,
                       proposed_selection=selected)
        version_approval(report(preview), identity, "install", prior)
        for wrong in (dict(selected, generation=2), dict(selected, saved_choice=prior["saved_choice"]),
                      dict(selected, previous=None), dict(selected, current=old),
                      dict(selected, current=dict(release=dict(release, hashes={"sha256": "d" * 64})))):
            with self.assertRaises(ValueError):
                version_approval(report(dict(preview, proposed_selection=wrong)), identity, "install", prior)
        for wrong in (dict(preview, operation="rollback"), dict(preview, prior_selection=None),
                      dict(preview, blocked="expired"), dict(preview, destination="/other")):
            with self.assertRaises(ValueError):
                version_approval(report(wrong), identity, "install", prior)
        with self.assertRaises(ValueError):
            version_approval(report(dict(preview, operation="rollback")), identity, "rollback", prior)

    def test_persistent_choice_rechecks_store_action_and_exact_guest(self):
        common = dict(store="/isolated", bundle_id="talos-language-rust", language="rust")
        expected = dict(common, version="0.3.0", module_sha256="c" * 64)
        prior = "a" * 64
        inspected = dict(expected, operation="inspect_installed_language", selection_sha256=prior)
        common.update(prior_selection_sha256=prior, proposed_selection_sha256="b" * 64)
        plan = dict(common, operation="remember_language_v1", identity=inspected,
                    prior_generation=1, proposed_generation=2)
        choice_approval(report(plan), "remember", expected, prior, 1)
        for changed in (dict(plan, store="/other"), dict(plan, operation="prepare_language_choice_v1"),
                        dict(plan, prior_generation=None), dict(plan, proposed_generation=3),
                        dict(plan, prior_selection_sha256="d" * 64), dict(plan, proposed_selection_sha256=prior),
                        dict(plan, identity=dict(inspected, selection_sha256="d" * 64)),
                        dict(plan, identity=None), dict(plan, identity=dict(inspected, version="0.3.1")),
                        dict(plan, identity=dict(inspected, module_sha256="d" * 64))):
            with self.assertRaises(ValueError):
                choice_approval(report(changed), "remember", expected, prior, 1)
        forget = dict(common, operation="forget_language_v1", identity=None, prior_generation=2, proposed_generation=3)
        choice_approval(report(forget), "forget", expected, prior, 2)
        for changed in (dict(forget, language="python"), dict(forget, identity=inspected)):
            with self.assertRaises(ValueError):
                choice_approval(report(changed), "forget", expected, prior, 2)

    def test_entry_points_supply_distinct_input_and_require_their_own_reply(self):
        self.assertEqual(ENTRY_POINTS, ("print", "pipe", "inline", "rpc"))
        self.assertEqual(session_input("print"), (["--print", "probe"], None))
        self.assertEqual(session_input("pipe"), ([], "probe\n"))
        self.assertEqual(session_input("inline"), (["--inline"], "probe\n/quit\n"))
        flags, request = session_input("rpc")
        self.assertEqual(flags, ["--mode", "rpc"])
        self.assertEqual(json.loads(request), dict(jsonrpc="2.0", id=2, method="agent.run",
                                                   params=dict(prompt="probe", stream=False)))
        self.assertTrue(request.endswith("\n"))
        inline = "Talos inline mode. Type /quit to exit.\n\n> SESSION_OK\n> "
        for mode in ("print", "pipe"):
            check_reply(mode, "SESSION_OK\n")
            for wrong in ("", inline, "error: SESSION_OK", "SESSION_OK\nSESSION_OK"):
                with self.subTest(mode=mode), self.assertRaises(ValueError):
                    check_reply(mode, wrong)
        check_reply("inline", inline)
        for wrong in ("SESSION_OK", inline.replace("SESSION_OK", "error: SESSION_OK"), inline + "again"):
            with self.assertRaises(ValueError):
                check_reply("inline", wrong)
        with self.assertRaises(ValueError):
            session_input("typo")

    def test_rpc_requires_one_correlated_success_without_reporting_private_output(self):
        result = dict(turn_id="turn-1", result="SESSION_OK")
        frame = dict(jsonrpc="2.0", id=2, result=result)
        valid = json.dumps(frame)
        check_reply("rpc", valid + "\n")
        for wrong in [json.dumps(frame, indent=2), valid + "\n" + valid,
                      valid.replace('"id": 2', '"id": 4, "id": 2'),
                      "SESSION_OK", "null", "{}", "[]", "privateSESSION_OK", ""]:
            with self.assertRaises(ValueError):
                check_reply("rpc", wrong)
        for mutation in [dict(id=3), dict(id=2.0), dict(jsonrpc="1.0"), dict(error="privateSESSION_OK"),
                         dict(result="SESSION_OK"), dict(result={**result, "error": "failed"}),
                         dict(result=dict(turn_id=" ", result="SESSION_OK")),
                         dict(result=dict(turn_id="turn-1", result="failure SESSION_OK"))]:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                check_reply("rpc", json.dumps({**frame, **mutation}))
        with self.assertRaises(ValueError) as caught:
            check_reply("rpc", "privateSESSION_OK")
        self.assertNotIn("private", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)

    def test_decoded_rpc_turn_id_cannot_echo_an_escaped_windows_path(self):
        private = r"C:\Users\runner\.talos\bundles"
        frame = dict(jsonrpc="2.0", id=2, result=dict(turn_id=private, result="SESSION_OK"))
        encoded = json.dumps(frame)
        self.assertNotIn(private, encoded)
        with self.assertRaises(ValueError) as caught:
            check_reply("rpc", encoded)
        self.assertNotIn("runner", str(caught.exception))

    def test_pipe_reaches_stdin_and_administration_keeps_stdin_closed(self):
        with patch("subprocess.run") as run:
            run_cli("session", ["talos"], cwd=".", env={}, timeout=90, input_text="probe\n")
            self.assertIsNone(run.call_args.kwargs["stdin"])
            self.assertEqual(run.call_args.kwargs["input"], "probe\n")
            run_cli("status", ["talos"], cwd=".", env={}, timeout=45)
            self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
            self.assertIsNone(run.call_args.kwargs["input"])

    def test_requires_guest_dispatch_and_the_correct_symbols(self):
        languages = ["rust", "python", "go"]
        results = ["rust_sample", "python_sample", "go_sample"]

        def trace(*names):
            return "".join(f'language dispatch provider: "{name}", operation: "list_symbols"\n'
                           for name in names)

        good = trace("rust", "python")
        both = ("rust", "python")
        check_result(languages, results, good, active=both)
        check_result(languages, results, "", active=())
        check_result(languages, results, trace("python"), active=("python",))
        for events, replies, active in [
                ("", results, both), (good, results, ()), (trace("python", "rust"), results, both),
                (good, results, ("python",)), (trace("rust"), results, ("python",)),
                (good + trace("go"), results, both), (good, results[:-1], both),
                (good, ["not_rust_sample", *results[1:]], both), (good, results[::-1], both)]:
            with self.subTest(events=events, replies=replies, active=active), self.assertRaises(ValueError):
                check_result(languages, replies, events, active=active)


if __name__ == "__main__":
    unittest.main()
