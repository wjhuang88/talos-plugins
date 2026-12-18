# 014 Record simulated Computer exchanges for offline checks

Status: Proposed for [#10](../tasks/computer-extraction.md#record-local-computer-replies), effective on merge of [#113](https://github.com/wjhuang88/talos-plugins/pull/113).

The [published preview](../../.github/testkit-release.json) checks native archives. The new [offline format](https://github.com/wjhuang88/talos/blob/4b02f1c30ac539d966f4655cb0101b28300cb747/docs/decisions/146-helper-protocol.md) also lets authors check how a host would interpret a missing reply. Use the [existing fixture build](012-computer-host-checks.md) so that each runner exercises exactly the helper it packages. Keep the host as the sole interpreter of the framing rules.

Use two separate invocations of the local release build with all device features off. Take the request from [v1](../../computer/v1/), then change only its synthetic window ID for the stale case. Require the expected successful exits and exact domain replies. Keep fixture bytes stable across checkout line endings. Bound execution time. Never run an executable supplied by a caller, checkout neighbor, package or download.

Wrap these pairs in synthetic protocol 1.0 frames for `test.computer`. Produce a full exchange, a prefix ending at the second request and a copy with timeout cancellation immediately before the second reply. Compare digests across all six builds and allow an author to save examples in a fresh private location. Keep recordings outside TBND and published artifacts. Use existing build tooling only. Talos needs no new runtime dependency.

Use a separately verified [candidate Kit](../language-ci.md#check-a-protocol-candidate-offline) and matching Talos for offline acceptance. Expect one result and one error for the full exchange and an indeterminate reply for each interruption. Keep the published four-command pin and CI independent of development builds. Record source, digests, checks and limitations in the receiving task. Require independent technical, security and API review and a separate maintainer decision. If checks fail, stop the candidate and keep the last verified fixtures.

These examples use synthetic framing around two independent domain replies. Live sessions, timers, authorization, device effects and recovery still need distinct evidence from Talos and the domain owners.
