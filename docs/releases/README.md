# Release evidence

Owner: wjhuang88

For each candidate record immutable tag, source SHA, host protocol and Test Kit versions, platform matrix, artifact digests, signature and provenance, CI and device receipts, approval and rollback release.

No official Bundle release has been published. Obtain a separate maintainer decision after all required checks pass on the candidate bytes. PR jobs have read-only credentials.

## Platform archives

The [TBND producer](../tasks/tbnd.md) owns signing test metadata for the exact `.tbnd` bytes under target custom schema 2. Official releases require separate key custody and authorization.

Use one bundle ID and version across supported platforms. Publish one portable `.tbnd` file for a bundle containing only portable WASM and data. For a bundle with native CLI tools or managed services, publish one self-contained `.tbnd` file per qualified target triple, including the required executables, resources, licenses and notices. Document OS, architecture and ABI where applicable. Test the packaged bytes on every advertised target and record the archive digest with each result.

Provide an unambiguous target-to-archive mapping in the signed release index. Talos owns automatic archive selection, verification, installation and process supervision. The plugin release record links the corresponding host acceptance and prior verified version for rollback. Track the schema and carrier design in the [host delivery proposal](https://github.com/wjhuang88/talos/pull/1283).

[Distribution research](distribution-options.md) compares HTTPS object storage, OCI registries and generic package registries for hosting the same verified archives.

[Free hosting research](free-hosting.md) records no-cost starting options for independent publishers, billing risks and regional checks. No provider is approved.

## Regional qualification

For each advertised region, record the approved endpoints, operator, release and previous eligible version, trust metadata revisions, signed index digest, archive digests and publication order. Retain evidence that the regional origin can serve a cold request without the global origin. Verify fresh installation, upgrade, failure recovery and explicit rollback. Link [mainland network samples](distribution-options.md#mainland-china-access) before claiming mainland availability. The first regional qualification is pending.

## Disposable signing qualification

Use the [candidate procedure](../../README.md#generate-a-signed-test-repository) and [CI handoff](../language-ci.md#signed-test-repository) to exercise offline compatibility before release. A test root has no recoverable signing keys. A candidate's synthetic upgrade version has no release standing. Preserve the failed evidence and regenerate in a new directory. Keep prior stores intact. Fall back to explicit development directories if necessary.

For a production repository the authorized publisher must retain the versioned root chain, verify each hash-prefixed target and versioned targets and snapshot file at each origin, and publish timestamp last. Production key custody, release approval, rollback eligibility, provenance and regional checks are outstanding.

## Language release units

[Decision 004](../decisions/004-language-packages.md) defines independent Rust and Python packages. The [language release proposal](../proposals/language-releases.md) describes a tag per ID and version, the compatibility matrix and the open first-release rollback decision. Keep each signed repository complete on both global and mainland endpoints. Verify each ID's current and previous eligible target independently before any release. The earlier combined candidate remains [historical evidence](../tasks/tbnd.md#cross-repository-qualification).

If there is no previous eligible version, keep publication blocked and review the [proposed recovery procedure](../proposals/language-releases.md#recovery-before-a-previous-release-exists). Record the affected ID, withdrawal and replacement evidence, outstanding offline exposure and the maintainer's decision separately from any release approval.
