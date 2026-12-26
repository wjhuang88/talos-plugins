# Browser receiving inventory

Status: In Progress

[Receiving #9](https://github.com/wjhuang88/talos-plugins/issues/9) tracks the official interactive executor. At [Talos 68438323](https://github.com/wjhuang88/talos/tree/684383238176d6879dea38f87c019bf8aba11663/plugins), the plugin tree contains the language guests, package tool and Computer workspace. No incubated Browser workspace was present. The BrowserExecutor implementations found under crates were examples and tests. [WEB-007](https://github.com/wjhuang88/talos/issues/452) owns the host contract and installed integration. This repository owns selection and implementation of the official backend.

## Local browser assignment

[Claim #184](https://github.com/wjhuang88/talos-plugins/pull/184) assigns
wjhuang88 / Codex [I001](../iterations/I001-browser-local.md) under #9 on
merge. Start with B1 and review the backend decision before B2 and B3.
Use a standalone locked workspace, ordinary browser-free CI and a separate
Linux x86_64 musl run with a real sandboxed Chromium and disposable local
pages. Check target binding, no replay, denial of the other 17 operations,
cleanup and applicable licenses. Preserve [Talos v2](#development-plan-on-2026-12-26)
and the existing [published Kit pin](../../.github/testkit-release.json).
Record the clean source revision, commands, browser, platform, results and
limitations here. B4 needs its own activation after I001. Keep process
integration, installed acceptance and release outside this assignment.

## Development plan on 2026-12-26

The [migration](https://github.com/wjhuang88/talos/issues/1189) closed with the
interface handoff. [I001](../iterations/I001-browser-local.md) proposes a
local demonstration. [B1–B6](../backlog/active/browser.md) separate backend
development, packaging and installed acceptance. The [local assignment](#local-browser-assignment) covers the first three steps.

The [preview.5 executor](https://github.com/wjhuang88/talos/tree/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor)
and [Talos main at ac854a60](https://github.com/wjhuang88/talos/tree/ac854a60dfc9387f3123c3750b95e6f2b116d343/crates/talos-tools/src/browser_executor)
share tree `7160e825e8e32713f750946d3d7309a116ebc294`.
Use the [v2 operation set](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor.rs#L133-L160)
and [host example](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/reference/I295-BROWSER-HOST-MIGRATION.md#runnable-local-example)
as references. The example uses a deterministic executor.
[Talos #452](https://github.com/wjhuang88/talos/issues/452) remains the route
for the Browser process boundary and installed acceptance.

## Handoff on 2026-12-16

At [Talos 41755820](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/plugins) there is still no interactive backend to copy. Hand off the requirements and links now. Keep #9 at intake for a separate plugin iteration. The [read-only HTTP reader](https://github.com/wjhuang88/talos/blob/4175582024f80c38d0de94694a6c115e71fcaf8b/crates/talos-tools/src/browser_page.rs) and the external BrowserHost example stay with Talos. Neither demonstrates an action in a real browser.

Start the future iteration here after a receiving claim. Record the browser and backend choice, supported targets, license, dependencies, pinned host contract and test instructions. Build the executor and its backend tests from a clean plugin checkout, then package it here. Coordinate contract changes with WEB-007. The host team can develop the shared carrier independently. Stage 5 still requires both sides to verify an installed package against a real browser.

| Talos source | Owner and disposition |
|---|---|
| crates/talos-core/src/tool/browser_arguments.rs and crates/talos-tools/src/browser_executor.rs with its submodules | Talos retains the invocation contract, frame and origin admission, authorization, cancellation and output projection. |
| crates/talos-tools/examples/i295_browser_host.rs, crates/talos-runtime/tests/i295_browser_host.rs and tests/fixtures/browser-host-external/ | Keep SDK compatibility and fixture coverage with the host. |
| [Read-only connector #508](https://github.com/wjhuang88/talos/issues/508) | Retain its separate scope in Talos. |
| Future interactive backend | Develop it in this repository under #9. Track upstream source revisions and notices for any imported components. |

Before implementation, check the effective claim, [frame-aware contract](https://github.com/wjhuang88/talos/blob/684383238176d6879dea38f87c019bf8aba11663/docs/decisions/086-frame-aware-browser-invocation-boundary.md) and approved [shared carrier](https://github.com/wjhuang88/talos/issues/1189) decisions. The receiving owner must record the independent locked build and packaged digest. Integrated acceptance requires an installed official Bundle executing an authorized operation in a real browser, plus frame changes, disconnected targets and stale-reference handling. Record the browser version and link the corresponding host and plugin results.
