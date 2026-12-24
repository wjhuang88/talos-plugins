# Talos Computer 0.1.0 for Linux musl

The maintainer authorized a supplemental immutable GitHub developer prerelease under [#10 and #157](../tasks/computer-extraction.md#match-the-talos-release-targets). [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) owns host permissions and acceptance. The installed host requires package version 0.1.0. Use the separate tag `bundle-talos-computer-v0.1.0-linux-musl`. Preserve the [earlier GNU release](computer-0.1.0.md). This approval excludes stable distribution, a separate Talos signing repository and all other targets.

## Exact candidates

[Source ae68a51](https://github.com/wjhuang88/talos-plugins/commit/ae68a51c2d2ead362f6be0d9b8b3b11dab55cda1) passed [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51477218493) and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51477218484) CI on main. [Both native jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/51477243752) built with locked Rust 1.99.0 and the corresponding static musl target on a matching CPU. Each installed both CLI and Kit from [Talos 78570d5a](https://github.com/wjhuang88/talos/commit/78570d5ab2eaf43a8aa6bd1b89d310fd1cdae35e). Follow the [versioned reproduction steps](https://github.com/wjhuang88/talos-plugins/blob/ae68a51c2d2ead362f6be0d9b8b3b11dab55cda1/computer/README.md#qualify-the-two-linux-release-targets). The native dependency inventory has 45 normal Linux crates excluding procedural macros. The notices cover those crates, musl and LLVM runtime terms. The historical unresolved sources affect only the earlier Mac graph.

| Asset | Bytes | SHA-256 |
|---|---:|---|
| [talos-computer-0.1.0-aarch64-unknown-linux-musl.tbnd](https://github.com/wjhuang88/talos-plugins/actions/runs/51477243752/job/159080847488) | 1,426,755 | `df370273d25a224475efe922c54a0c6be764c829284e871ee2a38a5d4f01a943` |
| ARM64 helper | 4,818,480 | `8228ce3612cd6aa6bb65d1c12f3ff9b49e8d4d1b02d7162d08cc122eef229eba` |
| [talos-computer-0.1.0-x86_64-unknown-linux-musl.tbnd](https://github.com/wjhuang88/talos-plugins/actions/runs/51477243752/job/159080847911) | 1,437,663 | `e4d28c5166ae1f2d69b3524f372c0b010b2e53fe54726f654a4d8ca56fe59a10` |
| x86_64 helper | 4,832,384 | `199d7e4f151b0603a94936b97d1eba9946963d2b94838968617b59ba78a1df7d` |
| SHA256SUMS | 237 | `fa2ed22db33bd31dc9bb8b3f60374c7271b8096f366565282bb03a4d7fa1b482` |
| provenance.json | 6,380 | `02822bbd48199d36a2a8ffda591e38aeadea368e189f2bc815bfb9be5f4261f1` |

Each runner used Linux 7.0.0-1020-azure and a non-root Debian 13 Xvfb desktop with GTK 4.18.6, AT-SPI 2.56.2 and no external network. The fixture used its own session bus and GTK application. All seven groups passed on each exact TBND with independent readback, five total effects, fresh approvals, denial, cancellation, control movement, window destruction, lost acknowledgement, recovery without replay and cleanup. Each host verified fresh inspection, removal and restoration. This evidence covers the disposable GTK environment. It does not establish broader desktop coverage.

Before staging, both artifact archives matched the digest from Actions. The two receipts matched their job logs, source, lockfile, CPU, desktop and seven ordered results. A second installed CLI and Kit independently reported the same package, component, license and notice digests. The extracted static ELF machine and dependencies matched each target. A clean local x86_64 build reproduced the exact package and all seven groups. No downloaded program ran during these comparisons.

## Publication and recovery

Draft 495465838 holds only the four reviewed files. All four downloads matched the staging bytes. The one-shot [publisher](../../.github/workflows/publish-computer-musl.yml) accepts only a first maintainer dispatch from protected main. Reconfirm immutable releases are enabled before dispatch. It verifies the source runs, both native jobs, draft, metadata, file IDs, lengths, digests, full downloads, unchanged main and unused tag before sending one publication request. A lost response requires inspecting the release before any further action.

Verify the published tag against the source, the immutable attestation with `gh release verify`, each file with `gh release verify-asset`, the full TBND SHA-256 and both inspection reports. If withdrawn, close sessions, inspect and reconcile pending writes, stop referencing the affected release and remove local copies. No previous musl release exists. Preserve immutable history and publish corrections separately.
