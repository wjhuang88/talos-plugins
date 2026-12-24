# Talos Computer 0.1.0 for Linux musl

The maintainer authorized a supplemental immutable GitHub developer prerelease under [#10 and #157](../tasks/computer-extraction.md#match-the-talos-release-targets). [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) owns host permissions and acceptance. The installed host requires package version 0.1.0. Use the [published release](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-linux-musl) under tag `bundle-talos-computer-v0.1.0-linux-musl`. Preserve the [earlier GNU release](computer-0.1.0.md). This approval excludes stable distribution, a separate Talos signing repository and all other targets.

## Qualified packages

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

The [one-shot publisher](https://github.com/wjhuang88/talos-plugins/blob/2f7f84ba86d732f70444fcc733af674a4f74a77a/.github/workflows/publish-computer-musl.yml) from [#160](https://github.com/wjhuang88/talos-plugins/pull/160) accepted one maintainer dispatch from protected main after independent review. All four draft downloads matched staging. The maintainer confirmed immutability was enabled. The job verified the source runs, both native jobs, draft, metadata, file IDs, lengths, digests, full downloads, unchanged main and unused tag before sending one publication request. Retire the completed job and keep the versioned workflow for audit.

Verify the published tag against the source, the immutable attestation with `gh release verify`, each file with `gh release verify-asset`, the full TBND SHA-256 and both inspection reports. If withdrawn, close sessions, inspect and reconcile pending writes, stop referencing the affected release and remove local copies. No previous musl release exists. Preserve immutable history and publish corrections separately.

## Public verification on 2026-12-24

[Run 51482780926](https://github.com/wjhuang88/talos-plugins/actions/runs/51482780926) published immutable prerelease 495465838 at 01:29:17 UTC. GitHub resolved the tag to `ae68a51c2d2ead362f6be0d9b8b3b11dab55cda1`. The [ARM64 TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-linux-musl/talos-computer-0.1.0-aarch64-unknown-linux-musl.tbnd), [x86_64 TBND](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-linux-musl/talos-computer-0.1.0-x86_64-unknown-linux-musl.tbnd), [checksums](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-linux-musl/SHA256SUMS) and [provenance](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-computer-v0.1.0-linux-musl/provenance.json) downloaded anonymously and matched their reviewed bytes. Release and asset attestation verification succeeded. Both files passed independent static CLI and Kit checks and payload comparison again. The public x86_64 file reproduced the local build and passed all seven isolated groups again. The public ARM64 bytes match the file tested in the native ARM64 job.

For [on-demand downloads in chat](../../computer/README.md#request-the-linux-preview-in-chat), use a Talos build containing [#1498](https://github.com/wjhuang88/talos/pull/1498). The Talos v0.12.0-preview.4 CLI lacks the session command. The helper can replace the entire value of an editable control in the selected application. Review the [operator instructions](https://github.com/wjhuang88/talos/blob/e3a2384b7cf68796823d6f4ef83690efbea39b3d/docs/reference/COMPUTER.md#use-computer-in-chat) before granting access.

For independent verification, use a fresh directory and a recent GitHub CLI. Run `talos diagnostics computer` to identify the CLI target. The example assumes a native musl CLI. If the CLI runs under emulation, replace the `target` assignment with its exact musl target from diagnostics. Compare the inspection report and digest with the [qualified packages](#qualified-packages).

```sh
set -eu
repo=wjhuang88/talos-plugins
tag=bundle-talos-computer-v0.1.0-linux-musl
target="$(uname -m)-unknown-linux-musl"
file="talos-computer-0.1.0-$target.tbnd"
gh release download "$tag" -R "$repo" -p "$file" -p SHA256SUMS -p provenance.json
gh release verify "$tag" -R "$repo"
for asset in "$file" SHA256SUMS provenance.json
do
  gh release verify-asset "$tag" "$asset" -R "$repo"
done
sha256sum --check --ignore-missing SHA256SUMS
talos bundle inspect-native --target "$target" "$file"
```
