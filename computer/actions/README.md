# Native action sessions

All five visual targets now use the [same twelve operations](compatibility.md).
Select `windows-actions`, `macos-visual` or `linux-visual`. The same Linux
file supports X11 and [a dedicated Sway](../integrations/sway/README.md).
The host must explicitly select the route and verify the whole offer
before opening a visual session. Use [the fixtures](profiles.json) when
checking a new provider. Keep each unpublished package in its own
directory, identified by target, source, feature and whole-file digest.

Use [Linux AT-SPI](../qualification/linux/actions/README.md) or
[macOS AX](../qualification/macos/README.md#isolated-semantic-actions)
for the unpublished seven-operation producers. They use the
[semantic payloads](semantic.json) with no attachments. Keep each
application and helper in the same isolated local login. On all new
action builds `set_value` requires a nonempty string without NUL. The
legacy profile and historical binaries are unchanged.

## Unix button exercise

[Six synthetic exchanges](buttons.json) describe the synthetic
[X11](../qualification/linux/actions/README.md#isolated-x11-button-images)
and [macOS](../qualification/macos/README.md#isolated-button-images)
profiles. The [replay test](../src/domain/session/actions/tests.rs)
uses the GTK fixture layout at 1×, a generated in-memory frame and
a single point inside the first button. The image reply in this
example is followed immediately by 269112 raw PNG bytes on the
private pipe. The JSON file contains only payloads. Real callers must
use the negotiated operations, returned dimensions, byte count and
fresh IDs. Never reuse a sample ID, position or length.

This exercise uses one click from the complete [visual contract](compatibility.md).
Require fresh local observation and action approvals. A click activates
the matched AX or AT-SPI button without moving the pointer.
For the extended exercise see [Linux](../qualification/linux/actions/README.md#complete-local-actions)
and [macOS](../qualification/macos/README.md#complete-local-actions).
Both need explicit application support for keys. Keep the separate
seven-operation packages for [earlier installed Unix clients](../../docs/tasks/computer-actions.md#unix-host-candidate-on-2026-12-31).
No image disclosure to a model or distribution is approved.

## Published Windows action session

[Plugin #210](https://github.com/wjhuang88/talos-plugins/issues/210) tracks the
[Windows x64 0.2.0 preview](../../docs/releases/computer-0.2.0-windows.md).
[Talos #1583](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8213741587)
completed the [installed client checks](../../docs/tasks/computer-actions.md#installed-windows-clients).
Use the release download for static comparison. For TUI or SDK execution
of that preview use a trusted local build at [the producer commit](https://github.com/wjhuang88/talos-plugins/tree/bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf)
and [I436](../../docs/releases/computer-0.2.0-windows.md#isolated-execution-and-rollback).
The legacy installation path accepts 0.1.0 only. Do not replace an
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
* `--actions PID` enables the separate profile.
  Use canonical decimal PID text. Use the
  [1.0 process envelope](https://github.com/wjhuang88/talos/blob/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55/docs/decisions/146-helper-protocol.md)
  with capability `computer` and offer 65536 bytes. Preserve the 16 KiB
  limit on each payload. An embedded caller provides the original UTF-8
  request, monotonic deadline and cancellation flag. Use
  `ActionSession::new(pid)` and `execute` for semantics only.
  Use `ActionSession::with_images(pid)` and `exchange` for the executable's
  attachment-aware behavior. Negotiate once on the selected interface.
* [Semantic exchanges](semantic.json) give decoded payloads in order.
  Encode each `request` and `result` as a JSON **string** in its own
  frame. UUIDs are illustrative. Use the actual canonical hyphenated
  lower-case IDs at runtime. The `observe_semantic` result is
  `semantic_observed` with ordered `elements` objects. Each has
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

## Windows images and directed input

The [visual sample](visual.json) exercises twelve **synthetic** payloads.
The two pixels and mock destinations test framing and references. Use
the WinForms app below for actual targeting. Follow
[the shared wire constraints](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8185513061).
Both callers must treat the reported capabilities as an upper bound.
The helper checks Windows Graphics Capture support and the
`IncludeSecondaryWindows` property without creating a target. If
available, the visual profile appends `observe`, `click`, `scroll`,
`type_text` and `press_key` in that order. Otherwise it preserves the
seven semantic operations. A visual client must stop at that point.
Do not infer a grant from a capability.

Require separate local capture and model disclosure decisions and a
compatible model for a chat observation. On denial never send `observe`.
Any separate image-free selection needs its own authorization. Limit this profile to
known, isolated apps with synthetic contents. A custom surface can draw
anything. Treat every label and pixel as untrusted. Never persist a
capture in a file, JSON, terminal transcript, audit or ordinary history.

1. A matched successful `observe` returns `observed` with the window
   observation, empty `elements`, actual client `width` and `height`,
   `scale_milli` and `png_bytes`. Read exactly that many raw PNG bytes
   **immediately** after this result under the same request deadline.
   There is no extra length word. Read no image on other replies.
   Validate an 8-bit RGB, non-interlaced PNG, exact dimensions, scale
   from 1000 to 5000, maximum 2 MiB, each side at most 2048 pixels and
   at most 4,000,000 pixels. The bound also applies to the captured
   outer frame before cropping. The small test PNG in
   [the Rust fixture](../src/domain/session/actions/visual.rs) has
   SHA-256 `39a4a236de565d09dc79a656c9b4c6848654601dfafa2614b34e428887c5d8ad`.
2. The native source is the single inventoried HWND. Require a matching
   per-monitor-aware window and DWM bounds. Disable cursor and secondary
   window capture. Refuse translucent client pixels. Crop to the client
   area, mask the native edits and encode with WIC in memory. Require a
   flat set of at most 32 visible direct child windows with matching UIA
   identities, owner thread, DPI and bounds. Refuse password controls,
   nested HWNDs and unsupported roles. Every direct UIA element must
   have a unique matching native child. A virtual control, including a
   separate title bar, can prevent capture. Use the borderless fixture.
   No whole-screen fallback.
3. The host must terminate a blocked worker, discard any incomplete or
   late result and revoke both image and input on stop, takeover, lost
   authorization or context change. Move the optional embedded
   `ActionImage` once via `into_live_png` before the next exchange or
   session drop. Enforce the earlier of host
   and helper expiry. For pipes start the 30-second observation budget
   at request send, capped by inventory lifetime. Never pipeline a new
   request before the last image byte. New observations replace all
   prior references regardless of type.
4. Admit each effect separately. Require a fresh visual observation
   for each input, even after a successful gesture. Recheck the target,
   focus, DPI, layout, hit point and active desktop. Only synchronous
   messages to the verified child are permitted. No cursor motion,
   foreground switch, global input, clipboard, chords or drag. The OS
   cannot make provider checks and effects atomic. Loss of either half
   of a gesture is indeterminate. Verify actual effects independently.

Use this profile only with a qualified application that changes its
canvas UIA name with every change of destination or effect. Observe the
same nonempty name of at most 128 UTF-8 bytes through delivery. It stays
private. On the current unpublished candidate require a different
nonempty marker on that same target after a click, wheel or key pair.
Require unchanged siblings. For insertion check the collapsed caret
after the exact UTF-16 advance. A successful message with no matching
change is indeterminate. An arbitrary repaint without a corresponding change cannot be
detected by this check. Never recapture pixels to test freshness on an
input grant. The Windows last-input tick must remain stable through
observation and delivery. A local confirmation on the same interactive
desktop can itself invalidate the observation. Keep that refusal, never
reset the tick or relax consent. The host must arrange independent review
or decline the action. Sampled ticks alone cannot prove absence of takeover.
The host still owns revocation and interruption.

| v1 operation | Eligible recipient and limits |
| --- | --- |
| `click` | One enabled custom, group or pane leaf at `target.pixel`. Use zero-based coordinates from the client image with no DPI conversion. Standard buttons use semantic invocation. |
| `scroll` | Same recipient. One axis only, 1 to 3 wheel steps. Negative vertical scrolls down and positive horizontal scrolls right. |
| `press_key` | The unique focused custom surface. One complete Enter, Escape, Tab, Backspace or arrow gesture. Send a lower-case v1 token. |
| `type_text` | One writable focused native Edit with a stable insertion point and no selection. Insert 1 to 4096 UTF-8 bytes, excluding controls, line separators and bidirectional formatting controls. This uses Unicode replacement of an empty selection. IME composition is outside this test. |

## Isolated interactive check

On a disposable Windows x64 desktop with no private content, use a
fresh checkout and an empty output path. The test compiles its own
WinForms application using the system .NET Framework compiler, starts
its own two windows and binds the local helper to that child only.
It never accepts an external PID or binary. The default check takes
no screenshots.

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

On a disposable, unlocked Windows desktop that supports the WGC profile,
opt in to local capture of **only the new synthetic test form**. This
command builds the same helper once for both suites and reproduces
its bytes from scratch. No model or external recipient receives pixels.

```powershell
python -B scripts/qualify_computer_actions.py --isolated-windows-desktop --visual --output target/visual
```

With `--visual` require twelve names **before opening** in both
suites. The semantic `success` case verifies the three operations
absent from the [visual transcript](visual.json). Keep the old Windows
selector (seven or twelve) only for the separately chosen older route.

The new `sample` opens a separate synthetic form with a ready canvas.
Follow the transcript without a preliminary invocation. Require
`0 1 1 1 1 1 1` in the seven counters below. Check scroll, click,
right key and insertion independently after each action. The application
moves its own focus to the edit after the key check. Refuse any mismatch
before another observation. Close the session normally.

The original visual `success` [fixture](../qualification/windows/uia/visual-app.cs) has a
400 × 260 client area. Select 待办, check 已选择, scroll down at (81, 140)
to reveal Sample B, click to open details and verify 已完成. Both pointer
gestures must hit exactly (61, 60) inside the canvas. Check a Right
key gesture and insert 中文✓ between L and R. The seven counters in
`FINAL` count invocation, wheel, mouse down, mouse up, key down, key up
and insertion. Require exactly one each and zero wrong or guard events.
Check blue, yellow and green in successive frames. Under an overlapping
magenta window the target must stay blue and the covered click must
fail. Also exercise focus, disabled overlay, dialog, expiry, process
exit, stale references, ignored wheel and edit messages and a lost scroll
reply. Discard pixels in memory.

Record actual DPI separately at 96, 144 and 192 DPI. Use a new output
directory each time. Add `--second-monitor` to require a real cross-screen
move and refusal of the old observation. A single monitor cannot satisfy
this check. Wrong-scope approvals, takeover, lock and logout require
independent installed-host or device evidence. On the manual workflow
select `visual` explicitly to request the local fixture capture.

For rollback, stop the session and reconcile possible effects before
selecting the original [0.1.0 Windows preview](../../docs/releases/computer-0.1.0-windows.md)
with its matching host and digest. Keep #210 open for the
[remaining device and platform work](../../docs/tasks/computer-actions.md#next-windows-operator-checks).
