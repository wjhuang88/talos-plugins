# Signing and renewing official language packages

Proposal for [language delivery #4](../tasks/language-extraction.md) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Production trust and publication still need separate decisions. The [current producer](../decisions/002-ephemeral-signing.md) discards its signing keys. It cannot renew a user's installation.

## What makes a package official

Two publishers can sign the same file and produce the same [local inventory](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7741641656). A user needs a way to identify the expected publisher before contacting a download site.

Use a separate [TUF repository](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/decisions/117-signed-offline-bundle-installation.md#signed-repository-profile) per [language](../decisions/004-language-packages.md). Publish the public root files with each [GitHub release](../decisions/008-github-releases.md). Include identical copies at any later qualified sites. Give the Talos release owner a separate record for each package.

| Evidence | Check at handoff |
|---|---|
| Publisher, Bundle ID, sole component, capability and initial root | Independently confirm the full SHA-256 of the exact canonical `metadata/1.root.json` file. Preserve that pin across rotations. |
| Qualified version, portable target, TBND length and SHA-256, module digest and ABI | Match the signed target, embedded manifest, verified file and [release evidence](language-releases.md#evidence-before-publication). Include the tested host and Kit revisions. |
| Approved direct HTTPS sites and metadata revisions | Verify [each copy](../releases/README.md#compare-two-language-repositories) against the same independent inventory, including every numbered root. Record UTC expirations and the previous eligible release. |

Talos owns admission. For a first version, propose distributing the reviewed mapping in an independently authenticated host release. Require fresh signed metadata as well. Changing the qualified version or sites would require a new authenticated host release until an independent update channel is approved. Leave official offers empty until the host owner accepts a mapping. A local installation under another root remains a separate operator choice. Preserve its trust history and report the conflict. Keep [independent author signing](../decisions/006-external-author-signing.md) separate.

## Who signs and who renews

Use distinct Ed25519 keys for every role and language. The following thresholds and lifetimes are proposals for a rehearsal with temporary keys.

| Role | Proposed custody | Validity and renewal |
|---|---|---|
| Root | Two of three independent offline signers approve role and key changes | 365 days, begin renewal 90 days before expiry |
| Targets | Two of three separate offline signers approve the exact release list, including withdrawals | 90 days, begin renewal 30 days before expiry |
| Snapshot | One dedicated signer binds the approved targets metadata | 30 days, renew at least weekly and on every targets change |
| Timestamp | One separate signer points to a verified snapshot | 7 days, renew daily and on every snapshot change |

Confirm actual operators, independent storage and protected backups before adopting thresholds. Three files held by one operator still have a single custodian. Rehearse recovery with one signer unavailable. Keep private keys outside source, build jobs, artifacts and mirrors. Each signer should reproduce the canonical role body from approved public inputs and return only a detached signature. Verify both identity and threshold before publishing. PR jobs retain read access only. Approve the signer and publishing path separately. No hosting provider or signing service has been selected.

Publish versioned files first and timestamp last. Record the latest public bytes, versions and hashes independently of the sites. Check every advertised site after renewal. Alert the responsible operator on the first missed renewal or a mismatch. Test a complete interruption and recovery before depending on this schedule.

An offline client uses the earliest expiration of its accepted roles. Even daily publication leaves a disconnected client with its previous timestamp. Under this proposal a client with a trusted clock can keep accepting the last seven-day timestamp until expiry if it misses a withdrawal. Someone installing near expiry may get much less offline time. The [host](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/decisions/125-managed-language-session.md) checks local eligibility before new calls. Operators need an explicit refresh path and a fresh session choice after retirement. Decide the acceptable offline interval and how users will obtain renewals before adoption.

## Decisions for a first GitHub release

The [offline release tools](../decisions/011-language-release-signatures.md) implement the proposed thresholds. A pair of language repositories would use sixteen distinct keys in total. Before appointing signers, decide the following for each ID. Keep production approval separate from a rehearsal or a merge.

1. Identify three independent custodians for each two-of-three role. Record who can renew, who handles absence and who can recover an encrypted backup. Rehearse with one custodian unavailable. One maintainer holding several keys cannot demonstrate independent custody.
2. Choose the offline interval and staff the renewal schedule. A seven-day timestamp renewed daily requires a new reviewed [snapshot tag](language-releases.md#renew-or-withdraw-without-a-new-package) daily for each ID. A disconnected host can miss a withdrawal until its accepted timestamp expires. A manual pilot could instead use a 30-day timestamp and snapshot renewed every 14 days. That allows up to 30 days of stale acceptance and leaves 16 days to recover a missed renewal when the other roles remain valid. An earlier role expiry shortens both intervals.
3. Confirm the actual signing workload. The current exporter advances targets, snapshot and timestamp together on each update. Even a metadata-only renewal requires two targets signatures plus a snapshot and a timestamp signature for each ID. Verify the ability to deliver emergency withdrawals under the same threshold. Keep private material with the signers.
4. Confirm [recovery without a predecessor](language-releases.md#recovery-before-a-previous-release-exists) for Rust and Python separately. Verify an empty index, exclusion retention, replacement and old-index rejection. Record how users learn the current tag and original pin independently, including users holding an older, unexpired index.

Keep production on hold if any of these arrangements is missing. Record the approved plan with [#80](../tasks/github-releases.md). Later regional verification belongs to [#81](../tasks/distribution-followup.md).

## Rotation and recovery

- Advance the root one version at a time. Sign the new body under both old and new root thresholds. Retain every root. The host accepts at most 32 new roots per operation. A fresh client starting at root 1 can reach root 33 in one operation. Test a clean installation before every rotation and plan a reviewed bootstrap change before root 34.
- If a required signing threshold cannot be met, stop publication and notify users through an independent channel. Preserve history. Loss of the root quorum prevents a normal rotation. A replacement identity requires separate host review. If the root quorum remains available, use it to replace affected subordinate keys and publish fresh dependent roles following the host's [recovery rules](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/decisions/117-signed-offline-bundle-installation.md#signed-repository-profile).
- Withdraw a release by omitting it from newer signed targets. Support an empty set if necessary. Check a cold install and an existing selection at each advertised site. An explicit rollback requires an eligible retained predecessor. Never restore old metadata to roll back the payload. Keep exclusions through upgrade. Follow the [release proposal](language-releases.md) for the first release.

## Rehearsal on 2026-12-15 UTC

On Linux x86_64, use the [0.3.0 archives](https://github.com/wjhuang88/talos-plugins/actions/runs/49550392319) and export [09cd49af](https://github.com/wjhuang88/talos-plugins/commit/09cd49afcd58456458e2e5bf4b00249598f40564) privately. With a populated Cargo cache, set both language `BUNDLE_VERSION` files to 0.3.2 for this exercise and run `CARGO_NET_OFFLINE=true CARGO_PROFILE_RELEASE_OPT_LEVEL=2 scripts/build-language-guests.sh target/bundles` with Rust 1.99.0 and LLVM 23.1.7 (Clang and llvm-ar). This changed both WASM digests using the same source. The synthetic versions carry no release authority. The Linux x86_64 musl Kit with SHA-256 `5cf465d7c71ef9b6b7e4724610aacc5607dc9b00e29ff9b3209695eb9e350c23` passed all three commands on all four files. This executable matches the [candidate download](https://github.com/wjhuang88/talos/actions/runs/49566448526) byte for byte. Record the source revision separately because different builds can produce identical executables.

| Test successor | Bytes | TBND SHA-256 |
|---|---:|---|
| Rust | 570231 | `fb271e8674b908793430910758737b863b5406bbcd429998b7ae0270465cf0ed` |
| Python | 462153 | `b17bc755041127a8378b7004f7e727ef5b57917e3f1c37dbc6e4933d76275f03` |

Use disposable role keys with the thresholds above. For each language, start with only 0.3.0, rotate all roles with both root quorums and sign an empty target set, then offer only 0.3.2. Check empty, installed and disabled stores. A preview left the old index usable. Explicitly accepting the signed withdrawal blocked that index even though the requested install failed. The successor retained the exclusion.

Separately, bind both installed guests through the [Talos session API](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/crates/talos-plugin/src/signed/session.rs). In one trial accept the withdrawal. In another, give just one timestamp 48 seconds and let it expire naturally. Repeat with languages reversed. On the next highlight and symbol requests the affected guest retired and the other continued. After a verified successor or renewal the old approval failed and a fresh session worked. These isolated tests leave production custody, a real corrective release, public mirrors and [mainland access](../releases/distribution-options.md#mainland-china-access) open.
