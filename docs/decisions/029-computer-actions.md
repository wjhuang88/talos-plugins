# 029 Native actions within one authorized application

Status: Effective on reviewed merge of [#211](https://github.com/wjhuang88/talos-plugins/pull/211)
for [#210](../tasks/computer-actions.md).

## Compatibility

Preserve [the current session](020-computer-session.md) and
[desktop checks](021-computer-desktop-sessions.md). Reuse the
[v1 operation types](https://github.com/wjhuang88/talos/blob/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55/crates/talos-core/src/computer.rs#L96-L157).
At that revision semantic observations return only element tokens.
The [local host](https://github.com/wjhuang88/talos/blob/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55/crates/talos-tools/src/computer_host/local.rs#L480-L525)
checks a closed set of six capabilities and accepts no image.
Never add names, pixels or new actions to a legacy exchange. Select
an extended session explicitly and review new response fields and
image transfer with [#1583](https://github.com/wjhuang88/talos/issues/1583).
Keep setup passive and capability reporting accurate. No implicit
upgrade, fallback or permission prompt.

## Target and content

Use the platform's target-bound provider. Verify the selected user,
session, process generation, window, element, role and permitted action
again at dispatch. Recheck cancellation and expiry. Invalidate old
references when the inventory, observation or relevant state changes.
Consume an action binding before calling the native provider. After
possible dispatch, loss of a trustworthy result means an uncertain
effect. Never retry, switch applications or inject global input.

Expose only bounded, necessary control metadata on the approved path.
Treat labels as untrusted data. Exclude passwords and editable contents.
Keep semantic work possible without capture. Local capture and sending
pixels to a model require distinct decisions. Raw images must be
ephemeral. Reject stale or unverifiable geometry, occlusion or focus
instead of attempting a different input method. Dragging, key chords
and cross-application navigation require separate review.

## Evidence

Build locally for device execution. Use independently observed effects
and a protected neighbor. Require technical, security and API review.
Retain the [source acceptance rule](024-computer-source-acceptance.md)
and [Intel support level](022-computer-intel-mac.md). Keep existing
release files intact. A new public file needs a fresh version, reviewed
checksums, matching host support and separate distribution approval.
