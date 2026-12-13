# TBND language producer

Status: In Progress upon [#33](https://github.com/wjhuang88/talos-plugins/pull/33) merge

The receiving maintainer @wjhuang88 and Codex take the producer, signing and CI changes for #31 on 2026-12-13. Only a merged [assignment](../../.agent-governance/manifest.toml) establishes ownership. Require independent security and API review and a separate maintainer decision on the exact implementation commit. No release authority.

The [host decision](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md) reached main in [Talos #1297](https://github.com/wjhuang88/talos/pull/1297). [Decision 003](../decisions/003-tbnd.md) proposes the corresponding producer rules. No numbered iteration is open here. The signing rehearsal closed in #32. Language #4 keeps its guest and release work. Browser #9 and Computer #10 remain unclaimed. No overlapping receiving PR was open at selection.

[Receiving issue #31](https://github.com/wjhuang88/talos-plugins/issues/31) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Use the [migration register](../migration.md) and [Board](../BOARD.md) to check ownership before implementation. The maintainer chose one distribution file format, `.tbnd`. This replaces the unshipped ZIP rehearsal. Preserve its checks and digests as historical evidence.

## Delivery

The producer is responsible for the Rust packager, content checks, ephemeral signer, workflow, examples and author instructions. The host owns the versioned wire contract, trust decisions, target selection, read-only validation, installation, rollback and the Test Kit. [Language extraction](language-extraction.md) retains ownership of the guest source, independent release qualification, first published Kit pin, real session and final cutover. Leave [Browser](browser-extraction.md) and [Computer](computer-extraction.md) with their respective owners.

Pin an independently reviewed host decision before coding. Build both real providers with the locked toolchain in this repository alone. Emit exactly one TBND file containing one bounded manifest, both providers and the license and notice bytes. Use the new file for the signed target, original development artifact and consumer checks. Verify determinism, lengths, paths, declarations and digests with an independent decoder. Reject changes to the envelope, manifest, payload, signed identity and provider or notice bytes. Remove the raw ZIP distribution path. Retain explicit developer directories. Advance the candidate identity without issuing a release or moving an existing tag.

From a clean checkout, run the checks in [AGENTS.md](../../AGENTS.md), the README build, locked tests, format and strict Clippy. Verify the CI wrappers and the exact exported file using the candidate Kit and installer. Check install, upgrade, retry, rollback, wrong approvals and untrusted bytes. Record both revisions, run URLs, exact digests, independent review and separate maintainer decisions here. Keep private signing keys out of artifacts. Publication, official key custody, activation, final source removal and regional qualification remain separate.

## Resume

Read [the previous signing receipt](signed-candidates.md#cross-repository-qualification). Start with `python3 scripts/governance.py --base origin/main` in a full checkout after refreshing main. Document the contract revision and receiving claim before implementation. If qualification fails, stop the candidate and preserve existing stores and evidence.
