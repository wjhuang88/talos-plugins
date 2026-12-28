# 027 Direct GitHub releases of 21 portable language packages

Status: Effective on reviewed merge for [I004](../iterations/I004-language-releases.md)
under [#197](../tasks/language-migration.md#direct-release-assignment).
The [maintainer decision](https://github.com/wjhuang88/talos-plugins/issues/197#issuecomment-8136549395)
covers the exact 0.1.0 packages after requalification and independent review.

## Distribution boundary

Publish the 21 [accepted files](../tasks/language-migration.md#local-producer-receipt)
as regular, immutable GitHub Releases. Use the versioned URLs from
[ADR-153](https://github.com/wjhuang88/talos/blob/3ad536ed359788ced87e53e640bd365f91bf42f5/docs/decisions/153-direct-releases.md).
For each canonical ID use one tag `bundle-talos-language-<id>-v0.1.0`
and one file `<sha256>.talos-language-<id>-0.1.0-portable.tbnd`.
The prefix is the lowercase SHA-256 of the complete, unchanged archive.
Publish a permanent manifest in this repository with source, version,
ABI, asset names, lengths, URLs, digests and evidence. Never use latest
for resolution. Leave installation, permissions, defaults and any future
grammar retirement with [Talos #616](https://github.com/wjhuang88/talos/issues/616).

This extends the channel and naming in [008](008-github-releases.md).
The existing [signed snapshot workflow](019-developer-preview.md) serves
a different client and only accepts Rust and Python previews. It cannot
publish these files. Keep that workflow, its tag protections, the
[hold on #80](../tasks/github-releases.md#hold-on-2026-12-21) and
all existing releases intact. No signing keys, settings changes or new
trust grants. A GitHub release attestation binds a tag and file to this
repository. It gives no independent Talos publisher authentication,
signed expiry, withdrawal or automatic update. A compromised source can
supply a structurally valid guest. Record this in each release.

## Approval and transfer

1. Use the [I003 handoff commit](https://github.com/wjhuang88/talos-plugins/commit/e58c22266f9bf43112a4d1ac2663632e52fcfb46)
   on main. Verify ancestry, all nine [main checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52202789503),
   isolated locked rebuilds and equality to the approved Clang 23.1.7
   packages. Keep CI's distinct compiler output separate. Verify notices,
   the pinned Kit, the [installed host receipt](https://github.com/wjhuang88/talos/issues/616#issuecomment-8135212672)
   and recovery. Retain the recorded semantic limits.
2. Check [repository protections](017-publication-protection.md) and
   immutable releases. The two signed tag rulesets cover Rust and Python
   only. For each additional language require a fresh name and no tag
   before publication. Stage an owner-created draft without a permanent
   tag. Verify its metadata, asset ID and downloaded bytes before approval.
   Bind those values to the reviewed publisher. Do not replace files.
3. Use a temporary, independently reviewed workflow following the
   [direct release precedent](../releases/computer-0.1.0-windows.md#public-verification-on-2026-12-25)
   and the review controls from [018](018-restricted-publisher.md).
   Require owner dispatch from protected main, first attempt, serialization,
   the main-only `language-release` environment and pre-deployment
   review under the maintainer's delegation. Limit writes to the publication
   job. GitHub contents write access is broader than this operation.
   No signing material or untrusted code runs in the job.
4. Before each publication recheck main, the unused tag, the draft by
   numeric ID, title, body, target and sole attachment against the reviewed
   evidence. Download and hash the bytes. Make at most one publication
   request for that draft, binding the tag and source with draft, prerelease
   and latest promotion disabled. Confirm the response, immutable public
   state, tag and asset. GitHub cannot make these checks and the write
   atomic. Keep exclusive control of the drafts during the operation.
5. Independently verify the public release and asset attestations, anonymous
   downloads, SHA-256, complete TBND contents and Kit report for every ID.
   Keep the publication run and permanent manifest. Retire the temporary
   authority through review. The host owner verifies client consumption.

## Failure and recovery

Preserve the exact state on any discrepancy. Inspect an uncertain write
before any further action. Never retry it automatically or reuse a failed
tag. Keep successful releases intact. Resume only separately reviewed,
untouched work. For an affected public package, notify the host, stop
recommending that version, remove the explicit selection and rebuild the
session. Keep unrelated choices and user data. There is no predecessor
for these IDs. Built-ins remain available in the current host. A repair
needs a new version, review and tag. GitHub can still remove an entire
release and mutable notes cannot serve as the integrity record.

## Rust and Python

Keep both immutable [0.3.0 previews](../releases/language-0.3.0.md).
A regular direct release needs a new real version and unused tag per ID,
separate maintainer scope and approval, review of the source, licenses,
exact Kit and host results, compatibility with existing installations,
replacement and rollback to the retained preview, protected publication
and public verification. Synthetic upgrades are ineligible. A production
signed channel additionally needs the [custody and recovery decisions](../tasks/github-releases.md#hold-on-2026-12-21)
and host recognition. Never promote a preview root or reuse test keys.
