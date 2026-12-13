# TBND language producer

Status: Review

The receiving maintainer @wjhuang88 and Codex take the producer, signing and CI changes for #31 on 2026-12-13. The [assignment](../../.agent-governance/manifest.toml) took effect at [#33](https://github.com/wjhuang88/talos-plugins/pull/33) in `087d6fff5a1887cfd05caf1bf51881ed8ef140ab`. Require independent security and API review and a separate maintainer decision on the exact implementation commit. No release authority.

The [host decision](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md) reached main in [Talos #1297](https://github.com/wjhuang88/talos/pull/1297). [Decision 003](../decisions/003-tbnd.md) sets the corresponding producer rules. No numbered iteration is open here. The signing rehearsal closed in #32. Language #4 keeps its guest and release work. Browser #9 and Computer #10 remain unclaimed. No overlapping receiving PR was open at selection.

[Receiving issue #31](https://github.com/wjhuang88/talos-plugins/issues/31) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Use the [migration register](../migration.md) and [Board](../BOARD.md) to check ownership before implementation. The maintainer chose one distribution file format, `.tbnd`. This replaces the unshipped ZIP rehearsal. Preserve its checks and digests as historical evidence.

## Delivery

The producer is responsible for the Rust packager, content checks, ephemeral signer, workflow, examples and author instructions. The host owns the versioned wire contract, trust decisions, target selection, read-only validation, installation, rollback and the Test Kit. [Language extraction](language-extraction.md) retains ownership of the guest source, independent release qualification, first published Kit pin, real session and final cutover. Leave [Browser](browser-extraction.md) and [Computer](computer-extraction.md) with their respective owners.

Pin an independently reviewed host decision before coding. Build both real providers with the locked toolchain in this repository alone. Emit exactly one TBND file containing one bounded manifest, both providers and the license and notice bytes. Use the new file for the signed target, original development artifact and consumer checks. Verify determinism, lengths, paths, declarations and digests with an independent decoder. Reject changes to the envelope, manifest, payload, signed identity and provider or notice bytes. Remove the raw ZIP distribution path. Retain explicit developer directories. Advance the candidate identity without issuing a release or moving an existing tag.

From a clean checkout, run the checks in [AGENTS.md](../../AGENTS.md), the README build, locked tests, format and strict Clippy. Verify the CI wrappers and the exact exported file using the candidate Kit and installer. Check install, upgrade, retry, rollback, wrong approvals and untrusted bytes. Record both revisions, run URLs, exact digests, independent review and separate maintainer decisions here. Keep private signing keys out of artifacts. Publication, official key custody, activation, final source removal and regional qualification remain separate.

## Local qualification on 2026-12-13

The locked Rust 1.99.0 workspace passed format, tests and strict Clippy. Both WASM builds, independent Python 3.14 decoding, byte reproduction, altered entry and signed identity checks, notice inventory and the disposable signing rehearsal passed. The build tool alone links zstd-pure-rs 0.2.0. The target triples and process carrier for native plugins remain future work.

| Local input or candidate | SHA-256 |
|---|---|
| Rust WASM | `7f67c6acd612657420688891a10a14b3512844e56ea15f0d85cba4a79791c729` |
| Python WASM | `a32f9adb3d682fa2437b48f6c99dd84e1a23b393b0ed58c9efb73b6e891fd0f7` |
| 0.2.0 portable TBND, 645,046 bytes | `8331019c6f42528b696c4db6efe9af43e0abc1e1193ec2fad35a4c72f68f30a6` |
| 0.2.1 test upgrade | `1c0071c6b32d4097ea5f903e6f2ca98388c49f6280dc0a6ad870adaef3661656` |

The local I367 Kit consumed the development directories and TBND file. The I367 installer verified both signed versions, installed, upgraded, repeated the upgrade without changing the previous selection and rolled back once. A stale approval and second rollback failed. Only a fresh private test store was used. Build paths may change WASM bytes. Keep CI digests separate.

## Resume

Read [the previous signing receipt](signed-candidates.md#cross-repository-qualification). Start with `python3 scripts/governance.py --base origin/main` in a full checkout after refreshing main. Run the [author procedure](../../README.md#build-the-language-guests) from a clean checkout and [qualify both CI artifacts](../language-ci.md#signed-test-repository) against the exact host candidate. Record the two source commits, CI and independent reviews, maintainer decisions and install evidence before closing #31. If qualification fails, stop the candidate and preserve existing stores and evidence.
