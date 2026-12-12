# Signed Bundle candidates

Receiving issue [#26](https://github.com/wjhuang88/talos-plugins/issues/26) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). The [migration register](../migration.md) assigns the publisher to this repository. The host owns verification, trust policy, target selection, installation, discovery and authorization.

## First delivery

Start with the [language ZIP](language-extraction.md#portable-archive-candidate). Use a clean checkout and the same bytes that passed the producer checks. Pin the reviewed Talos metadata contract before implementing a signer. Produce signed, expiring metadata and public verification material with distinct, disposable keys. Exercise the previous eligible release and the current one. Keep all private key bytes out of logs, source, caches and uploaded artifacts. The CI job needs read-only permissions.

Validate the signatures, release identity, target, length, SHA-256, expiry and rollback behavior. Reject changes to either metadata or target bytes. Record both source revisions, the public root fingerprint, the candidate digests, CI run, host consumption and negative checks here. A fresh session must be able to reproduce the checks from this repository with no Talos checkout.

## Before publication

Keep official keys, signing authority, tags and published URLs separate from candidate evidence. Follow the [release procedure](../releases/README.md), including the pinned released Test Kit, exact-byte upload checks, protected signing, provenance, a retained rollback version and [regional qualification](../releases/distribution-options.md#mainland-china-access). Never promote a fixture root to official trust.

## Resume

Intake only. Run `python3 scripts/governance.py` and follow the [language build](../../README.md#build-the-language-guests) for the unsigned input. Check the host decision, the effective receiving claim and the current [Board](../BOARD.md) before starting the signed candidate.
