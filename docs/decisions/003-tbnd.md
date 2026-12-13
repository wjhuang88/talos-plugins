# 003 Single TBND language file

Status: Accepted upon independent review and [#33](https://github.com/wjhuang88/talos-plugins/pull/33) merge for [#31](https://github.com/wjhuang88/talos-plugins/issues/31).

## Authority

Pin [Talos ADR-118](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md) and the unchanged trust rules of [ADR-117](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/117-signed-offline-bundle-installation.md). This supersedes the file format and target names of [decision 002](002-ephemeral-signing.md). Retain its four disposable roles, metadata validation, independent host check and publication exclusion.

## Producer

The maintainer chose direct replacement before release. The packager emits one `.tbnd` distribution file containing both providers and both notice assets. Keep explicit schema 1 directories for development. Remove the ZIP writer, target and qualification path. Reject the old suffix. New candidates use version 0.2.0 and test-only 0.2.1 with fresh test roots. The change reserves no tag and publishes no release.

Use the host-defined header, single manifest and Zstandard frame. Sort entries by ASCII path before encoding. Produce identical bytes from identical inputs with the pinned Rust toolchain and lock. Limit input sizes before reading. Bind each uncompressed size and SHA-256. Hash the entire exported TBND file in signed metadata. Keep guest source, permissions and runtime behavior unchanged.

Use [zstd-pure-rs 0.2.0](https://docs.rs/zstd-pure-rs/0.2.0/zstd_pure_rs/) under BSD-3-Clause, with no native codec binding. Isolate its internal unsafe implementation to trusted build inputs in the packager. Use an unwinding profile for the build tool, contain panics and check the error result before writing. Use level 9. Keep the compressor out of the WASM graph. Validate its exact output independently in producer CI and again through the host decoder. Use Python 3.14's [standard Zstandard module](https://docs.python.org/3.14/library/compression.zstd.html) for script-only checks. No interpreter runs in a guest or is required to consume the Bundle in Talos.

## Qualification and recovery

Compare independently decoded payloads with the two Cargo outputs, license and notice files. Require exact frame consumption, lengths and manifest values. Verify the signed original matches the development file byte for byte. The test upgrade changes only version metadata. Reject malformed headers, undeclared or altered bytes and superseded artifacts. Record the candidate source, CI, exact digests, approval and signed host installation, upgrade and rollback in [the task](../tasks/tbnd.md).

Stop a failed candidate. Keep evidence and existing test stores intact. Use fresh metadata and a separate new rehearsal store. Never load old ZIP inputs as TBND, infer production trust or authorize an official release. [Language extraction](../tasks/language-extraction.md) retains released Kit consumption and final source cutover.
