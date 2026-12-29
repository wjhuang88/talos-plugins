# Native window observation and actions

Status: In progress

[Plugin #210](https://github.com/wjhuang88/talos-plugins/issues/210) ·
[Talos #1583](https://github.com/wjhuang88/talos/issues/1583) ·
[Claim #211](https://github.com/wjhuang88/talos-plugins/pull/211) ·
wjhuang88 / Codex

## Assignment

[I006](../iterations/I006-computer-actions.md) implements the native side of
COMPUTER-008 under [decision 029](../decisions/029-computer-actions.md).
Keep [#10](computer-extraction.md) for 0.1.0 maintenance. The new assignment
covers the native adapters, capability declarations, isolated fixtures,
conformance, packaging and qualification of new operations. Talos owns
the public protocol, supported versions, approvals, model disclosure,
execution loop, recovery and acceptance of the installed TUI and SDK.

## Delivery sequence

1. **C5 Windows controls.** Select an enabled named button in a window
   with other controls. Invoke it once without requesting pixels. Confirm
   the target changed using an independent counter and a fresh observation.
   Check stale, ambiguous, protected, denied and cancelled cases. Preserve
   whole-value replacement and keep other controls out of its target set.
2. **C6 Window images.** Bind a short-lived observation to the selected
   window, process, pixel extent, scale and focus. Check 100%, 150% and
   200% DPI, cross-monitor movement, occlusion and withdrawal. Verify two
   overlapping windows with distinct markers. Check no capture on denial,
   no unapproved disclosure and no retained image in logs or history.
3. **C7 Targeted input.** Click and scroll on a fresh observation and
   test Unicode insertion and individual keys separately from replacement.
   Exercise a custom surface. Require zero guard events on focus theft,
   new dialogs, lock, process exit, movement, resizing and stale input.
   Stop or withdrawal prevents subsequent dispatch. Reconcile a lost
   receipt independently and demonstrate no replay.
4. **C8 Platform handoff.** Verify macOS AX and Screen Recording
   independently. On Linux distinguish X11 from Wayland. Test separate
   source and input availability, including a window with no pointer
   grant. Keep Intel Mac secondary. Require per-operation evidence before
   declaring support. Coordinate versioned TBNDs and rollback with Talos.

## Acceptance

On an isolated Windows x64 desktop, select the to-do view, scroll to
sample B, open details and verify its status. Check each effect in the
test application. Record the independent event count, protected window,
stale references, cancellation, helper exit and recovery. Use the same
candidate for standard controls and the approved custom surface. Repeat
through ordinary TUI chat and the minimal Rust SDK host with #1583.

Start at [2fcaa842](https://github.com/wjhuang88/talos-plugins/commit/2fcaa842d4c17713c524940a43d56660a333b068)
and [Talos 2bf91603](https://github.com/wjhuang88/talos/commit/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55).
Use locked Rust 1.99.0 builds and the [published preview.5 CLI and Kit](computer-extraction.md#talos-v0120-preview5-on-2026-12-25)
for package inspection. Record producer SHA, native environment, permissions,
host revision, tool versions, archive and helper digests, CI, independent
review and the limits of each run. Follow [decision 024](../decisions/024-computer-source-acceptance.md)
for carrying results forward. Keep build, simulated tests, real devices,
installed-host acceptance and publication separate.

At intake the [five existing previews](../releases/index.md#contents) have
no delivery evidence for these new actions. The operator must be able to
return to the matching 0.1.0 package after resolving any pending effect.
Keep this issue open while any required platform or host evidence is missing.

## C5 local producer

The [explicit Windows profile](../../computer/actions/README.md) and
[synthetic payloads](../../computer/actions/semantic.json) implement the
[proposed split](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8184572036).
The [extended semantic shape](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8184557636)
keeps the v1 operation and adds typed elements only in the action profile.
The [host intake](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8184173826)
confirms that old hosts require 0.1.0. Keep 0.2.0 local, with separate
checks for the legacy and extended entry points. Record the native tests,
installed-host acceptance and distribution decision separately.

### C5 isolated Windows result

[PR #212](https://github.com/wjhuang88/talos-plugins/pull/212) merged at
`1bcaeac9809c2c1ee27aaa8d33df72c4a7a667ab` after three independent
reviews and [22 passing checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52517686251).
On 2026-12-29 the [isolated manual job](https://github.com/wjhuang88/talos-plugins/actions/runs/52523717299/job/162499342057)
used GitHub's Windows Server 2025 image 20261213.340.1, x64 MSVC,
10.0.26100, session 2 at 96 DPI and Rust 1.99.0. The manual job allowed
only its locally built WinForms target under the same unlocked user,
with no capture or global input. Fixture SHA-256 was
`a1e4ea92932fbd9217ad8220a3e5e308a7c5d755cb4bb041c22bdb53a2962e92`.
All 13 cases passed. One invocation and one Unicode replacement were
observed. The independent lost-reply case counted one invocation.
Denial, stale and wrong targets caused no changes. All guard counts
were zero. This was a private pipe caller, before installed-host review.

The [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/52523625844/job/162499021390),
PR and local job reproduced a 723,456-byte helper
`8a58e5ab8b885c2a24072c333644e1117987cad19eb2007a3e261c09738dcbb3`
and a 293,868-byte Windows actions TBND
`b84dc1fe457b7b1fb4803a60983880c58902792ea9af372d568b7d7528c2a714`.
Both passive entries and the preview.5 CLI and Kit static reports
matched. Preserve [the host receipt](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8186087488)
and [the producer receipt](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8186088250).
This semantic-only result does not qualify new visual actions.

## C6 and C7 Windows handoff

Use the [action profile and desktop procedure](../../computer/actions/README.md#approved-images-and-directed-input)
with [the visual test vectors](../../computer/actions/visual.json).
[Talos I436](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8185481805)
owns [the host boundary](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8185513061).
An observation carries a separate in-memory PNG. The consumer must
review disclosure and the exact action independently. The helper
never infers a desktop grant, transfers focus or retries a gesture.

The build reuses the already locked Windows 0.62.2 crate for WinRT,
D3D11, WGC and in-memory WIC encoding. Compare the complete runtime
dependency and license graph for both Windows profiles before using
the same notices. The local DLLs, .NET compiler, WinForms target and
test driver are outside the bundle. The Test Kit checks the archive
and standard frame envelope. Its v1 checks alone cannot qualify an
image attachment or a device effect.

Keep separate receipts for the 0.2.0 build, isolated native desktop,
physical DPI and multi-monitor cases, and ordinary TUI and SDK
installation. Carry forward only the evidence allowed by decision 024.
Leave public 0.1.0 files intact.
