# Long-running tasks

Owner: wjhuang88

Use [#80](github-releases.md) to prepare GitHub Release files for official downloads and initial setup. Keep [#81](distribution-followup.md) for later platform selection and mainland measurements.

At each handoff record revisions in both repositories, completed validation, remaining dependencies, next command and accountable actor.

## Resume language delivery

The [language owner](language-extraction.md) records the original source-relative imports, their replacement by guest-local modules, independent builds and candidate Test Kit evidence. Run the [README build commands](../../README.md#build-the-language-guests) from this repository. The [published Kit record](../language-ci.md#published-kit-record) pins Talos v0.12.0-preview.2. Check the [five platform results](language-extraction.md#upgrade-and-rollback-of-a-saved-language) before repeating the [installed checks](../language-ci.md#saved-choices-on-five-platforms) with a new candidate. Record the run and both artifact digests in the owner.

For official delivery, start with the [repository protections](github-releases.md#protection-acceptance-on-2026-12-19) and [publisher rehearsal](github-releases.md#publisher-acceptance-on-2026-12-19). For [developer previews](github-releases.md#developer-preview-publication), the maintainer [checks the approved draft](../releases/README.md#review-one-prepared-draft) and authorizes a single protected run. Keep stable signing custody and approval of each snapshot separate.

## Signed candidates

The [publisher task](signed-candidates.md#cross-repository-qualification) records the initial signing rehearsal. The [TBND task](tbnd.md#cross-repository-qualification) records the completed switch to one file format, including the producer, signed targets and CI checks. Follow [decision 004](../decisions/004-language-packages.md) for individual language candidates under #4.

## Native components

Review the [Computer inventory](computer-extraction.md) and [Browser inventory](browser-extraction.md) before selecting work. Check the [Board](../BOARD.md) for effective claims. Host composition and device acceptance remain with the linked domain owners.

## Historical language baseline

At host revision `f46e3d0596c042d8b94bfba804a177fec1b55c1b`, an isolated `cargo check --locked --workspace --offline` failed to locate `symbol.rs`. The guest also imported `symbol_queries.rs` from the host. The [stage 0 proposal](https://github.com/wjhuang88/talos/pull/1276) and [receiving source change](https://github.com/wjhuang88/talos-plugins/pull/7) preserve the original context and resolution.

## Next language delivery

[TBND #31](tbnd.md#cross-repository-qualification) completed the single-format rehearsal. Continue with [per-language packages](language-extraction.md#per-language-packages) under #4. Decision 004 took effect in #36. Check each downloaded CI artifact and run the README checks from a clean checkout. The host owns user-facing on-demand retrieval.

## Independent authors

[Issue #50](independent-authors.md#archive-acceptance-on-2026-12-15) records the unsigned author command delivered in #58. Repeat the [walkthrough](../../examples/plain-text/README.md) and check [decision 005](../decisions/005-independent-author-archives.md) before changing the packager. Follow [decision 006](../decisions/006-external-author-signing.md) and the [offline signing guide](../author-signing.md) to prepare signing requests and export the verified repository.

The [signing acceptance](independent-authors.md#external-signing-acceptance-on-2026-12-15) released claim #60. The [published Kit and CLI results](independent-authors.md#published-kit-acceptance-on-2026-12-18) close #50 under claim #100. Repeat the checks when changing the producer or consumer.
