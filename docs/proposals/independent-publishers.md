# Offline signing by independent publishers

Proposed under [#50](../tasks/independent-authors.md). [Decision 005](../decisions/005-independent-author-archives.md) covers unsigned files. [Decision 006](../decisions/006-external-author-signing.md) selects the external interface for these cases. Implementation requires the [assignment](../tasks/independent-authors.md#external-signing-assignment) on main. The [official rehearsal](../decisions/002-ephemeral-signing.md) discards its keys after each run. It cannot renew a repository.

## First distribution

Use one repository per Bundle ID. Start with a reviewed TBND, such as `example-solo-1.0.0-portable.tbnd`. Record its length, SHA-256, identity and the standalone Kit result. An author controls their own keys. Talos supplies the [metadata contract](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/docs/decisions/117-signed-offline-bundle-installation.md), [TBND binding](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/docs/decisions/118-tbnd.md) and [operator checks](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/docs/reference/OFFLINE-BUNDLES.md#independent-publishers).

1. Set an achievable threshold for each of root, targets, snapshot and timestamp. Generate distinct Ed25519 keys under the author's custody. Keep root signing offline and store backups independently. Test recovery before relying on a threshold. The two-of-three fixture is one example. No Talos private key or hosted account is needed.
2. Prepare canonical role bodies and a human-readable summary for review. Collect signatures over the exact canonical `signed` bytes from the designated signers. Verify the authorized, distinct key IDs and thresholds before exporting any envelope. Require canonical JSON for the full file, including signatures sorted by key ID. Never give the public packaging job a private key.
3. Bind `1.root.json` to its own root quorum. Sign targets with the exact logical filename, length, SHA-256 and custom schema 2 identity. Snapshot links to those exact targets bytes. Timestamp links to that snapshot. Place versioned roles under `metadata/` and the digest-prefixed TBND under `targets/`. Validate the entire public set before publishing `metadata/timestamp.json` last. Reject missing, unexpected or private material.
4. Give operators the author identity, Bundle ID and SHA-256 of the exact initial root through an independent authenticated channel. A mirror may carry all public bytes. A fingerprint from that mirror alone cannot authenticate the author. Test an offline installation using the original pin. The host records trust per ID. Installation grants no execution authority.

## Changes and recovery

| Event | Publisher action | Host acceptance |
|---|---|---|
| Renew | Advance changed role versions, expirations and parent links. Keep immutable release bytes and all root versions. | Accept the new metadata for the same release. Refuse conflicting versions, old snapshots and expired evidence. |
| Upgrade | Add a higher version and keep the prior eligible target. Never change the contents of an existing release. | Upgrade after review. Allow explicit rollback to the eligible prior selection without lowering trust floors. |
| Rotate keys | Advance the root by one. Obtain both old and new root thresholds over the new body. Refresh affected roles and preserve the entire chain. | An existing user and a fresh user with the initial pin both reach the new root. Either missing quorum blocks the change. |
| Lose a key | If the remaining quorum can authorize replacement, rotate promptly. With no recoverable root quorum, stop updates and notify operators independently. | A newly self-signed root cannot replace the existing chain. Preserve the trust record. A replacement identity needs a separate, explicitly authenticated decision. |
| Withdraw | Remove the target in newer signed metadata and update every parent. Retain history and publish the reason separately. | A read-only check leaves state unchanged. Once accepted, withdrawal survives a stale mirror. Offline users cannot learn an unseen withdrawal. |
| Mirror or export fails | Withhold the new timestamp and keep the prior complete set available while eligible. Verify each object before retry. | A partial or changed set cannot select new bytes. Keep verified trust progress and diagnose any change in eligibility. |

## Before adoption

Demonstrate independent signing and verification of the same public bytes from a clean checkout, including changed inputs between signing steps. Choose a reviewed interface for external signing, signer verification, renewal reminders, protected backups and recovery testing. Keep private material outside project inputs, ordinary CI, logs and exported files. The [local observations](../tasks/independent-authors.md#feasibility-on-2026-12-15) use temporary test keys only.

For online delivery, require a separate decision on [hosting and cost](../releases/free-hosting.md) and [mainland access](../releases/distribution-options.md#mainland-china-access). The current host download command selects two language IDs. Arbitrary author URLs, official trust, a public registry and unattended installation remain outside this workflow.
