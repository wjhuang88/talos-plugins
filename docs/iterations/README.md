# Iterations

Owner: wjhuang88

## I006 selection on 2026-12-29

[I006](I006-computer-actions.md) starts [#210](../tasks/computer-actions.md)
under #211. Verify a Windows x64 button invocation without screen capture
before adding visual actions and keyboard input.

## I005 completion on 2026-12-29

[I005](I005-regular-languages.md#delivery) delivered
[L4](../tasks/regular-languages.md#public-handoff) under #206.
The two 0.3.2 downloads and the version index are public.
I001 through I005 are complete. No numbered iteration is active.
Retain the separate Computer assignment and the [backlog](../backlog/PRODUCT-BACKLOG.md).

## I005 selection on 2026-12-29

[I005](I005-regular-languages.md) takes up [#205](../tasks/regular-languages.md)
on merge of #206. Keep the separate Computer assignment unchanged.

## I004 completion on 2026-12-28

[I004](I004-language-releases.md#delivery) delivered
[L3](../tasks/language-migration.md#direct-release-handoff) with
21 verified, independent downloads. The assignment under #202 is
released with both issues open. I001 through I004 are complete.
No numbered iteration is active. Keep the Computer assignment separate.

## I004 selection on 2026-12-28

[I004](I004-language-releases.md) selects L3 for the
[direct release assignment](../tasks/language-migration.md#direct-release-assignment).
The first three iterations are complete. Retain Computer #157 separately.

## I003 completion on 2026-12-28

[I003](I003-language-guests.md#delivery) completed L2 with the
[installed handoff](../tasks/language-migration.md#final-local-handoff)
of the 21 local language guests in
[70617f02](https://github.com/wjhuang88/talos-plugins/commit/70617f02483a9c5c81c725b5ff7ccb1d3eccae84).
Assignment #199 ended with both trackers open. I001 through I003
are complete. See the [backlog](../backlog/PRODUCT-BACKLOG.md)
for the remaining proposals and the separate Computer work.

## I003 producer verification

[Claim #199](https://github.com/wjhuang88/talos-plugins/pull/199) took
effect at `aecd5e81`. [I003](I003-language-guests.md) covers the
[21 local packages](../tasks/language-migration.md#local-producer-receipt).
Keep [the installed checks](../tasks/language-migration.md#installed-host-checks)
separate from any decision to distribute guests or retire grammars.

## I003 selection on 2026-12-27

At `b000f59d`, I001 and I002 are complete. No numbered iteration remains
active, planned, blocked or in review. [I003](I003-language-guests.md)
selects [L2 under #197](../tasks/language-migration.md) for local guest
delivery. Retain the separate Computer assignment, L1 proposal and deferred
release work. Implementation starts after the delivery claim reaches main.

## I002 completion

On 2026-12-27 the [installed Browser handoff](../tasks/browser-extraction.md#mainline-handoff)
completed [I002](I002-browser-session.md) after [I001](I001-browser-local.md).
These were the only two numbered plugin iterations at `5be6af5e`.
Use the [backlog](../backlog/PRODUCT-BACKLOG.md)
and [Board](../BOARD.md) for the next selection. The earlier entries
describe their original scope.

## I002 selection on 2026-12-26

At `c656a999`, [I001](I001-browser-local.md) has delivered
the [local click and rejection evidence](../tasks/browser-extraction.md#i001-local-acceptance-on-2026-12-26).
No other numbered iteration is active, planned, blocked or in review.
[Claim #186](https://github.com/wjhuang88/talos-plugins/pull/186) selects [I002](I002-browser-session.md)
under Browser #9 on merge. Keep Computer #157 in place and #80 and #81
deferred. The Talos host owner handles the installed consumer.

## I001 activation

[Claim #184](https://github.com/wjhuang88/talos-plugins/pull/184) activates
[I001](I001-browser-local.md) on merge for B1–B3 only. The inventory below
records the original selection in #183.

## Plugin development on 2026-12-26

At [f41a3c1](https://github.com/wjhuang88/talos-plugins/commit/f41a3c1f49cf73ccba526e78dd1140ade3663321)
there were no numbered plugin iterations active, in review, planned or blocked.
The previous assignments below describe their original scope.

- **Planned** · [I001, one local browser action](I001-browser-local.md) selects B1–B3 under
  [#9](../tasks/browser-extraction.md). The Browser claim is still open for assignment.
  The installed Bundle will need separate work with Talos.
- **Continuing** · [#10 under #157](../tasks/computer-extraction.md#additional-native-targets)
  delivered the [two Linux](../releases/computer-0.1.0-linux-musl.md),
  [two macOS](../releases/computer-0.1.0-macos.md) and
  [Windows](../releases/computer-0.1.0-windows.md) previews.
  Keep the [remaining checks](../backlog/active/computer.md) separate from I001.
- **Outside I001** · [L1](../backlog/active/language.md) is a proposal.
  Keep #4, #26, #31 and #50 closed, #80 deferred with its assignment released,
  and #81 deferred and unclaimed. See the [backlog](../backlog/PRODUCT-BACKLOG.md).

## Additional Computer targets

[Claim #157](../tasks/computer-extraction.md#additional-native-targets) selects Linux musl qualification and plugin-side Windows UIA and macOS AX sessions for #10. The [GNU release](../releases/computer-0.1.0.md) stays available. Keep installed-host checks on all five targets. [Intel Mac has secondary support](../tasks/computer-extraction.md#macos-preview-support) and ships with the qualified Apple Silicon preview.

## Linux Computer developer preview

[Claim #154](../tasks/computer-extraction.md#linux-preview-assignment) adds publication of one tested GNU x86_64 package to #10 after merge. Preserve the [notice review](../tasks/computer-extraction.md#native-dependency-review-on-2026-12-23).

## Native dependency review on 2026-12-23

[Claim #151](../tasks/computer-extraction.md#native-dependency-review-on-2026-12-23) selects a device-free inventory and notice check for Linux, Windows and macOS under #10. Implementation starts after merge.

## Local session acceptance on 2026-12-23

[PR #149](../tasks/computer-extraction.md#linux-session-acceptance-on-2026-12-23) and Talos #1483 passed isolated Linux acceptance. Claim #148 is released. Keep #10 open for release, rollback and the remaining device checks.

## Native session selection on 2026-12-23

At `021ba1aa` no numbered iteration is active, in review, planned or blocked. Keep #4, #26, #31 and #50 closed, #9 and #81 unclaimed and #80 deferred. [#148](../tasks/computer-extraction.md#native-computer-session) reclaims only #10 for a reusable Rust session and real local package, effective at merge. Retain Windows and macOS interactive qualification and release in #10.

## Producer transfer on 2026-12-22

At `90697170` no numbered iteration is active, in review, planned or blocked. The [language handoff](../tasks/language-extraction.md#current-language-handoff) closes #4 and claim #6. The [Computer source transfer](../tasks/computer-extraction.md#producer-transfer-on-2026-12-22) leaves #10 open with its previous assignment released. Keep #9 and #81 unclaimed, #80 deferred and #26, #31 and #50 closed. The earlier plans below describe their original scope.

## Migration scope on 2026-12-21

At `5cb96f91` no numbered iteration is active, in review, planned or blocked. Keep [#4](../tasks/language-extraction.md#current-language-handoff) under #6. Release [#144](../tasks/github-releases.md#hold-on-2026-12-21) and pause #80. Keep #81 and #9 unclaimed, #10 released and #26, #31 and #50 closed. Existing public assets and ordinary builds cover the inputs for the direct host checks. Retain the earlier plans below as history.

## Two-version preview inventory

At `80ae63c4` no numbered iteration is active, in review, planned or blocked. Retain [#4](../tasks/language-extraction.md#four-entry-points-on-five-targets) under #6, #26, #31 and #50 closed, #9 and #81 unclaimed and #10 released. The [next #80 assignment](../tasks/github-releases.md#two-version-language-previews) covers only the 0.3.2 previews and their 0.3.0 rollback after #138 was released.

## Developer preview handoff

[PR #139](../tasks/github-releases.md#preview-acceptance-on-2026-12-21) delivered the restricted publisher at `41d9ac7c`. Both [0.3.0 previews](../releases/language-0.3.0.md) passed public download and installed session checks on Linux x86_64, followed by [all five published CLIs](../tasks/language-extraction.md#public-installation-on-2026-12-21). Claim #138 is released. Keep #4 with claim #6 for replacement and rollback evidence. Stable publication and independent recovery remain open under #80.

## Inventory before developer previews

At `b1fee3d0` no numbered iteration is active, in review, planned or blocked. Retain #4 under claim #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. After #133 was released, [#138](../tasks/github-releases.md#developer-preview-publication) resumes #80 on merge for local developer preparation and restricted publication of approved previews.

## Restricted publisher rehearsal

[PR #134](../tasks/github-releases.md#publisher-acceptance-on-2026-12-19) verified the inactive template with both languages. Claim #133 is released. Track subsequent preview activation and actual release verification under [#138](../tasks/github-releases.md#developer-preview-publication). Stable custody remains open.

## Inventory before rehearsing the publisher

At `9b748ddf` no numbered iteration is active, in review, planned or blocked. Keep #4 with #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. On merge [#133](../tasks/github-releases.md#rehearse-the-restricted-publisher) resumes #80 for offline rehearsal after #130 was released.

## Language publication safeguards

[PR #131](../tasks/github-releases.md#protection-acceptance-on-2026-12-19) verified the protected merge and read-only checks. Claim #130 is released. Keep #80 open for production custody, the restricted publisher and actual release acceptance.

## Inventory before protecting publication

At `d0476d24` there are no numbered active, review, planned or blocked iterations. Keep #4 with #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. [Claim #130](../tasks/github-releases.md#protect-language-publication) resumes #80 after #122 on merge for repository settings and an operator check only.

## Language transfer results

[PR #123](../tasks/github-releases.md#transfer-acceptance-on-2026-12-19) verified ordered uploads and both download checks in isolation. Claim #122 is released. Production signing, protected publication and live acceptance remain open under #80.

## Inventory before transferring a language snapshot

At `73798b97` there are no numbered active, review, planned or blocked iterations. Keep #4 with #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. [Claim #122](../tasks/github-releases.md#transfer-one-language-snapshot) takes up #80 on merge after #119 was released.

## GitHub download check results

[PR #120](../tasks/github-releases.md#download-comparison-acceptance-on-2026-12-19) verified both phases offline with simulated GitHub records. Claim #119 is released. Actual publication and public download qualification remain open under #80.

## Inventory before checking a GitHub download

At `1ed23277` no numbered iteration is active, in review, planned or blocked. Keep #4 with #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. On merge [#119](../tasks/github-releases.md#check-a-github-download) takes up the released #80 assignment for offline verification of one language snapshot.

## Offline Computer recordings

[PR #115](../tasks/computer-extraction.md#recording-acceptance-on-2026-12-19) verified three recordings on six targets. Claim #113 is released. Keep #10 open for live and installed acceptance.

## Public plan results

[PR #112](../tasks/github-releases.md#public-plan-acceptance-on-2026-12-18) completed the offline signing plan checks. Claim #111 is released. Keep #80 open for real signing custody, protected publication and verification of published files.

## Inventory before recording Computer replies

At `29562d9a` no numbered iteration is active, in review, planned or blocked. Keep #4 with #6, #26, #31 and #50 closed, #9 and #81 at intake and #80 with #111 until its acceptance is recorded. [Claim #113](../tasks/computer-extraction.md#record-local-computer-replies) takes up #10 after #106 on merge for offline examples from the simulated helper.

## Inventory before comparing the language plans

At `52c4cc96` there are no active, review, planned or blocked numbered iterations. Keep #4 under #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. On merge [#111](../tasks/github-releases.md#review-both-language-plans) takes up the released #80 assignment to check both public signing plans offline. Preserve the [published Kit pin](../../.github/testkit-release.json).

## Published host results

[PR #107](../tasks/computer-extraction.md#published-cli-receipts-on-2026-12-18) verified inactive installation, upgrade and rollback with all five released CLI archives. Claim #106 is released. Keep #10 open for native device qualification, recovery and the producer switch.

## Inventory before testing the published hosts

At `8ed4f608` there are no numbered iterations in progress, under review, planned or blocked. Keep #4 under claim #6, #26, #31 and #50 closed, #9 and #81 at intake and #80 released. On merge [#106](../tasks/computer-extraction.md#check-the-published-hosts) takes up #10 after #94 to test the signed simulated packages with five released CLI downloads.

## Renewable asset handoff

[PR #103](../tasks/github-releases.md#renewable-asset-acceptance-on-2026-12-18) completed the offline assignment from #102. Keep #80 open for production decisions, protected delivery and verification of published downloads. Language #4 retains claim #6.

## Inventory before renewable GitHub assets

At `51bd1a23` no numbered iteration is active, in review, planned or blocked. Keep #4 with claim #6, #26, #31 and #50 closed, #9 and #81 at intake and #10 released. [Claim #102](../tasks/github-releases.md#renewable-github-assets) takes up #80 after #97 for offline asset preparation and verification on merge.

## Offline author handoff

[Published Kit acceptance](../tasks/independent-authors.md#published-kit-acceptance-on-2026-12-18) completes #50 and closes claim #100. Official language builds remain under #4 with claim #6.

## Inventory before published author qualification

At `9ccb8f4b` there are no active, review, planned or blocked numbered iterations. Keep #4 with claim #6, #26 and #31 closed, #9 and #81 at intake, and #10 and #80 released. [Claim #100](../tasks/independent-authors.md#published-kit-assignment-on-2026-12-18) takes up the released author work under #50 for offline qualification on merge.

## Offline signing handoff

[PR #98](../tasks/github-releases.md#offline-signing-acceptance-on-2026-12-18) delivered renewal and recovery for individual language candidates. Claim #97 is released. Keep #80 open for GitHub assets and publication. Language #4 retains #6.

## Inventory before language release signing

At `26937625` there are no numbered iterations active, in review, planned or blocked. Language #4 retains #6. Keep #26 and #31 closed, #9 and #81 at intake, and #10 and #50 released. #80 released #82 in #84. [Claim #97](../tasks/github-releases.md#renewable-language-candidates) covers offline renewal and recovery for language candidates on merge.

## Computer test package handoff

[PR #95](../tasks/computer-extraction.md#six-target-receipts-on-2026-12-18) delivered six target pairs and two Linux installation receipts. Claim #94 is released. Keep #10 open for device and delivery work. The language claim under #6 continues.

## Inventory before Computer target expansion

At `78c4f4a0` there are no active, review, planned or blocked numbered iterations. Language #4 retains claim #6, #26 and #31 are closed, #9 and #81 are unclaimed and #50 and #80 are released. Computer #10 released claim #85 in #88. [Claim #94](../tasks/computer-extraction.md#matching-the-published-cli-targets) covers only the six-target test repository on merge.

## Inventory before Computer fixture signing

At `eb4fb6de` there are no active, review, planned or blocked numbered iterations. Keep language #4 with claim #6, #26 and #31 closed, #9 and #81 unclaimed and #50 and #80 released. The unsigned assignment for #10 ended in #79. [#85](../tasks/computer-extraction.md#disposable-fixture-signing) covered only the disposable test repository. [PR #87](../tasks/computer-extraction.md#signed-fixture-receipts-on-2026-12-18) delivered the signed fixtures. Claim #85 is released.

## Inventory before GitHub staging

At `fb7ea5ed` there are no active, review, planned or blocked numbered iterations. Keep language #4 with claim #6, #26 and #31 closed, Browser #9 at intake and #10 and #50 released. [#80](../tasks/github-releases.md) covers staging and byte comparison only in its first assignment. [#81](../tasks/distribution-followup.md) remains unassigned.

Activation requires a bounded deliverable, effective claim, test command, documentation target and prior iteration disposition. Close with an existing implementation SHA and acceptance evidence. Check the [Board](../BOARD.md) for the current claims.

No numbered iteration is active, in review, planned or blocked. The [Computer import](../tasks/computer-extraction.md#standalone-import-on-2026-12-17) landed in [#74](https://github.com/wjhuang88/talos-plugins/pull/74). Claim #72 is released. [#78](https://github.com/wjhuang88/talos-plugins/pull/78) delivered [fixture packaging](../tasks/computer-extraction.md#fixture-receipts-on-2026-12-17). Claim [#77](https://github.com/wjhuang88/talos-plugins/pull/77) is released. Device qualification needs a new assignment under #10. Browser #9 stays at intake. The language assignment under #6 continues. #26 and #31 are complete. #50 awaits a released Test Kit and a new assignment.

## Inventory before the Computer assignment

No numbered receiving iteration is active. The [language task](../tasks/language-extraction.md#per-language-packages) is claimed under [#6](https://github.com/wjhuang88/talos-plugins/pull/6). Source and independent producer CI have landed. Qualify both individual packages with the first released Test Kit supporting them. Keep both native tasks at intake. A future [Browser iteration](../tasks/browser-extraction.md#handoff-on-2026-12-16) selects and builds the executor here. [Computer](../tasks/computer-extraction.md#handoff-on-2026-12-16) starts from an existing workspace. Each needs its own claim.

The [signing rehearsal](../tasks/signed-candidates.md#cross-repository-qualification) used disposable keys under [claim #29](https://github.com/wjhuang88/talos-plugins/pull/29). [TBND #31](../tasks/tbnd.md) pins the reviewed [host contract](../decisions/003-tbnd.md) under [claim #33](https://github.com/wjhuang88/talos-plugins/pull/33) on main. Keep production signing and release authority separate.

[TBND #31](../tasks/tbnd.md#cross-repository-qualification) completed its combined rehearsal in #34. [#4](../tasks/language-extraction.md#per-language-packages) now covers separate language candidates under [decision 004](../decisions/004-language-packages.md), accepted in #36. The [installed-session candidate](../tasks/language-extraction.md#installed-language-sessions-on-2026-12-14) passed explicit host dispatch. Keep the published Kit pin and released-host acceptance open.

[Claim #51](https://github.com/wjhuang88/talos-plugins/pull/51) covered [unsigned author packaging](../tasks/independent-authors.md#archive-acceptance-on-2026-12-15), delivered in [#58](https://github.com/wjhuang88/talos-plugins/pull/58) at `d1305719`. [#59](https://github.com/wjhuang88/talos-plugins/pull/59) released the archive assignment. [Claim #60](https://github.com/wjhuang88/talos-plugins/pull/60) covered [external signing and verified export](../tasks/independent-authors.md#external-signing-acceptance-on-2026-12-15), delivered in [#61](https://github.com/wjhuang88/talos-plugins/pull/61) at `76cbbf56`. [#62](https://github.com/wjhuang88/talos-plugins/pull/62) released that assignment. Published qualification remains open under #50.
