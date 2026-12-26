# Product backlog

## Current priorities

Start with **B1** under [Browser #9](../tasks/browser-extraction.md).
The first [iteration](../iterations/I001-browser-local.md) ends
at one verifiable action in a local browser. **C1** can proceed independently
under [Computer #10](../tasks/computer-extraction.md). Schedule **C2** or
**C3** when the corresponding operator and desktop are available.

P1 denotes the next feature and current preview maintenance. P2 denotes
follow-up work. Order follows dependencies within each series. Planning
does not change the [effective claims](../BOARD.md).

## Active items

| ID | Title | Status | Priority | Decision context | Required reads |
|---|---|---|---|---|---|
| B1 | Select and isolate Chromium | Active on merge | P1 | [Claim #184](../tasks/browser-extraction.md#local-browser-assignment). Prove safe launch and cleanup before committing to a client. | [B1](active/browser.md#b1-prove-isolated-launch-and-shutdown), [host v2](active/browser.md#required-reads), [I001](../iterations/I001-browser-local.md) |
| B2 | Return a frame-local snapshot | Planned | P1 | After B1. Exclude protected fields and child content. | [B2](active/browser.md#b2-identify-one-actionable-control), [host v2](active/browser.md#required-reads) |
| B3 | Click once and refuse stale targets | Planned | P1 | After B2. Count effects independently, including a lost reply. | [B3](active/browser.md#b3-click-once-or-refuse), [host v2](active/browser.md#required-reads) |
| B4 | Preserve frame and session boundaries | Next | P1 | After B3. Exercise two origins, replacement and disconnect. | [B4](active/browser.md#b4-frame-and-session-changes), [host v2](active/browser.md#required-reads) |
| C1 | Verify five public packages offline | Proposed | P1 | Confirm checker scope under #10. Keep source acceptance separate from published file identity. | [C1](active/computer.md#c1-check-the-five-published-packages-offline), [024](../decisions/024-computer-source-acceptance.md), [022](../decisions/022-computer-intel-mac.md) |
| L1 | Check language positions in WASM | Proposed | P2 | New task needed. Verify the actual bytes from each independent build. | [L1](active/language.md), [004](../decisions/004-language-packages.md), [prior checks](../lessons/README.md#language-callbacks) |

## Blocked items

| ID | Title | Status | Priority | Decision context | Required reads |
|---|---|---|---|---|---|
| C2 | Windows approval and recovery | Needs operator | P1 | Isolated x64 desktop, installed CLI and TUI. Retain #177. | [C2](active/computer.md#c2-windows-approval-and-recovery), [session checks](../../computer/qualification/semantic/session.md), [024](../decisions/024-computer-source-acceptance.md) |
| C3 | Apple Silicon on one installed host | Needs operator | P1 | Isolated arm64 Mac. Retain #171 and Intel secondary support. | [C3](active/computer.md#c3-apple-silicon-on-one-installed-host), [022](../decisions/022-computer-intel-mac.md), [024](../decisions/024-computer-source-acceptance.md) |
| C4 | Managed lifecycle checks | Needs device and host | P2 | Each platform can proceed separately. The standalone Windows result is narrower. | [C4](active/computer.md#c4-managed-lifecycle-checks), [021](../decisions/021-computer-desktop-sessions.md), [logoff evidence](../tasks/computer-extraction.md#standalone-windows-logoff-on-2026-12-25) |
| B5 | Build a native Browser TBND | Needs agreement | P2 | After B4 and a reviewed Browser process contract. Raise the open questions in B1. | [B5](active/browser.md#b5-package-a-native-candidate), [Talos #452](https://github.com/wjhuang88/talos/issues/452) |
| B6 | Run the installed Browser Bundle | Needs consumer | P2 | After B5 and the Talos opt-in path. Require real denial, approval and recovery. | [B6](active/browser.md#b6-verify-an-installed-operation), [host v2](active/browser.md#required-reads) |

## Archived index

| Disposition | Record | When to revisit |
|---|---|---|
| Transferred | [Rust and Python #4](../tasks/language-extraction.md#current-language-handoff) | New guest work gets its own receiving task. |
| Closed | [Signed candidates #26](../tasks/signed-candidates.md), [TBND #31](../tasks/tbnd.md), [author tools #50](../tasks/independent-authors.md) | Consult the relevant compatibility evidence before changing packaging. |
| Deferred | [Signing #80](../tasks/github-releases.md#hold-on-2026-12-21), [platforms #81](../tasks/distribution-followup.md) | Revisit only on a separate decision about keys or delivery channels. |

## Reading rules

Read the linked task and its prerequisites before claiming a slice.
Follow the [procedure map](../procedures.md) and use the existing
[migration register](../migration.md) for host and receiving issues.
Record evidence in the receiving task, then update this queue.
Keep [iteration baselines](../iterations/README.md) and release receipts
available when priorities change.
