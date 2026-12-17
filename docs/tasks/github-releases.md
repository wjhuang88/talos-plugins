# Prepare official Bundle assets for GitHub Releases

Status: In Progress on merge of #82

[Receiving #80](https://github.com/wjhuang88/talos-plugins/issues/80) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) cover the initial official channel for signed packages and first setup. Use [decision 008](../decisions/008-github-releases.md). Talos owns retrieval, approval, installation and startup behavior.

## First delivery

[Claim #82](https://github.com/wjhuang88/talos-plugins/pull/82) assigns offline staging to wjhuang88 / Codex on the reviewed merge. Start from that merge or a later main. Release the assignment after acceptance of the checked candidate assets and host receipt. Keep formal publication separate.

Prepare one flat GitHub Release directory for one language from a verified signed candidate. Match the tag to the ID and version. Include the metadata, exact archive and eligible rollback targets. Exercise Rust and Python separately with the existing disposable CI inputs. Keep the synthetic higher version visibly test-only. The release pipeline must never publish these files as production.

1. Check a clean checkout using the locked producer and the [language CI procedure](../language-ci.md). Keep the existing build output intact. Require an empty output location. Reject a missing, unexpected, duplicate, linked, changed, mixed or foreign file. Verify names, lengths, digests and role relationships. Match every output byte to its input.
2. Verify reconstructing the repository from flat assets byte for byte. Use the current Kit qualification for the original bytes. Record a Talos check of both independent candidate releases in separate private stores with one language per request. Test rejection, upgrade and rollback with disposable trust. Keep release credentials and repository write access out of PR jobs.
3. Update the README, CI guide, release instructions and this record. Record source, commands, tested host and Kit, downloaded artifacts and independent review. A failed preparation leaves no publishable partial result. Keep existing public releases unchanged.

Limit this assignment to an offline staging command, tests, candidate CI and documentation. Production signing, a publisher job, tags, repository settings, publication, native programs, starter membership and other platforms remain outside the assignment. Require fresh review and a separate maintainer decision for implementation. If a candidate fails, suspend the staging step and continue retaining the original signed repository.

## Release handoff

No plugin Release exists at intake. Keep #80 open for permanent root custody and renewal, protected publication, the released Test Kit pin, the first eligible rollback decision and acceptance of the real downloaded bytes. Reuse this channel for each approved starter package when Talos provides a compatible profile. Keep languages on demand and simulated Computer fixtures out of setup. [Additional platforms](distribution-followup.md) are deferred.
