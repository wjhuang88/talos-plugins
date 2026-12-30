# Product backlog

## Current priorities

[I006](../iterations/I006-computer-actions.md) delivered the [Windows x64 preview](../releases/computer-0.2.0-windows.md)
and is qualifying Linux semantic actions. [#210](../tasks/computer-actions.md) owns the new
operations. Retain C1 through C4 for the existing previews under #10.

[Browser #9](../tasks/browser-extraction.md#mainline-handoff) delivered
the isolated local fixture in two iterations. [I001](../iterations/I001-browser-local.md)
completed B1–B3. [I002](../iterations/I002-browser-session.md) completed B4–B6.
[I003](../iterations/I003-language-guests.md#delivery) delivered L2 for
explicit local selection. [I004](../iterations/I004-language-releases.md)
delivered L3 for public downloads. [I005](../iterations/I005-regular-languages.md#delivery)
completed L4 with regular Rust and Python downloads and a public lookup
by plugin, target and channel. Talos owns default selection.
**C1** can proceed under [Computer #10](../tasks/computer-extraction.md).
Schedule **C2** or **C3** when the corresponding operator and desktop are available.

P1 denotes the next feature and current preview maintenance. P2 denotes
follow-up work. Order follows dependencies within each series. Planning
does not change the [effective claims](../BOARD.md).

## Active items

| ID | Title | Status | Priority | Decision context | Required reads |
|---|---|---|---|---|---|
| C5 | Invoke a Windows control without capture | Windows preview | P1 | Retain independent event counts and installed-client evidence. | [#210](../tasks/computer-actions.md), [029](../decisions/029-computer-actions.md) |
| C6 | Observe one authorized window | Partial | P1 | Retain Windows evidence at 96 and 144 DPI. Check 200%, multiple displays and disclosure separately. | [Sequence](../tasks/computer-actions.md#delivery-sequence) |
| C7 | Deliver target-bound pointer and key actions | Windows preview | P1 | Extend platform checks without global input. | [Sequence](../tasks/computer-actions.md#delivery-sequence) |
| C8 | Verify platforms and hand off packages | In progress | P1 | Qualify [Linux actions](../tasks/computer-actions.md#linux-semantic-producer) and record installed-client evidence per target. | [Acceptance](../tasks/computer-actions.md#acceptance) |
| C1 | Verify five public packages offline | Proposed | P1 | Confirm checker scope under #10. Keep source acceptance separate from published file identity. | [C1](active/computer.md#c1-check-the-five-published-packages-offline), [024](../decisions/024-computer-source-acceptance.md), [022](../decisions/022-computer-intel-mac.md) |
| L1 | Check language positions in WASM | Proposed | P2 | New task needed. Verify the actual bytes from each independent build. | [L1](active/language.md), [004](../decisions/004-language-packages.md), [prior checks](../lessons/README.md#language-callbacks) |

## Blocked items

| ID | Title | Status | Priority | Decision context | Required reads |
|---|---|---|---|---|---|
| C2 | Windows approval and recovery | Needs operator | P1 | Isolated x64 desktop, installed CLI and TUI. Retain #177. | [C2](active/computer.md#c2-windows-approval-and-recovery), [session checks](../../computer/qualification/semantic/session.md), [024](../decisions/024-computer-source-acceptance.md) |
| C3 | Apple Silicon on one installed host | Needs operator | P1 | Isolated arm64 Mac. Retain #171 and Intel secondary support. | [C3](active/computer.md#c3-apple-silicon-on-one-installed-host), [022](../decisions/022-computer-intel-mac.md), [024](../decisions/024-computer-source-acceptance.md) |
| C4 | Managed lifecycle checks | Needs device and host | P2 | Each platform can proceed separately. The standalone Windows result is narrower. | [C4](active/computer.md#c4-managed-lifecycle-checks), [021](../decisions/021-computer-desktop-sessions.md), [logoff evidence](../tasks/computer-extraction.md#standalone-windows-logoff-on-2026-12-25) |

## Archived index

| Disposition | Record | When to revisit |
|---|---|---|
| Complete | [L4](../tasks/regular-languages.md#public-handoff) | Update the [version index](../releases/index.md#maintain-the-index) after reviewing new public files. Keep [0.3.2 and 0.3.0 recovery](../releases/languages-0.3.2.md#install-or-roll-back) independent per language. |
| Complete | [L3](../tasks/language-migration.md#direct-release-handoff) | Use the [21 verified releases](../releases/languages-0.1.0.md#packages). Any correction requires a new reviewed version and tag under [027](../decisions/027-direct-language-releases.md). |
| Complete | [L2](../tasks/language-migration.md#final-local-handoff) | Keep [#197](../tasks/language-migration.md) and [LANG-004](https://github.com/wjhuang88/talos/issues/616) open. Recheck affected guests after parser, query, runtime or package changes. L3 covers direct downloads. Talos owns built-in retirement. |
| Complete | [B6](../tasks/browser-extraction.md#b6-installed-acceptance) | Repeat [both terminal drivers](../../browser/README.md#verify-an-installed-host) when the helper, host, contract or browser changes. |
| Complete | [B5](../tasks/browser-extraction.md#b5-package-acceptance-on-2026-12-26) | Verify package identity whenever the helper or packager changes. |
| Complete | [B4](../tasks/browser-extraction.md#b4-two-origin-acceptance-on-2026-12-26) | Recheck both origins and cancellation on backend changes. |
| Complete | [B1–B3](../tasks/browser-extraction.md#i001-local-acceptance-on-2026-12-26) | Recheck the local click and cleanup on browser or dependency changes. |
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
