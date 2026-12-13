# Signed Bundle candidates

Receiving issue [#26](https://github.com/wjhuang88/talos-plugins/issues/26) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). The [migration register](../migration.md) assigns the publisher to this repository. The host owns verification, trust policy, target selection, installation, discovery and authorization.

## First delivery

Start with the [language ZIP](language-extraction.md#portable-archive-candidate). Use a clean checkout and the same bytes that passed the producer checks. Pin the reviewed Talos metadata contract before implementing a signer. Produce signed, expiring metadata and public verification material with distinct, disposable keys. Exercise the previous eligible release and the current one. Keep all private key bytes out of logs, source, caches and uploaded artifacts. The CI job needs read-only permissions.

Validate the signatures, release identity, target, length, SHA-256, expiry and rollback behavior. Reject changes to either metadata or target bytes. Record both source revisions, the public root fingerprint, the candidate digests, CI run, host consumption and negative checks here. A fresh session must be able to reproduce the checks from this repository with no Talos checkout.

## Before publication

Keep official keys, signing authority, tags and published URLs separate from candidate evidence. Follow the [release procedure](../releases/README.md), including the pinned released Test Kit, exact-byte upload checks, protected signing, provenance, a retained rollback version and [regional qualification](../releases/distribution-options.md#mainland-china-access). Never promote a fixture root to official trust.

## Receiving claim and acceptance

Status: Complete

Completion Commit: 0c51207016c818bf29d53c43eaa742f934100187

Receiving claim [#29](https://github.com/wjhuang88/talos-plugins/pull/29).

Responsible maintainer @wjhuang88 and executing agent Codex. Scope limited to [#26](https://github.com/wjhuang88/talos-plugins/issues/26). Require independent security review, exact-head checks and a separate maintainer decision. Hand off after the host verifies the exported public artifacts. No official release.

The [signing decision](../decisions/002-ephemeral-signing.md) pins the reviewed host contract. This task owns only the independent test signer, validation, public test artifacts, candidate CI and author instructions. Claim and activation have no effect before the receiving governance PR reaches main.

At selection, no numbered receiving iteration was active. Retain [#4](https://github.com/wjhuang88/talos-plugins/issues/4) for language source, the producer and released Test Kit consumption. Keep [#9](https://github.com/wjhuang88/talos-plugins/issues/9) and [#10](https://github.com/wjhuang88/talos-plugins/issues/10) at intake. The host [installation owner](https://github.com/wjhuang88/talos/blob/5fedefd9e0c9fbe0bfac22011041eba57aad9bcd/docs/backlog/active/PLUGIN-002-D-signed-offline-installation.md) verifies the same bytes without sharing source.

From a clean clone, run governance and fixtures, locked tests, formatting, strict Clippy and the README language build. Generate and check the signed repository, compare its original ZIP to the input and verify that only public files are exported. Exercise changed metadata, modified ZIPs, wrong signer, expiry and withdrawal. Update README, release instructions and the CI handoff. Repeat from the downloaded artifact using the host candidate. Record both revisions, CI, digests and any missing receipt here before closing. No change to official versions or publication privileges.

## Local qualification on 2026-12-12

The Linux development build on the signing branch from `3ac19b3f023889037f93dfb6209d14d9a2f77967` passed the governance checks, nine governance fixtures, formatting, strict Clippy and eleven Rust tests. The README build and [archive checks](../../scripts/test_language_archive.py) reproduced the original ZIP. The independent [inventory check](../../scripts/check_language_set.py) confirmed both signed versions against both providers and both license files. Guest dependencies and notices were unchanged. The signing dependencies belong to the local packager only.

The host working tree from `5fedefd9e0c9fbe0bfac22011041eba57aad9bcd` verified the four roles, rejected incorrect approval without creating a store, installed 0.1.0, upgraded to the test-only 0.1.1, repeated the install and rolled back once. Both installed ZIPs matched these local SHA-256 values.

| File | SHA-256 |
|---|---|
| Disposable initial root | `6208bc5118724b0cb1e3a129d36667f996c35983f1da28ddd5b0aded8009c519` |
| 0.1.0 portable | `fc3f90106a501a994862040ef1b78a8018479cf5fabfe10c92edc5d3e7e72d82` |
| 0.1.1 test upgrade | `c6c97cf9ed372a2367cca8ae5c6c633ac64260e31c26db93356e50ecb832dbf3` |

These values identify a local rehearsal only. CI regenerates keys and may use another compiler for grammar inputs. Record the exact plugin and host candidates and repeat the host and rejection checks on the downloaded CI bytes before closeout. Keep the production release and origin qualification separate.

## Cross-repository qualification

[Implementation #30](https://github.com/wjhuang88/talos-plugins/pull/30) merged at `0c51207016c818bf29d53c43eaa742f934100187`. The [independent security review](https://github.com/wjhuang88/talos-plugins/pull/30) covered canonical signatures, separate keys, expiry, archive identity, public output and read-only CI. The [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/30#issuecomment-7653912700) was recorded separately. A clean clone of `3529df6fe4c0eaf0077fd626bd3375d0249909bf` passed governance, nine governance fixtures, eleven Rust tests, formatting, strict Clippy, the guest build, reproducible packaging, notice checks, signing and public inventory checks.

The [PR run](https://github.com/wjhuang88/talos-plugins/actions/runs/48987709007) and [main run](https://github.com/wjhuang88/talos-plugins/actions/runs/48989450093) each passed all four checks. Their two ZIPs matched byte for byte. The original ZIP matched the separately uploaded development archive. Each ZIP was 1,143,975 bytes. The 0.1.1 manifest is a test upgrade only.

| Public input | SHA-256 | Expiry in UTC |
|---|---|---|
| PR root | `520aef8b2dee911b9c9c5b9acc40927d908a7dd13026f1bcb65cd4534802d21e` | 2026-12-19T14:51:20Z |
| Main root | `8ecbdc12136397dfe414bd917fe7cbaf6e89abd8b6950c0f43c73ec424786e70` | 2026-12-19T15:08:31Z |
| 0.1.0 portable | `c76447371d0166b6811cbcc16e226381622621bf833679dd32f2cca45c91f620` | See signed repository |
| 0.1.1 portable | `6d8a9f94b07c4ad37169dae65f87ffae6fbb3876b7f1f9c01f3d05c844211ff9` | See signed repository |

A clean Linux build of [Talos #1295](https://github.com/wjhuang88/talos/pull/1295) at `afbd20b437dadf52834956ea89f98691b2b49251` verified both downloaded repositories with fingerprints from their respective CI logs. The host rejected the PR fingerprint against main. Using the PR bytes, it rejected wrong approval, a changed timestamp signature, altered targets metadata and a truncated ZIP without creating a store. It installed 0.1.0, upgraded, repeated the identical install and returned to 0.1.0 by explicit rollback. Separate invocations confirmed the current version and rejected ordinary downgrade and a second rollback. Independent review retested initial filesystem collisions and restart after a partial trust write. Host fixtures with fresh test keys exercised expiry, valid withdrawal and replay. The CI signing keys were discarded.

The [host Kit candidate](https://github.com/wjhuang88/talos/actions/runs/48991231237) for x86_64 Linux musl has SHA-256 `1d147f82784a69f1b1e03ec6bc7a081522cbfed3404db57873417fa6b8e251f0`. With an empty home, `bash scripts/verify-language-bundles.sh KIT 0.11.7 SHA256 BUNDLE_ROOT` verified the example, both development directories and the portable archive from main. An incorrect Kit digest failed before execution. Both installed versions passed the standalone host Kit's Rust and Python probes. The published Talos v0.11.7 release predates this tool.

The [language task](language-extraction.md) retains the first published Kit pin, official release, regional distribution checks, same-session acceptance and final cutover. Preserve the old producer until rollback and coverage are established. Never reuse the fingerprints above to trust a new signing run.

[Talos #1295](https://github.com/wjhuang88/talos/pull/1295) merged at `ea5d1934352ce973418b8385b741e07b29671496` after [native CI](https://github.com/wjhuang88/talos/actions/runs/48991231322), all five Kit builds, independent review and a [maintainer decision](https://github.com/wjhuang88/talos/pull/1295#issuecomment-7655429710). The host verified all ten Kit files against the exact PR commit. This closes only the disposable signing rehearsal. [TBND #31](tbnd.md) replaces the unpublished ZIP format and requires fresh signed artifacts, tests and digests before release.

## Resume

Run `python3 scripts/governance.py` and `python3 -B scripts/test_governance.py`. Follow the [language build](../../README.md#build-the-language-guests), [signing commands](../../README.md#generate-a-signed-test-repository) and [CI handoff](../language-ci.md#signed-test-repository). Check the reviewed decision, receiving claim and [Board](../BOARD.md) before recording a handoff.
