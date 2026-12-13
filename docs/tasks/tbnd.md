# TBND language producer

Status: Complete

Completion Commit: ab6bac79d65595a1f7557fda66095826d500b600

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

## Original verification procedure

Read [the previous signing receipt](signed-candidates.md#cross-repository-qualification). Start with `python3 scripts/governance.py --base origin/main` in a full checkout after refreshing main. Run the [author procedure](../../README.md#build-the-language-guests) from a clean checkout and [qualify both CI artifacts](../language-ci.md#signed-test-repository) against the exact host candidate. Record the two source commits, CI and independent reviews, maintainer decisions and install evidence before closing #31. If qualification fails, stop the candidate and preserve existing stores and evidence.

## Cross-repository qualification

The producer at `6be7879737da62fc6743b17159b10293dced8171` merged in [#34](https://github.com/wjhuang88/talos-plugins/pull/34) as `ab6bac79d65595a1f7557fda66095826d500b600`. The [independent review](https://github.com/wjhuang88/talos-plugins/pull/34#issuecomment-7666272056) and the [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/34#issuecomment-7666618577) are separate. Both [PR CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49064212140) and [main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49071073386) passed all four jobs. Both builds produced identical TBND files of 647,008 bytes each. The original file matched its separately uploaded development copy.

| Input | SHA-256 |
|---|---|
| 0.2.0 portable | `826e67e3e494bb248ba3eea47b35d9fcf9de921f16b0d30b366c656da463e808` |
| 0.2.1 test upgrade | `3594b24debedb7928acb451fd6f804fdd8f803ebf2109775f6dad62627ed4da6` |
| PR root expiring 2026-12-20T03:59:41Z | `6b4c50d748a56dec9537b7d3fe91ffceb5ea5e7ec64e6fe0f0cb2c6496cb54ae` |
| Main root expiring 2026-12-20T05:21:13Z | `b97f404ae490527f5bad573cf46fb82dc1754869bdb6f164256aa873ef91983d` |

[Talos #1299](https://github.com/wjhuang88/talos/pull/1299) at `b2b4d79eada3c3f99a2d7198bd16b4c2df189c59` passed [independent review](https://github.com/wjhuang88/talos/pull/1299#issuecomment-7666595183), [host CI](https://github.com/wjhuang88/talos/actions/runs/49069543262) and [five Kit jobs](https://github.com/wjhuang88/talos/actions/runs/49069543264). The [host maintainer decision](https://github.com/wjhuang88/talos/pull/1299#issuecomment-7666916015) authorized the merge at `21ef9304e264d05707fab87457b591627952f66e`. The downloaded Linux x86_64 musl Kit reported workspace version 0.11.7 and SHA-256 `dd47e4bbbe18b64d3f3cf4e37dba34622b7203f40b661de3668a2d7fd9fe5f64`. It verified both development directories and both real providers in TBND. Altered modules, notices, signed targets and signatures failed the applicable checks. Talos v0.11.7 predates these tools.

The source-built Linux CLI verified the PR and main downloads against their respective CI fingerprints in separate test stores. Each installed inactive, upgraded, repeated the install and rolled back once. Both stored files matched their signed digests. Wrong approval and root replacement checks failed. No trust, activation or permissions transfer between runs. No production key or release was used.

The original combined candidate satisfies this bounded format task. Continue under [language extraction](language-extraction.md#per-language-packages) for the new distribution unit, publication and final handoff. Keep #4 and Talos #1189 open.
