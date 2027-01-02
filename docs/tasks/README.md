# Long-running tasks

Owner: wjhuang88

[Direct language delivery #4](language-extraction.md#current-language-handoff) is complete. New guest work starts in this repository. Leave [signed publishing #80](github-releases.md) and [platform selection #81](distribution-followup.md) deferred.

At each handoff record revisions in both repositories, completed validation, remaining dependencies, next command and accountable actor.

[Pull request checks](2026-12-26-ci-workflow-gates.md) · Complete in [#193](https://github.com/wjhuang88/talos-plugins/pull/193). Migration assignments remain unchanged.

[Workflow Action references](2027-01-03-action-pinning.md) · In Progress / Claimed under [#250](https://github.com/wjhuang88/talos-plugins/pull/250) for [Talos #1543](https://github.com/wjhuang88/talos/issues/1543).

## Regular Rust and Python releases

[Plugin #205](regular-languages.md) records both
[regular 0.3.2 packages](../releases/languages-0.3.2.md) and the public
[version index](../releases/index.md). The earlier migration remains closed.

## Develop language packages

The [language owner](language-extraction.md) records the original source-relative imports, their replacement by guest-local modules, independent builds and candidate Test Kit evidence. Run the [README build commands](../../README.md#build-the-language-guests) from this repository. The [published Kit record](../language-ci.md#published-kit-record) pins Talos v0.12.0-preview.2. Check the [five platform results](language-extraction.md#upgrade-and-rollback-of-a-saved-language) before repeating the [installed checks](../language-ci.md#saved-choices-on-five-platforms) with a new candidate. Record the run and both artifact digests in the owner.

The previous [developer preview procedure](github-releases.md#developer-preview-publication) is retained for older clients. Do not run publishing, signing or key operations for the current handoff.

## Signed candidates

The [publisher task](signed-candidates.md#cross-repository-qualification) records the initial signing rehearsal. The [TBND task](tbnd.md#cross-repository-qualification) records the completed switch to one file format, including the producer, signed targets and CI checks. Follow [decision 004](../decisions/004-language-packages.md) for individual language candidates under #4.

## Native components

Use [#210](computer-actions.md) for new native actions, starting with
[Windows x64 controls](../iterations/I006-computer-actions.md). Preserve
the 0.1.0 device observations with #10. For the remaining C8 Mac check,
use the [Apple Silicon operator guide in Chinese](../computer-macos-handoff.md).

Review the [Computer inventory](computer-extraction.md) and [Browser inventory](browser-extraction.md) before selecting work. Check the [Board](../BOARD.md) for effective claims. Talos owns host composition. [Computer #10](computer-extraction.md#remaining-release-and-device-work) retains the [preview and device checks](../backlog/active/computer.md). [Browser #9](browser-extraction.md#mainline-handoff) delivered the [isolated Linux x86_64 session](../../browser/README.md#try-the-isolated-browser-session).

## Historical language baseline

At host revision `f46e3d0596c042d8b94bfba804a177fec1b55c1b`, an isolated `cargo check --locked --workspace --offline` failed to locate `symbol.rs`. The guest also imported `symbol_queries.rs` from the host. The [stage 0 proposal](https://github.com/wjhuang88/talos/pull/1276) and [receiving source change](https://github.com/wjhuang88/talos-plugins/pull/7) preserve the original context and resolution.

## Additional local languages

[Remaining languages #197](language-migration.md) tracks
[I003](../iterations/I003-language-guests.md) and
[I004](../iterations/I004-language-releases.md#delivery). See the
[0.1.0 public handoff](language-migration.md#direct-release-handoff)
for regular downloads. Use the
[build instructions](../language-ci.md#build-an-additional-local-language) and
[local receipts](language-migration.md#local-producer-receipt) for all 21 guests.
[Talos #616](https://github.com/wjhuang88/talos/issues/616)
owns explicit local selection and installed-host checks.

[TBND #31](tbnd.md#cross-repository-qualification) completed the single-format rehearsal. [Per-language packages](language-extraction.md#per-language-packages) shipped under #4. Decision 004 took effect in #36. The proposed [packaged guest regression tests](../backlog/active/language.md) need a new receiving task. Check each downloaded CI artifact and run the README checks from a clean checkout. The host owns user-facing on-demand retrieval.

## Independent authors

[Issue #50](independent-authors.md#archive-acceptance-on-2026-12-15) records the unsigned author command delivered in #58. Repeat the [walkthrough](../../examples/plain-text/README.md) and check [decision 005](../decisions/005-independent-author-archives.md) before changing the packager. Follow [decision 006](../decisions/006-external-author-signing.md) and the [offline signing guide](../author-signing.md) to prepare signing requests and export the verified repository.

The [signing acceptance](independent-authors.md#external-signing-acceptance-on-2026-12-15) released claim #60. The [published Kit and CLI results](independent-authors.md#published-kit-acceptance-on-2026-12-18) close #50 under claim #100. Repeat the checks when changing the producer or consumer.
