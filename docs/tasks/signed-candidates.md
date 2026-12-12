# Signed Bundle candidates

Receiving issue [#26](https://github.com/wjhuang88/talos-plugins/issues/26) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). The [migration register](../migration.md) assigns the publisher to this repository. The host owns verification, trust policy, target selection, installation, discovery and authorization.

## First delivery

Start with the [language ZIP](language-extraction.md#portable-archive-candidate). Use a clean checkout and the same bytes that passed the producer checks. Pin the reviewed Talos metadata contract before implementing a signer. Produce signed, expiring metadata and public verification material with distinct, disposable keys. Exercise the previous eligible release and the current one. Keep all private key bytes out of logs, source, caches and uploaded artifacts. The CI job needs read-only permissions.

Validate the signatures, release identity, target, length, SHA-256, expiry and rollback behavior. Reject changes to either metadata or target bytes. Record both source revisions, the public root fingerprint, the candidate digests, CI run, host consumption and negative checks here. A fresh session must be able to reproduce the checks from this repository with no Talos checkout.

## Before publication

Keep official keys, signing authority, tags and published URLs separate from candidate evidence. Follow the [release procedure](../releases/README.md), including the pinned released Test Kit, exact-byte upload checks, protected signing, provenance, a retained rollback version and [regional qualification](../releases/distribution-options.md#mainland-china-access). Never promote a fixture root to official trust.

## Receiving claim and acceptance

Status: Review under [#29](https://github.com/wjhuang88/talos-plugins/pull/29)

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

## Resume

Run `python3 scripts/governance.py` and `python3 -B scripts/test_governance.py`. Follow the [language build](../../README.md#build-the-language-guests), [signing commands](../../README.md#generate-a-signed-test-repository) and [CI handoff](../language-ci.md#signed-test-repository). Check the reviewed decision, receiving claim and [Board](../BOARD.md) before recording a handoff.
