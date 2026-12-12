# Release evidence

Owner: wjhuang88

For each candidate record immutable tag, source SHA, host protocol and Test Kit versions, platform matrix, artifact digests, signature and provenance, CI and device receipts, approval and rollback release.

No official Bundle release has been published. The maintainer authorizes publication after all required checks pass on the candidate bytes. PR jobs have read-only credentials.

## Platform archives

The [candidate publisher](../tasks/signed-candidates.md) owns signing test metadata for the exact producer ZIP. Official releases require separate key custody and authorization.

Use one bundle ID and version across supported platforms. Publish one portable archive for a bundle containing only portable WASM and data. For a bundle with native CLI tools or managed services, publish one self-contained archive per qualified target triple, including the required executables, resources, licenses and notices. Document OS, architecture and ABI where applicable. Test the packaged bytes on every advertised target and record the archive digest with each result.

Provide an unambiguous target-to-archive mapping in the signed release index. Talos owns automatic archive selection, verification, installation and process supervision. The plugin release record links the corresponding host acceptance and prior verified version for rollback. Track the schema and carrier design in the [host delivery proposal](https://github.com/wjhuang88/talos/pull/1283).

[Distribution research](distribution-options.md) compares HTTPS object storage, OCI registries and generic package registries for hosting the same verified archives.

## Regional qualification

For each advertised region, record the approved endpoints, operator, release and previous eligible version, trust metadata revisions, signed index digest, archive digests and publication order. Retain evidence that the regional origin can serve a cold request without the global origin. Verify fresh installation, upgrade, failure recovery and explicit rollback. Link [mainland network samples](distribution-options.md#mainland-china-access) before claiming mainland availability. The first regional qualification is pending.
