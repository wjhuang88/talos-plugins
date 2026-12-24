# Talos Computer 0.1.0 developer preview

[Receiving #10](https://github.com/wjhuang88/talos-plugins/issues/10) and [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) cover the [approved scope](../tasks/computer-extraction.md#linux-preview-assignment). The maintainer approved one GitHub immutable prerelease after exact artifact acceptance. Use [the versioned release](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0). Verify the GitHub attestation before using the native helper. This direct preview has no independent Talos signature.

## Build evidence

The clean [source checkout](https://github.com/wjhuang88/talos-plugins/tree/ccd4dd65b4dd994bee49cf9124edcb7622865f1d) passed [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51300927830) and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51300927774) CI. For a current Linux target, use the [musl preview](computer-0.1.0-linux-musl.md). To reproduce this historical GNU build, follow the [original instructions](https://github.com/wjhuang88/talos-plugins/blob/ccd4dd65b4dd994bee49cf9124edcb7622865f1d/computer/README.md#use-a-local-linux-session) with Rust 1.99.0. The sole target is x86_64-unknown-linux-gnu with AT-SPI. The executable needs libgcc_s.so.1 and references GLIBC_2.39. The locked Linux graph has 45 runtime dependencies excluding procedural macros. Both unresolved historical MIT notices concern macOS only.

| Artifact | SHA-256 |
|---|---|
| talos-computer-0.1.0-x86_64-unknown-linux-gnu.tbnd | `398a8cf50d447df3942d0489f644a71a9d92b066f18bcfc9ddc8b2472b7fb687` |
| Embedded helper | `142795fe793318947b7cbc4d55165e6eca6d7c720615348f034e638102203483` |
| SHA256SUMS | `7ab2d9f0268d70a542d262f24696763c8e43dd6a854387068a0916a894ea0261` |
| provenance.json | `dc4b0252dc77781a71d6b7b03ad0c29f133e5a5894bce5dee237a750797c303d` |

The 1,423,576-byte TBND reproduced the [qualified package](../tasks/computer-extraction.md#linux-session-acceptance-on-2026-12-23). A fresh offline Cargo install of [Talos](https://github.com/wjhuang88/talos/commit/0d67b7ae99e1594670087718ac096201abc9e12f) and the [candidate Test Kit](https://github.com/wjhuang88/talos/actions/runs/51268483696) agreed byte for byte on static inspection, including ABI 1, license and notices. The published Talos v0.12.0-preview.4 CLI lacks the session command.

All seven [isolated checks](../../computer/README.md#qualify-a-disposable-desktop) passed again on Arch Linux 7.3.9, glibc 2.44, GTK 4.24.2 and AT-SPI 2.62.2. Only a disposable Xvfb desktop and local provider were used. Explicit approvals, denial, Rust embedding, independent readback, interruption without replay, cancellation and cleanup passed. A fresh directory copy passed inspection. Removing it prevented loading and restoring it reproduced the original report.

## Publication and withdrawal

The [restricted job](https://github.com/wjhuang88/talos-plugins/blob/ae2556cb6fe4c4f4b014974643efd498e62c186a/.github/workflows/publish-computer.yml) accepts only the reviewed draft, source and three files on a maintainer dispatch from protected main. Before dispatch confirm immutable releases are enabled. Compare the public tag with the source, run `gh release verify bundle-talos-computer-v0.1.0` and verify downloaded assets with `gh release verify-asset`. Preserve the immutable tag. If withdrawn, stop recommending the file, close sessions, independently reconcile pending writes and remove local copies. There is no older release. Publish corrections under a new version.

## Public verification on 2026-12-23

[Publisher #155](https://github.com/wjhuang88/talos-plugins/pull/155) merged at `ae2556cb6fe4c4f4b014974643efd498e62c186a`. The [restricted run](https://github.com/wjhuang88/talos-plugins/actions/runs/51335998862) published GitHub release 494490080 at 12:48:05 UTC. GitHub reported an immutable prerelease. Tag `bundle-talos-computer-v0.1.0` points to the source above. All three anonymous downloads matched the reviewed local files byte for byte. Both `gh release verify` and `gh release verify-asset` succeeded for the release and all three files. The [public TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0/talos-computer-0.1.0-x86_64-unknown-linux-gnu.tbnd) passed the same installed CLI inspection and all seven isolated interaction groups again.
