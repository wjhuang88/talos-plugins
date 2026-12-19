# Independent language releases

Proposed for [language extraction #4](../tasks/language-extraction.md) under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). [Decision 004](../decisions/004-language-packages.md) already separates the packages. This proposal covers tag naming and release evidence. It grants no publication or signing authority. The [current workflow](../../.github/workflows/language.yml) produces disposable test candidates.

The maintainer selected [GitHub Releases](../decisions/008-github-releases.md) for the initial channel. Regional verification belongs to [#81](../tasks/distribution-followup.md) and can follow the first release. Keep trust, recovery and release authorization checks.

## One tag per Bundle ID and version

Use `bundle-<id>-v<version>` in this repository. A release of one language must leave the other language's version, files and trust history unchanged. Two IDs may use the same reviewed source commit. Each needs its own tag, artifact, approval and rollback record.

| ID and component | Version source | Tag example | Capability |
|---|---|---|---|
| `talos-language-rust` | [Rust](../../languages/rust/BUNDLE_VERSION) | `bundle-talos-language-rust-v0.3.0` | `language.rust` |
| `talos-language-python` | [Python](../../languages/python/BUNDLE_VERSION) | `bundle-talos-language-python-v0.3.0` | `language.python` |

Examples reserve no versions. For a new payload, read the selected ID's version from the tagged commit. Follow the [packager](../../package/src/main.rs) and require three canonical decimal u32 fields separated by dots. Reject leading zeros except for the value zero, extra suffixes, unknown IDs, mismatched versions and previously used tags. Keep the Cargo workspace, Test Kit and Talos application versions independent. Never move or reuse a failed release tag. Preserve the failed record and prepare a new patch version.

Protect the tag namespace before enabling a release job. A tag may select only the reviewed source commit. Verify the commit, current approvals and required checks independently of the event that started the workflow. A tag alone cannot select a trust root or authorize publishing.

### Renew or withdraw without a new package

[Decision 008](../decisions/008-github-releases.md#file-mapping) requires a new immutable GitHub Release for each signed snapshot. Record the tag version, signed role versions and eligible package versions separately. A release can retain the same package or withdraw every target. Only a target in the authenticated index can be installed.

| Example snapshot for one ID | Eligible TBND versions | Operator action |
|---|---|---|
| 1.4.0 first package | 1.4.0 | Review the initial fingerprint and the 1.4.0 package |
| 1.4.1 renewal | 1.4.0 | Use the 1.4.1 snapshot to renew an installation or retrieve 1.4.0 |
| 1.4.2 withdrawal | None | Record the withdrawal on installed hosts and deny a new installation |
| 1.4.3 correction | 1.4.3 | Qualify the corrected bytes and retain any local exclusions |

For this proposed convention, reserve the next unused patch tag for each metadata update. Skip those tag numbers when assigning a version to new bytes. Keep the original version files and digests for retained targets. Record the reviewed source of each retained target and the separate commit used to prepare the new snapshot. Never rebuild a retained payload from another revision. Preserve the assets digest and publisher state digest separately. The [staging tool](../releases/README.md#stage-and-restore-renewable-assets) does not authenticate a tag.

The [published preview](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) ties GitHub downloads to the target version. It cannot request the example 1.4.0 package directly from the 1.4.1 tag. Verify the restored signed repository offline under the original pin. Before relying on different versions online, demonstrate both an empty-store installation and a refresh on the supported released host. Record each exact command, role expiry and status after restart. Never advertise an expired tag as a fallback.

## Compatibility and artifacts

Both rows use the [same protocol](../decisions/003-tbnd.md). The [encoder](../../package/src/archive.rs) emits TBND v1, manifest schema 3, host protocol 1 only, capability version 1.0.0, WASM ABI 2 and target `portable`. The signed target uses [custom schema 2](../../package/src/candidate.rs). Record the actual released host and Kit versions tested. A protocol range alone cannot establish compatibility with a published application.

For each ID, qualify one `<id>-<version>-portable.tbnd` containing its own module, license and notices. The signed repository serves those exact bytes at `targets/<sha256>.<id>-<version>-portable.tbnd`. Keep the [platform archive rule](../releases/README.md#platform-archives) for future native executables. Native helpers have no release target in this language profile.

## Evidence before publication

1. Record tag, source SHA, lockfile digest, Rust version, target compiler and archiver versions, flags and CI run. Verify the required checks cover that commit. Reuse only matching artifacts. Record file length, SHA-256, component digest and provenance. Check notice coverage and reject damaged or substituted inputs.
2. In a clean checkout, check the exact bytes with a released Kit pinned by version and digest. Record the [consumer run](../language-ci.md), host installation and compatibility rejection. Verify the other language remains unchanged across an upgrade and explicit offline rollback.
3. Require independent review, a separate maintainer release decision and approved production key custody. Keep PR jobs read-only. Use the restricted publisher only after every required platform passes. Never promote a rehearsal root, a synthetic upgrade or a CI-only Kit.
4. Keep one signed repository per ID. Check the current and previous eligible targets and the versioned metadata at each origin. Publish the timestamp last. Record release URLs and the prior verified release in the [release record](../releases/README.md). Before advertising a regional endpoint, verify [mainland access](../releases/distribution-options.md#mainland-china-access) without the global origin and attach those receipts under #81.
5. On failure stop publication, preserve evidence and retain the last verified version. Use an eligible retained release for rollback. Preserve metadata history. The host owns trust, consent, installation and activation.

## Recovery before a previous release exists

The first public version of each ID has no rollback target. A fixed successor can also lack a safe predecessor if the publisher withdrew the only earlier version. On 2026-12-18 the maintainer chose signed withdrawal followed by a corrected version for both `talos-language-rust` and `talos-language-python`. Apply the procedure to the affected ID only. Allow a temporary gap in service. Each publication still requires production authority and the evidence above.

1. **Stop distribution of the affected version.** Record its ID, version, digest and incident time. Preserve the signed history and original tag. Issue newer signed metadata that omits the affected target. If it was the only target, sign an empty target set. Replicate the new targets and snapshot metadata to every approved origin, verify the files, then publish the new timestamp last. Stop advertising a mirror that cannot serve the withdrawal.
2. **Check both fresh and existing installations.** An offline client knows only its saved metadata. Even a fresh client with the right root can accept an unexpired older index. Check every advertised route from an empty store and a store that selected the withdrawn release. Include independent mainland access when qualifying a regional route under #81. Record the metadata versions, hashes, expiration times, failure results and the interval during which an older index can still be accepted.
3. **Tell operators how to stop use.** End affected sessions, disable the ID and check [local state](https://github.com/wjhuang88/talos/blob/a7e654679054986ecb16bab7eeb6fd1f04b9a059/docs/reference/LOCAL-BUNDLES.md#record-exclusions). A preview alone leaves saved trust unchanged. For a reviewed update, verify the source and the original root before approval. An attempt to install a withdrawn version can fail while recording newer trust. For an installed copy, check `talos bundle status ID` for [withdrawn eligibility](https://github.com/wjhuang88/talos/blob/a7e654679054986ecb16bab7eeb6fd1f04b9a059/docs/reference/OFFLINE-BUNDLES.md#interpret-status-and-recover) and `talos bundle list` for the local exclusion. Confirm that a new session cannot select that version. Preserve the store and the exclusion if the update fails.
4. **Qualify a successor.** Follow the usual release checks with a new version and tag. Prove that an approved update retains exclusions, rejects the withdrawn version and leaves the other language intact. Clear an exclusion only on an operator's separate decision. Verify a new session with fresh approval. Resume ordinary rollback checks as soon as a previous eligible release exists.

The [Linux rehearsal](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7711096645) used one initial target, an empty signed target set and a synthetic successor for each language. Both offline and loopback HTTPS checks retained the withdrawal after approval and rejected an older mirror. The successor contained the same guest code. A production decision still needs a tested fix, released host and Kit, evidence from the advertised origin and a plan for users who have yet to receive the update.

## Open decisions

Review the tag convention and [custody trial](official-language-signing.md#who-signs-and-who-renews) before production. The rollback requirement remains in force. Both language tag patterns have [creation and retention rules](../tasks/github-releases.md#repository-settings-on-2026-12-19). [The restricted job](../tasks/github-releases.md#publisher-acceptance-on-2026-12-19) has passed offline rehearsal and remains inactive. Production signing, activation and approval of each release remain open. [Regional qualification](../tasks/distribution-followup.md) follows initial GitHub delivery. Source retirement still requires installed same-session use of the released packages under [Talos #616](https://github.com/wjhuang88/talos/issues/616).
