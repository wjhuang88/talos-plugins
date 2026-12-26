# Browser executor

Parent [plugin #9](https://github.com/wjhuang88/talos-plugins/issues/9) ·
Host [WEB-007 / #452](https://github.com/wjhuang88/talos/issues/452) ·
[Receiving record](../../tasks/browser-extraction.md#development-plan-on-2026-12-26)

The first user of the backend is a plugin developer testing a disposable
page. The eventual user selects an installed Bundle and authorizes a specific
action in Talos. Only B6 demonstrates that second path. See the
[backlog](../PRODUCT-BACKLOG.md) for dependencies and [I001](../../iterations/I001-browser-local.md)
for the first run. [Claim #184](../../tasks/browser-extraction.md#local-browser-assignment) delivered B1–B3.
[Claim #186](../../tasks/browser-extraction.md#installed-fixture-assignment) delivered B4–B6 in [I002](../../iterations/I002-browser-session.md).

## Required reads

Use Talos `v0.12.0-preview.5` as the initial reference. Recheck it against
the host revision proposed for integration.

- [ADR 086](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/decisions/086-frame-aware-browser-invocation-boundary.md)
  and the [v2 operation table](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/proposals/WEB-007-F-frame-aware-browser-contract.md#versioning-and-operations)
  define explicit negotiation of `talos.browser.executor/v2`. Compare all
  21 operations with [BrowserRequest](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor/request.rs).
  Refuse unsupported operations. Never downgrade to v1.
- The [executor interface](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor/host.rs#L101-L117)
  and [output types](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor/output.rs)
  separate Talos admission, grants and projection from backend target checks,
  data minimization and effects. A reference identifies a target. Only the
  host can authorize the call.

## B1 Prove isolated launch and shutdown

**P1 · Complete in I001.** Compare a maintained Rust Chromium
DevTools Protocol (CDP) client with a small Rust adapter over an existing
transport. Timebox the comparison to one engineering day. Check private
transport, target events, redirect control, cancellation, licenses, notices,
locked dependencies and Linux musl build support. Use an operator-supplied
Chromium in a disposable environment. Keep the sandbox enabled and use a
fresh private profile.

From a clean, standalone Rust workspace, start a local page twice in separate
runs. Force an early exit in a third run. Each run must leave no owned browser
process, listening endpoint or profile behind. Record compiler, target, browser
build, commands and results in #9. Propose the selection in a reviewed decision
before B2. If neither option works, record the failed condition and leave
B2 and B3 blocked.

## B2 Identify one actionable control

**P1 · Complete in I001.** Given a test-owned tab with a button, a password field
and a child document, when a local driver requests `tab-list`, `frame-tree`
and a top-frame `snapshot`, then it receives bounded, opaque references and
the button's role and safe name. No password value, child content, raw DOM,
driver identifier or profile path may appear in the output or diagnostics.
Replace the snapshot and check that the old element no longer resolves.
Unsupported requests must produce zero browser actions.

## B3 Click once or refuse

**P1 · Complete in I001.** Given the selected document and fresh references,
when the test driver requests one `click`, then the fixture independently
counts one effect on the selected button and zero on the guard. Replace the
document with an identical-looking one before dispatch. The old request must
fail with zero effects. Repeat with a detached element. Drop a response
after dispatch and require an indeterminate result with no second attempt.
Check identity immediately before acting and again before releasing an
observation. If the backend cannot bind the effect to the intended document
or stop navigation to an unapproved origin before sending a request, keep
the operation disabled and record the gap.

## B4 Frame and session changes

**P1 · [Verified in I002](../../tasks/browser-extraction.md#b4-two-origin-acceptance-on-2026-12-26).** Use two loopback origins and same-named frames.
Exercise frame-local `read` and the B3 click in a selected child. Rebuild the
frame, change its origin, switch away and back, and disconnect the browser
in separate cases. Expect zero actions against a replacement, no sibling
content and no reuse of stale references. In a separate redirect case,
require zero requests to the unapproved destination.
Cancel before dispatch and after possible dispatch. Distinguish known
non-execution from an uncertain effect.
Suppress late results. Keep unsupported cross-frame cases disabled. Record
the browser version and an outcome for each case under #9.

## B5 Package a native candidate

**P2 · [Verified in I002](../../tasks/browser-extraction.md#b5-package-acceptance-on-2026-12-26).** Take the following
questions to #452 during B1. The local tests can run while they are open.

| Agreement needed from Talos | What this repository can supply |
|---|---|
| Component identity, capability version, ABI, process launch, browser ownership, cancellation and teardown | A proposed mapping and lifecycle traces from the disposable fixture |
| Binding of admitted calls, trusted frame changes, invalidation and uncertain outcomes across the process boundary | Typed success and refusal examples with counts and no page data |
| Response size and disclosure rules | A boundary case for the [16 KiB recorded payload](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/decisions/146-helper-protocol.md#recording-format-for-the-trial) versus a browser read of up to 32 KiB. Exclude screenshots pending separate transport review. |

The [Computer session](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/decisions/155-computer-session.md)
does not establish a live Browser carrier. After agreement, build a locked
helper from clean source, include licenses and notices, and inspect each
[schema 4 TBND](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/decisions/136-native-tbnd-inspection.md)
with the pinned CLI and Kit. Record each tool version and digest. Require
matching target, helper and archive digests. Reject a different target and a
modified payload. Compare proposed targets with the Talos release matrix
before naming any supported platform.

## B6 Verify an installed operation

**P2 · [Verified in I002](../../tasks/browser-extraction.md#b6-installed-acceptance).** Given a clean
profile and the exact checked package, when the operator declines, then the
fixture sees zero dispatches. With explicit authorization it sees a single
click. Recheck frame replacement, wrong origin, disconnect, cancellation
and cleanup through the installed path. Withdrawal must prevent launch.
Restoring the same verified candidate must require fresh authorization.
Link both revisions, installation and recovery instructions, target, digests,
browser build and independent results in #9 and #452. Publication requires
a separate decision.
