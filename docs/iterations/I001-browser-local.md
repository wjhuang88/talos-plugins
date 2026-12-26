# I001 · One real browser action from a clean checkout

**Complete under [#184](https://github.com/wjhuang88/talos-plugins/pull/184) · 2026-12-26 · Owner wjhuang88 · [Browser #9](../tasks/browser-extraction.md)**

A contributor should be able to build this repository alone, find a button in
an isolated Chromium page, click it once and see a stale click refused. This
tests the private backend. Talos installation and authorization remain in
[B6](../backlog/active/browser.md#b6-verify-an-installed-operation).

## Entry and order

The [prior inventory](README.md#plugin-development-on-2026-12-26) leaves
Computer #157 in place. The next action is a **claim PR for B1–B3 under #9**.
Record its scope, actor and PR in the [Browser task](../tasks/browser-extraction.md)
and [manifest](../../.agent-governance/manifest.toml), update the
[register](../migration.md) and render the [Board](../BOARD.md).
Verify the claim on main before writing backend code. This plan leaves
Browser unclaimed.

| Step | Deliverable | Stop condition |
|---|---|---|
| [B1](../backlog/active/browser.md#b1-prove-isolated-launch-and-shutdown) | Reviewed Rust/CDP choice and a reproducible launch and teardown test | No safe isolation, incomplete cleanup, unsupported build or unresolved dependency license |
| [B2](../backlog/active/browser.md#b2-identify-one-actionable-control) | Bounded, frame-local snapshot that identifies the intended button | Ambiguous identity, sensitive data or descendant content in results |
| [B3](../backlog/active/browser.md#b3-click-once-or-refuse) | Real click and an independently measured refusal after replacement | Unexpected effect, retry, leaked output or uncertain outcome reported as success |

The driver exercises only `tab-list`, `frame-tree`, `snapshot` and `click`.
The test fixture loads the page. Keep the other 17 v2 operations disabled
and include a refusal case for each in ordinary CI. A successful I001
demonstrates this subset on the recorded browser build.

Start on a disposable Linux x86_64 runner with a helper built for
`x86_64-unknown-linux-musl`, a current Talos release target. Check this
build assumption in B1. Supply Chromium separately and record its own
version and platform requirements for this experiment. No user profile,
remote browser, external site, account, global input, screenshot or release.
Do not change Talos, the read-only HTTP connector, Computer or language guests.
Keep the test driver private. Bind each case to a preselected fixture and
block requests outside that fixture before dispatch. The driver cannot grant
access to an installed user session.

## Acceptance run

These are **proposed commands for the implementation**. The workspace and
test do not exist at the planning baseline. Use Rust 1.99.0 and a populated
locked dependency cache. The implementation should document how to select
the trusted local Chromium binary.

```sh
cargo test --locked --offline --manifest-path browser/Cargo.toml
cargo test --locked --offline --manifest-path browser/Cargo.toml \
  --target x86_64-unknown-linux-musl --test local_browser -- --ignored
```

1. Run the first command in ordinary CI with no browser installed. Exercise
   recorded lifecycle events, limits and failure handling. Confirm it does
   not start a browser or use a sibling checkout.
2. On the isolated runner, require the second command to run the real cases.
   A missing browser or zero selected tests leaves acceptance open.
   Use a fixture-owned page with a visible counter and a separate guard.
   Set up the local tab in the fixture. The driver discovers it and takes a
   snapshot before acting.
3. In fresh cases, require one request and one effect for the valid click,
   zero effects on either control for stale or unsupported requests, and no
   replay after a lost response. Cross-check driver counts against independent
   fixture readings. Check cleanup after success, refusal and interruption.

Record source revision and lockfile digest, actual commands, target, Chromium build,
case counts, cleanup, reviewer findings and remaining limits in
[the receiving record](../tasks/browser-extraction.md). Update the contributor
[README](../../README.md) and the new backend guide with the tested procedure.
If the experiment fails, disable the affected path, stop its owned processes
and retain the redacted failure case. Leave dependent tasks blocked.

## Execution record

The planning baseline above comes from [#183](https://github.com/wjhuang88/talos-plugins/pull/183).
On 2026-12-26 [#184](https://github.com/wjhuang88/talos-plugins/pull/184)
activates B1–B3 when merged. Keep Computer #157 unchanged. No other numbered
iteration is active, planned, blocked or in review at selection.

The [implementation in #185](https://github.com/wjhuang88/talos-plugins/pull/185) merged at
`c656a9992b1a5d156dfc631e6476e76e82580fcb`. The [clean source run](../tasks/browser-extraction.md#i001-local-acceptance-on-2026-12-26)
covers B1–B3. The [backend guide](../../browser/README.md) gives the tested
commands. Keep #9 open for frame changes and installed acceptance.
