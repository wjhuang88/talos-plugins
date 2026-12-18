# 010 Computer test packages for the Talos preview

Status: Effective on the reviewed merge of [#94](https://github.com/wjhuang88/talos-plugins/pull/94) under [Computer #10](../tasks/computer-extraction.md#matching-the-published-cli-targets).

## Target selection

The [Talos builds](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/.github/workflows/release.yml) select an archive by the exact [host target](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/crates/talos-plugin/src/signed/target.rs). Reusing a GNU binary under a musl name would misrepresent its ABI. Preserve the three [original builds](007-computer-fixture-package.md) and extend the simulated fixture set to six.

| Target | Runner requirement |
|---|---|
| `x86_64-unknown-linux-gnu` | Linux x86_64 GNU |
| `x86_64-unknown-linux-musl` | Linux x86_64, explicit musl build |
| `aarch64-unknown-linux-musl` | Linux arm64, explicit musl build |
| `x86_64-pc-windows-msvc` | Windows x86_64 MSVC |
| `aarch64-apple-darwin` | Apple silicon |
| `x86_64-apple-darwin` | Intel Mac |

Use [hosted runners](https://github.com/actions/runner-images#available-images) of the correct CPU and OS. A Linux GNU compiler host can build and run the matching static musl fixture. Require the requested Rust target, verify the local release executable against the v1 request and result and compare its normal dependency inventory with the notices. Keep packaging and signing independent of a Talos checkout. Retain all existing platform checks.

## Compatibility and verification

Extend [decision 009](009-computer-fixture-signing.md) to six ordered records per commit, run and attempt, one per target in the order above. Reject partial batches, duplicate records, mixed builds and modified inputs. Use distinct CI outputs even when two jobs share a runner OS. Bind the tested executable and exact archive to each record and retain bounded reads. The test signing command now requires all six inputs. Keep old runs readable with their original producer. The signed repository contains twelve targets, the tested 0.1.0 archives and synthetic 0.1.1 upgrades. TBND v1, native schema 4, host policy and the disposable four roles remain unchanged.

Check every target with the published [Linux Kit](../../.github/testkit-release.json) and Talos. Compare original bytes, target, ABI, entry and asset digests. Verify wrong targets fail. Test inactive install, upgrade and rollback on available matching hosts. Only execute the runner's own local fixture before packaging. Keep downloaded archives inert and device qualification separate.

Require independent technical, security and API review and the maintainer's merge decision. On failure discard the test set, restore the prior three-target producer and repeat its checks on a fresh run. Retain both source trees and the original receipts. No production keys, releases, desktop access or process supervision are in scope.
