# Independent language releases

Proposed for [language extraction #4](../tasks/language-extraction.md) under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). [Decision 004](../decisions/004-language-packages.md) already separates the packages. This proposal covers tag naming and release evidence. It grants no publication or signing authority. The [current workflow](../../.github/workflows/language.yml) produces disposable test candidates.

## One tag per Bundle ID and version

Use `bundle-<id>-v<version>` in this repository. A release of one language must leave the other language's version, files and trust history unchanged. Two IDs may use the same reviewed source commit. Each needs its own tag, artifact, approval and rollback record.

| ID and component | Version source | Tag example | Capability |
|---|---|---|---|
| `talos-language-rust` | [Rust](../../languages/rust/BUNDLE_VERSION) | `bundle-talos-language-rust-v0.3.0` | `language.rust` |
| `talos-language-python` | [Python](../../languages/python/BUNDLE_VERSION) | `bundle-talos-language-python-v0.3.0` | `language.python` |

Examples reserve no versions. Read the selected ID's version from the tagged commit. Follow the [packager](../../package/src/main.rs) and require three canonical decimal u32 fields separated by dots. Reject leading zeros except for the value zero, extra suffixes, unknown IDs, mismatched versions and previously used tags. Keep the Cargo workspace, Test Kit and Talos application versions independent. Never move or reuse a failed release tag. Preserve the failed record and prepare a new patch version.

Protect the tag namespace before enabling a release job. A tag may select only the reviewed source commit. Verify the commit, current approvals and required checks independently of the event that started the workflow. A tag alone cannot select a trust root or authorize publishing.

## Compatibility and artifacts

Both rows use the [same protocol](../decisions/003-tbnd.md). The [encoder](../../package/src/archive.rs) emits TBND v1, manifest schema 3, host protocol 1 only, capability version 1.0.0, WASM ABI 2 and target `portable`. The signed target uses [custom schema 2](../../package/src/candidate.rs). Record the actual released host and Kit versions tested. A protocol range alone cannot establish compatibility with a published application.

For each ID, qualify one `<id>-<version>-portable.tbnd` containing its own module, license and notices. The signed repository serves those exact bytes at `targets/<sha256>.<id>-<version>-portable.tbnd`. Keep the [platform archive rule](../releases/README.md#platform-archives) for future native executables. Native helpers have no release target in this language profile.

## Evidence before publication

1. Record tag, source SHA, lockfile digest, Rust version, target compiler and archiver versions, flags and CI run. Verify the required checks cover that commit. Reuse only matching artifacts. Record file length, SHA-256, component digest and provenance. Check notice coverage and reject damaged or substituted inputs.
2. In a clean checkout, check the exact bytes with a released Kit pinned by version and digest. Record the [consumer run](../language-ci.md), host installation and compatibility rejection. Verify the other language remains unchanged across an upgrade and explicit offline rollback.
3. Require independent review, a separate maintainer release decision and approved production key custody. Keep PR jobs read-only. Use the restricted publisher only after every required platform passes. Never promote a rehearsal root, a synthetic upgrade or a CI-only Kit.
4. Keep one signed repository per ID. Check the current and previous eligible targets and the versioned metadata at each origin. Publish the timestamp last. Verify [mainland access](../releases/distribution-options.md#mainland-china-access) without the global origin. Record release URLs, regional receipts and the prior verified release in the [release record](../releases/README.md).
5. On failure stop publication, preserve evidence and retain the last verified version. Use an eligible retained release for rollback. Preserve metadata history. The host owns trust, consent, installation and activation.

## Open decisions

Review this naming convention before adoption. Define how the first release can meet the rollback requirement when there is no prior public release. Retain that gate until an explicit decision and verified recovery evidence exist. Production signing, protected tags, a restricted publishing job and regional qualification remain outstanding. Source retirement still requires installed same-session use under [Talos #616](https://github.com/wjhuang88/talos/issues/616).
