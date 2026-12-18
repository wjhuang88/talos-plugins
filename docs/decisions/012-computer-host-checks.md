# 012 Check simulated Computer packages with the published CLI

Status: Proposed for [#10](../tasks/computer-extraction.md#check-the-published-hosts) in [#106](https://github.com/wjhuang88/talos-plugins/pull/106). Effective on reviewed merge.

[Decision 010](010-computer-preview-targets.md) covers six producers. Linux x86_64 already has [local installation evidence](../tasks/computer-extraction.md#six-target-receipts-on-2026-12-18) for GNU and musl. The other four targets have static checks and runner-local helper tests. Add a consumer check for each downloadable [Talos v0.12.0-preview.2 CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) against the same signed fixture set. There is no GNU CLI archive in this release. Keep the GNU build, Kit checks and separate Cargo rehearsal.

## Inputs and trust

Use read-only jobs on matching hosted runners for Linux musl x86_64 and arm64, Windows x86_64 MSVC and both Mac architectures. Take only the published CLI from the reviewed release at [bd9248f7](https://github.com/wjhuang88/talos/commit/bd9248f79a5dab4fd004543553781aefd23b33de). Pin each archive and executable by file name, length and SHA-256 in this repository. Use HTTPS and check the archive before reading the sole regular executable into a fresh directory. Verify the extracted bytes before use. Never run a downloaded helper.

Obtain the [disposable repository](009-computer-fixture-signing.md) from this run's signing job. Pass the initial root fingerprint separately from that download. Check the selected bytes against the original build record and the matching signed target. Reject a missing record, a different root or a changed package. Keep the Linux Kit and all six producer checks. Preserve the standalone build and all device boundaries.

## Producer acceptance

Run the published host with an isolated temporary profile. Preview and approve an inactive 0.1.0 install, upgrade to the synthetic 0.1.1 and roll back. Compare status, host target and archive digests after each operation. Retain only the archive and receipt in each version. Check failure with a wrong pin and a changed payload. Record the platform, source revision, CLI and package digests and result. The check may fetch the pinned host before the rehearsal. Use only local sources for installation. Python belongs to CI.

Talos owns the installer, consent, launch authority, device integration and product acceptance. Results cover the compatibility of simulated packages only. On regression stop the candidate and retain the existing unsigned and signed fixture evidence. Require independent technical, security and API review and a maintainer decision for the implementation. Leave production signing, real desktops and release settings separate.
