# 009 Disposable signatures for Computer test packages

Status: Accepted in [#85](https://github.com/wjhuang88/talos-plugins/pull/85) for [Computer #10](../tasks/computer-extraction.md#disposable-fixture-signing). [PR #87](../tasks/computer-extraction.md#signed-fixture-receipts-on-2026-12-18) delivered the rehearsal.

## Scope and ownership

The [three native builders](007-computer-fixture-package.md) already produce unsigned test packages. Talos can select an inactive package from [one signed index](https://github.com/wjhuang88/talos/blob/7b5bf2e8af9a7cc5ff2ad7f1341f56cbb1f0f1ed/docs/decisions/137-native-offline.md). The first [host rehearsal](https://github.com/wjhuang88/talos/blob/4b76b3281fa60db8ab00acfcee4f665ac9cc891e/docs/iterations/I388-native-offline.md) used temporary metadata outside this repository. Give this repository a reproducible way to build the public test inputs. Talos retains target selection, trust, consent, installation, recovery and execution policy.

Use one repository for the three supported fixture targets. A separate test root per runner would force the operator to choose the platform first. Reuse [disposable signing](002-ephemeral-signing.md) and the current [TBND format](003-tbnd.md). Keep the original unsigned output available for comparison. Exclude production signatures, release tags and GitHub Release uploads.

## Inputs and output

1. Accept only the three [decision 007](007-computer-fixture-package.md#identity-and-contents) targets at one source commit. Preserve each runner's locked tests of its locally built simulated helper. Bind its target, tested helper digest and archive digest to that run. In the read-only workflow consume only artifacts produced by the same run at the checked-out commit. Reject missing, additional, mixed, duplicate, changed, linked, oversized and non-regular inputs. Never run an artifact from another job.
2. Check the original `talos-computer-fixture` version `0.1.0` byte for byte, including the target, schema 4 manifest, bounded executable, license and reviewed notices. Use the identical tested helper and assets for a synthetic `0.1.1` upgrade on each target. Keep both versions test-only. Sign only after all three target pairs pass. Refuse arbitrary IDs, versions, capability names, commands or signing keys.
3. Use the existing Rust package tool and four independent, freshly generated Ed25519 role keys. Retain the public TUF envelopes, threshold one per role, consistent snapshots and seven-day test expiry. Use custom schema 2 with the exact triple and version. Export four role files and six hash-prefixed targets in a fresh directory. Verify role links, signatures, target hashes, sizes and the complete file set before making the output available. Fail without replacing an existing output. Keep private keys out of files and logs.
4. Record the public root digest separately in the build log. It identifies the rehearsal. It conveys no production authority. Retain only short-lived public CI files. Preserve the language and independent author contracts. The Rust producer runs offline without a Talos checkout or desktop session. Python checks run only in development and CI. Talos gains no runtime dependency.

## Acceptance and recovery

Check all six files with a verified Talos build and the standalone candidate Test Kit using static inspection. Compare the base packages with the native runner outputs. In an isolated offline store use Talos on an available matching host to verify, preview, install inactive, upgrade and roll back. Confirm portable rejection, failure with a different pin and rejection of changed bytes. Record separately which platforms received static checks and which ran the host transaction. Keep installed files inert.

A shared GitHub identity requires independent technical and security review plus a separate maintainer decision. Withdraw a failed test set and regenerate all roles in a new directory. On regression restore the unsigned-only test workflow. Preserve both source producers, device qualification work, host protections and the final switch criteria.
