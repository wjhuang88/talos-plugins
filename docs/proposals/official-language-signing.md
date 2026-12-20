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

## Official developers keep their keys locally

The maintainers of the Rust and Python packages are their developers. Under the proposed [listing process](independent-publishers.md#applying-for-a-talos-listing) they would prove control of each reserved ID separately. A Talos reviewer checks the public evidence and decides whether to recognize each publisher and release. Keep signing keys under the developer's control even when one person also maintains Talos. Record each decision separately.

Use the [reserved-ID release commands](../decisions/011-language-release-signatures.md) for official candidates. Independent authors retain their own IDs and [offline workflow](../author-signing.md). A local signer gives the packager only detached signatures. The [restricted publisher](../decisions/018-restricted-publisher.md) receives no private keys. Single-machine tests can demonstrate interoperability. Keep those roots out of production and verify the following storage and recovery requirements before a first release.

## Who signs and who renews

On 2026-12-18 the maintainer selected a one-person custody review for both languages. Use disposable keys for this trial. [Decision 011](../decisions/011-language-release-signatures.md) already supports the key counts. One person controlling all the keys can authorize a release alone. Two signatures protect against loss or compromise of a single key only if their storage and recovery paths are independent.

| Role per language | Ed25519 keys needed | Trial schedule in UTC |
|---|---|---|
| Root | Two of three offline keys | Retain the proposed 365 days and start renewal 90 days before expiry |
| Targets | Two of three other offline keys | Valid for 30 days, renew every 14 days and on every change |
| Snapshot | One dedicated key | Same expiry and schedule as targets |
| Timestamp | One further key | Same expiry and schedule as targets |

Use sixteen distinct keys across Rust and Python. Compare all public key IDs across both plans before each change. Keep each root key on a separate offline device and use separate devices for targets. Never allow one machine, account or recovery passphrase to unlock two keys for either threshold. Keep snapshot and timestamp keys separate from each other and from the offline roles. Exclude private material from source, build hosts, CI, the packager and the publication account. Keep encrypted backups off site with separate unlock paths. Test recovery on clean devices before approval.

Review the independent source commit, build record, notices, Kit report, archive digest and prior state before signing. Reconstruct and compare each canonical body on the signing device. Transfer public bodies and detached signatures only. Keep the initial root fingerprint, latest state digest, UTC deadlines and immutable tag history independently of GitHub. If the publishing account is lost, stop distribution, verify the latest state independently and announce the affected tags through a separate authenticated channel. An attacker controlling the site can withhold updates or serve older unexpired files.

## Decisions for a first GitHub release

Budget six signatures per ID at first export. Ordinary renewals, withdrawals and fixes each require four per affected ID. Sign targets twice, then snapshot and timestamp once each. Reserve a new [snapshot tag](language-releases.md#renew-or-withdraw-without-a-new-package) for every update. Publish versioned files before the timestamp. Immediately verify downloads against the approved inventory. Track each language separately. Alert the maintainer on the first missed renewal or mismatch. At day 14 there are normally 16 days left. If the maintainer is unavailable, stop and let the metadata expire. There is no second operator.

A disconnected client with a trusted clock can keep using a previous index until the earliest accepted role expires, up to 30 days from signing. A late installation can have much less time. Publishing a renewal does not refresh that client. Give users the latest tag and original root fingerprint through an independently authenticated channel. Rehearse loss of one key, restore an encrypted backup, and replace affected keys under the surviving root quorum. Loss of two root keys without backups blocks ordinary recovery. Stop and seek a separate host trust decision.

For either language follow [withdrawal before repair](language-releases.md#recovery-before-a-previous-release-exists). The [trial evidence](../tasks/github-releases.md#single-maintainer-trial) covers signing and recovery behavior. Before production, record the actual custodian, storage separation, successful restore, absence response, authenticated notices and approved host mapping. Obtain protected delivery and a separate publication decision. Later regional verification belongs to [#81](../tasks/distribution-followup.md).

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
