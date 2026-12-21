# Rust and Python 0.3.0 developer previews

The [Rust](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-rust-v0.3.0) and [Python](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-python-v0.3.0) releases are independent portable language packages for Talos. Each contains one ABI 2 WebAssembly guest, its license and notices. Each GitHub prerelease has one TBND and four signed metadata files. The generated source archives are outside the installation set.

Use the [published Talos CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) in a separate private store. Authenticate the developer and complete initial root fingerprint through an independent trusted channel before following the [download procedure](https://github.com/wjhuang88/talos/blob/7d0d89e83c765afe62403779b4faf64fb7d596bc/docs/reference/LANGUAGE-DOWNLOAD.md#use-github-releases). The digests on this site help compare files. They cannot establish the publisher’s identity. The host’s installed publisher table is empty. Review the offer for the exact language before confirming. Installation leaves the plugin inactive.

## Deadlines and recovery

The first snapshots were signed at 2026-12-20 14:10:19 UTC. Check for newer withdrawal or renewal instructions before use.

| UTC | Operator action |
|---|---|
| 2027-01-03 14:10:19 | wjhuang88 reviews and renews each language independently under a new tag. |
| 2027-01-19 14:10:00 | The two developer preview permissions expire unless revoked earlier. A new grant needs a separate review. |
| 2027-01-19 14:10:19 | The original targets, snapshot and timestamp expire. Stop using expired metadata. |
| 2027-09-21 14:10:19 | Begin initial root renewal if the preview series continues. |
| 2027-12-20 14:10:19 | Both initial roots expire. |

[Single-workstation custody](../decisions/019-developer-preview.md) allowed encrypted file recovery for all 16 role keys. Loss of that workstation or its credential store could prevent renewal or withdrawal. Independent recovery is outstanding. Follow [withdrawal before repair](README.md#language-release-units) for either first package. There is no eligible predecessor. Preserve the original tag, initial pin and user exclusions. A disconnected client can miss a withdrawal until expiry. For v0.12.0-preview.2 use a verified [offline snapshot](README.md#developer-previews) when a new tag carries the same package version or a withdrawal.

## Published files

[Main build 50598062168](https://github.com/wjhuang88/talos-plugins/actions/runs/50598062168), attempt 1, used [41d9ac7c](https://github.com/wjhuang88/talos-plugins/commit/41d9ac7cee3fe34f26836d36205d5e02992ebac6). The build record SHA-256 is `dc0a3d49109c66ff42fc72cc95798e4fc3749868d26f549984fe676b3f17e689`. An isolated rebuild with Rust 1.99.0 and Ubuntu Clang/LLVM 21.1.8-6ubuntu1 reproduced the archives. Only the original 0.3.0 files entered publication. Each release used fresh preview keys, two root signatures, two targets signatures and one signature each for snapshot and timestamp.

For each table the rows follow the actual acknowledged upload order. The [inventory digest](README.md#stage-and-restore-renewable-assets) covers the exact filenames, lengths and SHA-256 values. The [draft review digest](README.md#review-one-prepared-draft) additionally binds the build, tag, release text, preview flag and attachment IDs.

### Rust

[Release 490553890](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-rust-v0.3.0) was published at 2026-12-21T00:55:50Z by [run 50703894244](https://github.com/wjhuang88/talos-plugins/actions/runs/50703894244) on the first attempt.

- Annotated tag `bundle-talos-language-rust-v0.3.0` points to the build commit through tag object `48727506952d4777c85d230510c66d9406f3eca2`.
- WASM SHA-256 `9fc56d315df56ca4a26eddce40ed24ad97cfc559ef656d70070c95ba26531fd5`
- Inventory SHA-256 `5378ea2b249834e4c71e519a662b7ba5cb7e79c54880b3bf7171d731bf9938a6`
- Draft review SHA-256 `50924cce4789c03cf44256825042b22786251f9a586a5bff3dfc7c21b4540729`

| File | GitHub asset ID | Bytes | SHA-256 |
|---|---:|---:|---|
| `1.root.json` | 913274981 | 2829 | `4fafb8ce84db659168b8f0ea69049ffc157a47dab3c9cb0e343ebe3b4443fec9` |
| `1.snapshot.json` | 913275049 | 467 | `bcff1be61d0ddffbca1bac88309a61e45942d69f9499ae4660a142a0540ea03b` |
| `1.targets.json` | 913275133 | 803 | `a5495e5b4629eaec4ca7fb09e4b7acfb373b6a12aa0fc53928645c26151644d3` |
| `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210.talos-language-rust-0.3.0-portable.tbnd` | 913275206 | 535922 | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` |
| `timestamp.json` | 913275601 | 469 | `ae4388fbf774cb7622ddf95c589a2db66c5954633c49bd85ac96b5c1c1d414d9` |

### Python

[Release 490556453](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-language-python-v0.3.0) was published at 2026-12-21T01:03:22Z by [run 50704759973](https://github.com/wjhuang88/talos-plugins/actions/runs/50704759973) on the first attempt.

- Annotated tag `bundle-talos-language-python-v0.3.0` points to the build commit through tag object `05508c846170e6d4ee66102adf588c9253a83008`.
- WASM SHA-256 `ecb167f943fb30997eff752d97341225f11021fab396c96bdcd51f9f1a1932ef`
- Inventory SHA-256 `61d7d3a2661c575adf35e6e8a0525f403aad1cb4ba601d472ba4ec0c3fb6de10`
- Draft review SHA-256 `84f7cead549b9c68df08b3df30b67baa0ab0f6942ff76e572c1ea82d7b932c42`

| File | GitHub asset ID | Bytes | SHA-256 |
|---|---:|---:|---|
| `1.root.json` | 913283494 | 2829 | `ff2ad26832da95a882287914348324686770e66d8058a53f84cd75306a332c58` |
| `1.snapshot.json` | 913283584 | 467 | `48fc3f28411f88819e6121e147e2f8057b6e46f8a2b308de730412f8350c535a` |
| `1.targets.json` | 913283664 | 807 | `d92c0a03593959709dbcb7cfa93b683fc3d1c1d024edfa6293943933f439c25b` |
| `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645.talos-language-python-0.3.0-portable.tbnd` | 913283732 | 430942 | `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` |
| `timestamp.json` | 913283969 | 469 | `6e3c6fb8784b7aff6fd9aba3de19cbd171ea145f3f8d8735d69728a71cc9bed6` |

## Verification and scope

The maintainer approved both exact drafts after readback. Each protected job used the confirmed main commit and required its own environment approval. GitHub reported immutable prereleases. The operator verified each tag and its five subjects with `gh release verify` and each downloaded file with `gh release verify-asset`. A transient verifier initialization error during a repeated Rust check cleared with an isolated cache. The draft, public API and anonymous tag URL downloads matched the signed source files.

The [pinned Test Kit](../../.github/testkit-release.json) passed `validate`, `test` and `verify` on both restored public targets offline. [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) on Linux x86_64 installed each package from GitHub after a separate review with an empty PATH. The stored bytes matched each target. The CLI rejected the other language’s pin and an incorrect approval offline. Both installation orders passed and publisher status remained `no_record`.

With separate session approvals the [loopback model fixture](../../scripts/check_language_sessions.py) exercised `--print` with both public packages, in both argument orders. Traces showed eight guest symbol queries in total. Go stayed built in. Four controls without selections made no guest calls. The host needed the OS certificate store for model startup. The language guests require no Python interpreter.

The initial [five-platform CI exercise](../language-ci.md#check-the-same-downloads-on-four-more-runners) used disposable signing roots. The subsequent [public run on 2026-12-21](../tasks/language-extraction.md#public-installation-on-2026-12-21) installed these exact previews and checked explicit and saved choices with all five published CLIs. A separate Linux x86_64 check covered the TUI, print, piped input, inline and RPC. Stable publisher trust, independent recovery, regional measurements, interactive checks on the other targets and rollback to a real predecessor remain open. See [#80](../tasks/github-releases.md#preview-acceptance-on-2026-12-21) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).
