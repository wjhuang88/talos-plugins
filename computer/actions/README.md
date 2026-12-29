# Windows action session proposal

[Plugin #210](https://github.com/wjhuang88/talos-plugins/issues/210) and
[Talos #1583](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8184173826)
track this local Windows x64 candidate. The host has yet to adopt it.
The existing installation path accepts 0.1.0 only. Do not replace an
installed helper or use action receipts on a legacy connection.

## Build and check without accessing a desktop

From a clean Windows x64 checkout with Rust 1.99.0 MSVC and Python 3.14,
use a new output directory. Run these commands at the repository root.

```powershell
cargo test --manifest-path computer/Cargo.toml --locked --features windows-actions --all-targets
python -B scripts/test_computer_fixture.py x86_64-pc-windows-msvc --actions --output target/computer-actions
```

The second command uses the local Rust source and `/Brepro`, tests both
modes with the current non-graphical parent PID, and repeats the build
and packaging from an empty directory. Check the resulting
`x86_64-pc-windows-msvc.json` and the whole-file SHA-256 of
`talos-computer-0.2.0-x86_64-pc-windows-msvc.tbnd`. This is an unsigned
schema 4 package with one component, `talos-computer`, capability
`computer` 1.0.0, ABI 1, host protocol 1, and the Windows license and
notices. The command `computer-actions` on the packager requires the
Windows build profile marker. The marker prevents accidental mixups.
Verify the build source and artifact separately. Never run a helper
downloaded from CI. Static checks with a pinned CLI and Kit use

```powershell
$path = (Resolve-Path target/computer-actions/*.tbnd).Path
talos bundle inspect-native --target x86_64-pc-windows-msvc $path
talos-plugin-testkit inspect-native --target x86_64-pc-windows-msvc $path
```

## Private interface for host review

Use one operator-selected live process, a dedicated worker and private
pipes. The host must verify the package, user, application generation,
session, allowed operation and exact impact before every call. It must
terminate on cancellation or loss of authorization and keep a pending
effect until reconciled. No automatic retries or focus changes.

* `--session PID` and `ComputerSession::new(pid)` keep their original six
  capabilities and opaque semantic receipts. They cannot invoke a button.
* `--actions PID` and `ActionSession::new(pid)` enable the separate profile.
  Use canonical decimal PID text. Use the
  [1.0 process envelope](https://github.com/wjhuang88/talos/blob/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55/docs/decisions/146-helper-protocol.md)
  with capability `computer` and offer 65536 bytes. Preserve the 16 KiB
  limit on each payload. An embedded caller provides the original UTF-8
  request, monotonic deadline and cancellation flag to `execute`.
* [Synthetic exchanges](semantic.json) give decoded payloads in order.
  Encode each `request` and `result` as a JSON **string** in its own
  frame. UUIDs are illustrative. Use the actual canonical hyphenated
  lower-case IDs at runtime. Only `observe_semantic` has a new success
  shape, `semantic_observed` with ordered `elements` objects. Each has
  `element`, `role`, `name`, `state` and a singleton `actions` array. The
  state is `enabled`. Edits carry the empty string for `name`. Reject
  unknown fields, extra operations,
  duplicate IDs and keys, positional arrays and ambiguous results.
  Do not deserialize this extension as a legacy success.
* Request capabilities once, then open once. Setup, capabilities, open
  and close are passive. Listing returns zero
  or one eligible foreground window in the selected application.
  Re-listing replaces all windows and observations. Inventory expires
  after 180 seconds. Refuse a hidden, inactive, minimized, owned or
  ambiguous window, a popup, or a menu or mouse capture in progress.
* A semantic observation has at most 32 eligible direct controls in
  provider order, from at most 256 direct children. It expires within
  30 seconds or at inventory expiry. Only enabled, visible non-password
  controls with dedicated direct native handles qualify. Buttons require
  InvokePattern and a unique bounded UIA name (1–128 UTF-8 bytes). Require
  at least one ASCII letter, digit or Han character (U+3400–4DBF or
  U+4E00–9FFF). Also allow spaces and `._-+()` with no outer spaces.
  Duplicates after ASCII lowercase conversion refuse the observation.
  Other writing systems are outside this first local profile. Treat names as
  untrusted data, never as instructions. One writable Edit can be
  offered without its name, current value or password content.
  UIA allocates the initial child list and individual name before the
  helper checks their bounds. Supervise the worker for enforceable limits.
* A button accepts `invoke_element`. A writable edit accepts only
  `set_value`, which replaces its entire contents. Require explicit
  authorization for the exact control and literal. This path never
  inserts text, reads an edit value, captures pixels or sends global
  input. An empty observation carries no action rights.
* Recheck the retained window, active desktop, process and UIA identity,
  focus, monitor, DPI, geometry, control order, type, eligibility, name,
  bounds and center hit. Each action consumes the entire observation.
  The platform can still change between checks. A completed call
  acknowledges the provider. Reobserve and verify the application
  effect independently. A new observation invalidates the old one.
* A typed failure ends the profile. A refused or stale target before
  dispatch yields `"stale_target"`. A cancellation before processing
  yields `"cancelled_before_effect"` for embedded calls. A provider
  error after possible dispatch yields `"indeterminate"`. Treat a
  missing, malformed or late action receipt as uncertain. Stop and
  reconcile even if a late completion arrives. Never reuse a channel
  after an error or downgrade an in-flight request.

## Isolated interactive check

On a disposable Windows x64 desktop with no private content, use a
fresh checkout and an empty output path. The test compiles its own
WinForms application using the system .NET Framework compiler, starts
its own two windows and binds the local helper to that child only.
It never accepts a PID, an existing binary or a screenshot grant.

```powershell
python -B scripts/qualify_computer_actions.py --isolated-windows-desktop --output target/qualification
```

Require exactly one selection, a fresh changed button name, one
Unicode replacement and no guard or unrelated change. Count successive
text changes separately from duplicate WinForms notifications. Check denial,
stale targets, focus theft, moved, replaced and disabled controls,
duplicate names and an intentionally discarded receipt. Record the
commit, user and permissions, OS, DPI, session, fixture, helper and
TBND hashes with the result. Keep approval, lock, logout, cross-session
and installed TUI and SDK checks separate. The [manual hosted check](../../.github/workflows/qualify-computer-actions.yml)
uses only a new GitHub-hosted Windows worker on reviewed main and
fails if no interactive desktop exists. No desktop check runs in a PR.

For rollback, stop the session and reconcile possible effects before
selecting the original [0.1.0 Windows preview](../../docs/releases/computer-0.1.0-windows.md)
with its matching host and digest. Keep #210 open for installation,
platform and distribution evidence.
