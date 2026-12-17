# Release evidence

Owner: wjhuang88

For each candidate record immutable tag, source SHA, host protocol and Test Kit versions, platform matrix, artifact digests, signature and provenance, CI and device receipts, approval and rollback release.

No official Bundle release has been published. Obtain a separate maintainer decision after all required checks pass on the candidate bytes. PR jobs have read-only credentials.

Use [GitHub Releases](../decisions/008-github-releases.md) first, including official packages for initial setup. [#80](../tasks/github-releases.md) owns the asset layout and publication evidence. The regional checks below apply to [later distribution work](../tasks/distribution-followup.md). An initial GitHub release leaves mainland coverage unverified.

The [offline rehearsal](../language-ci.md#offline-release-rehearsal) checks only the disposable two-version language layout. Never publish its synthetic upgrade, temporary signatures or build record. A production draft needs an independently approved root, signed target history, first-release recovery plan and a qualified Kit. Verify the [exact names and bytes](../decisions/008-github-releases.md#file-mapping) before and after publication with the signed timestamp uploaded last. Preserve previous tags. The rehearsal has no publish step.

## Platform archives

The [TBND producer](../tasks/tbnd.md) owns signing test metadata for the exact `.tbnd` bytes under target custom schema 2. Official releases require separate key custody and authorization.

Use one bundle ID and version across supported platforms. Publish one portable `.tbnd` file for a bundle containing only portable WASM and data. For a bundle with native CLI tools or managed services, publish one self-contained `.tbnd` file per qualified target triple, including the required executables, resources, licenses and notices. Document OS, architecture and ABI where applicable. Test the packaged bytes on every advertised target and record the archive digest with each result.

Provide an unambiguous target-to-archive mapping in the signed release index. Talos owns automatic archive selection, verification, installation and process supervision. The plugin release record links the corresponding host acceptance and prior verified version for rollback. Track the schema and carrier design in the [host delivery proposal](https://github.com/wjhuang88/talos/pull/1283).

[Distribution research](distribution-options.md) compares HTTPS object storage, OCI registries and generic package registries for hosting the same verified archives.

[Free hosting research](free-hosting.md) records no-cost starting options for independent publishers, billing risks and regional checks. No provider is approved.

## Regional qualification

For each advertised region, record the approved endpoints, operator, release and previous eligible version, trust metadata revisions, signed index digest, archive digests and publication order. Retain evidence that the regional origin can serve a cold request without the global origin. Verify fresh installation, upgrade, failure recovery and explicit rollback. Link [mainland network samples](distribution-options.md#mainland-china-access) before claiming mainland availability. The first regional qualification is pending.

### Compare two language repositories

For one Bundle ID, take the approved file list, lengths, SHA-256 values and initial root fingerprint from the publisher's independent records. Compare each origin with that record. Two sites can agree on the same stale files. Never regenerate the signatures separately at each site.

1. Before publishing the timestamp, verify the immutable files at both sites. Include every numbered root from 1 through the approved root, the versioned snapshot and targets metadata, and every referenced archive including the prior eligible release. The [six-file CI example](../language-ci.md#signed-test-repository) has only one root and a synthetic update. Use the actual release inventory after rotation.
2. Publish the same signed `metadata/timestamp.json` last. Fetch it and repeat the checks from each [direct HTTPS base](free-hosting.md). Record the exact paths, status codes, byte counts, digests and time. Require a 404 for the absent next root. Stop the rollout if either site is incomplete, stale or inconsistent.
3. With the independently confirmed initial fingerprint, run [host verification](https://github.com/wjhuang88/talos/blob/9dbc268340fac9d9578d0c2659f16d2f987d0502/docs/reference/OFFLINE-BUNDLES.md) on each downloaded copy. Use empty private stores to check the current and previous eligible versions separately. Then test upgrade and explicit rollback in a retained store. Rollback can use local bytes even when the site lacks the previous file. Keep the two results separate.

See the [offline rehearsal](../tasks/language-extraction.md#two-copies-of-one-language-repository-on-2026-12-15). Attach the independent carrier results to the regional qualification record.

## Disposable signing qualification

Use the [candidate procedure](../../README.md#generate-a-signed-test-repository) and [CI handoff](../language-ci.md#signed-test-repository) to exercise offline compatibility before release. A test root has no recoverable signing keys. A candidate's synthetic upgrade version has no release standing. Preserve the failed evidence and regenerate in a new directory. Keep prior stores intact. Fall back to explicit development directories if necessary.

For a production repository the authorized publisher must retain the versioned root chain, verify each hash-prefixed target and versioned targets and snapshot file at each origin, and publish timestamp last. Production key custody, release approval, rollback eligibility, provenance and regional checks are outstanding.

## Language release units

[Decision 004](../decisions/004-language-packages.md) defines independent Rust and Python packages. The [language release proposal](../proposals/language-releases.md) describes a tag per ID and version, the compatibility matrix and the open first-release rollback decision. Keep each signed repository complete on both global and mainland endpoints. Verify each ID's current and previous eligible target independently before any release. The earlier combined candidate remains [historical evidence](../tasks/tbnd.md#cross-repository-qualification).

If there is no previous eligible version, keep publication blocked and review the [proposed recovery procedure](../proposals/language-releases.md#recovery-before-a-previous-release-exists). Record the affected ID, withdrawal and replacement evidence, outstanding offline exposure and the maintainer's decision separately from any release approval.
