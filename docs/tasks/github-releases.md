# Prepare official Bundle assets for GitHub Releases

Status: In Progress

[Receiving #80](https://github.com/wjhuang88/talos-plugins/issues/80) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) cover the initial official channel for signed packages and first setup. Use [decision 008](../decisions/008-github-releases.md). Talos owns retrieval, approval, installation and startup behavior.

## First delivery

[Claim #82](https://github.com/wjhuang88/talos-plugins/pull/82) assigns offline staging to wjhuang88 / Codex on the reviewed merge. Start from that merge or a later main. Release the assignment after acceptance of the checked candidate assets and host receipt. Keep formal publication separate.

Prepare one flat GitHub Release directory for one language from a verified signed candidate. Match the tag to the ID and version. Include the metadata, exact archive and eligible rollback targets. Exercise Rust and Python separately with the existing disposable CI inputs. Keep the synthetic higher version visibly test-only. The release pipeline must never publish these files as production.

1. Check a clean checkout using the locked producer and the [language CI procedure](../language-ci.md). Keep the existing build output intact. Require an empty output location. Reject a missing, unexpected, duplicate, linked, changed, mixed or foreign file. Verify names, lengths, digests and role relationships. Match every output byte to its input.
2. Verify reconstructing the repository from flat assets byte for byte. Use the current Kit qualification for the original bytes. Record a Talos check of both independent candidate releases in separate private stores with one language per request. Test rejection, upgrade and rollback with disposable trust. Keep release credentials and repository write access out of PR jobs.
3. Update the README, CI guide, release instructions and this record. Record source, commands, tested host and Kit, downloaded artifacts and independent review. A failed preparation leaves no publishable partial result. Keep existing public releases unchanged.

Limit this assignment to an offline staging command, tests, candidate CI and documentation. Production signing, a publisher job, tags, repository settings, publication, native programs, starter membership and other platforms remain outside the assignment. Require fresh review and a separate maintainer decision for implementation. If a candidate fails, suspend the staging step and continue retaining the original signed repository.

## Offline candidate on 2026-12-17

The [claim](https://github.com/wjhuang88/talos-plugins/pull/82) reached main at [941a3959](https://github.com/wjhuang88/talos-plugins/commit/941a3959c35ffe2ea877bc8a6afad9c96b60e815). A clean Linux build using Rust 1.99.0 passed formatting, both individual guest tests, locked workspace tests, strict Clippy and archive checks. Run the [rehearsal commands](../../README.md#rehearse-github-release-assets) after signing, then repeat the [round trip](../language-ci.md#offline-release-rehearsal).

Tested the clean local build and the three [main downloads](https://github.com/wjhuang88/talos-plugins/actions/runs/50012948364) separately. The latter matched the 20 checked files with build record SHA-256 `df7a3d8999ec72b36da1135ce6530aa8aa71bf266a71214f56ae876e07ab86e2`. For each build, both flat directories reconstructed the signed repositories byte for byte. The [candidate Linux x86_64 musl Kit](https://github.com/wjhuang88/talos/actions/runs/50009967798) with digest `a5cd2b7804a7fcc6bd855c39d869b2a08a32510008e6222736ad3c7f49bed182` passed nine inputs. The locked Linux x86_64 GNU [Talos build](https://github.com/wjhuang88/talos/commit/13230ee8a4d7da797b7b8bf21bd2c7f24c138886) used an empty PATH, no network and separate private stores. It rejected a wrong root before writing, verified and installed each 0.3.0 inactive, upgraded to the synthetic 0.3.1 and returned to the original digest after fresh approval. The downloaded originals were `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` for Rust and `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` for Python.

Repeat with the reviewed implementation's own CI downloads before releasing this assignment. No production trust, remote asset download or published Kit is implied.

## Release handoff

No plugin Release exists at intake. Keep #80 open for permanent root custody and renewal, protected publication, the released Test Kit pin, the first eligible rollback decision and acceptance of the real downloaded bytes. Reuse this channel for each approved starter package when Talos provides a compatible profile. Keep languages on demand and simulated Computer fixtures out of setup. [Additional platforms](distribution-followup.md) are deferred.
