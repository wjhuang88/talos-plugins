# Independent author delivery

Status: Complete

Completion Commit: 76cbbf5686f0248250e9a09cf572272963656869

[Claim #51](https://github.com/wjhuang88/talos-plugins/pull/51) assigned unsigned packaging to maintainer @wjhuang88 and Codex / GPT-6 on 2026-12-15. The assignment and decision took effect at [bcc0170b](https://github.com/wjhuang88/talos-plugins/commit/bcc0170bbce5068cfdc4ff3b7fa7051f77f4e79d) after [review](https://github.com/wjhuang88/talos-plugins/pull/51#issuecomment-7708248992) and a [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/51#issuecomment-7720503568). The unsigned assignment ended with [archive acceptance](#archive-acceptance-on-2026-12-15). [Signing acceptance](#external-signing-acceptance-on-2026-12-15) releases the separate #60 assignment. [Published Kit acceptance](#published-kit-acceptance-on-2026-12-18) completes #50.

[Receiving #50](https://github.com/wjhuang88/talos-plugins/issues/50) follows [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). An author needs a portable TBND with their own ID, module and notices. Operators must be able to authenticate the author's repository with the author's own keys and no Talos account.

## Scope and sequence

The [packager](../../package/src/main.rs) at [dbe33b02](https://github.com/wjhuang88/talos-plugins/tree/dbe33b02f60d2d3ae308230dafa3764b41a6f615) accepts only Rust and Python. Its archive command assigns a project ID, version and notices. Its disposable signer loses the key history on exit. Preserve both command paths for [#4](language-extraction.md). The [author decision](../decisions/005-independent-author-archives.md) covers the first step only.

1. Build one portable, unsigned language file with `talos-plugin-package author-archive`. Use independently supplied ID, language, version, binary WASM, license and notice files. Verify the [plain-text example](../../examples/plain-text) and both real modules under separate test IDs. Document how to build and check the result outside this checkout. Treat the Kit and Talos as external consumers.
2. Review the [offline signing workflow](../proposals/independent-publishers.md) and establish a separate effective assignment before adding signing tools. Exercise first release, renewal, rotation, loss of quorum, withdrawal, stale copies, rollback, two unrelated publishers and a duplicate ID. Preserve the operator's trust history. Keep the public repository export separate from private key custody.
3. Before closing #50, qualify the clean author workflow with a released Kit pinned by version and binary digest. Record published compatibility, implementation commits, producer CI, reviews, input and output digests and host acceptance for the same files. Keep #50 open across candidate milestones.

At selection, no numbered iteration is Active, in Review, Planned or Blocked in this repository. [#4](language-extraction.md) retains the two official guests, packaging compatibility, CI and released Kit integration. [#26](signed-candidates.md) and [#31](tbnd.md) retain their completed rehearsals. [Browser](browser-extraction.md) and [Computer](computer-extraction.md) stay unclaimed. No other plugin PR was open. The host retains the file and trust contracts, publisher recognition, verification, installation, consent, activation and permissions. [Talos #1323](https://github.com/wjhuang88/talos/pull/1323) covers host removal. No author tool may require that branch or a sibling checkout.

## Archive acceptance

From a full clone, refresh main and run `python3 -B scripts/governance.py --base origin/main` and `python3 -B scripts/test_governance.py`. Verify the effective assignment before starting the implementation branch. Reproduce the two-language restriction and check the new command with failing tests first. Use the pinned toolchain, `cargo fmt --all -- --check`, `cargo test --locked --workspace`, `cargo clippy --locked --workspace --all-targets -- -D warnings` and the [README build](../../README.md#build-the-language-guests).

- Inspect the header, exact length, schema, entry order, digests and all three file contents with an independent decoder. Exercise identical inputs in different paths. Reject malformed identities, incompatible modules, invalid versions, unsafe file inputs, oversized or missing assets and existing destinations. Check that rejected calls leave the source and prior output unchanged.
- Exercise the documented commands from a fresh directory with the built tool and author inputs. Run the standalone Kit's `validate`, `test` and `verify` on the resulting TBND. Include a changed input and a damaged archive. Verify unchanged Rust and Python release candidates from the same build. Check uploaded CI inputs by digest. Keep the Kit release gate open when testing a candidate.
- Update the [README](../../README.md), example instructions, [CI handoff](../language-ci.md) and this record. Require independent security and API review, applicable checks and a separate maintainer decision on the exact implementation. No official trust, signature service, production keys, publication, activation or main repository source retirement.

## Unsigned archive candidate on 2026-12-15

The original command rejected the new arguments with exit 1. Both positive integration tests failed before implementation. The [walkthrough](../../examples/plain-text/README.md) now builds the example with the locked `wat` development dependency. In a new directory the Linux x86_64 binary produced `example-solo` 1.0.0 in 4,594 bytes with SHA-256 `2992bd609aca76356329a65319f9077aba7353b71269dc0a0132ca2ec2d9267f`. Inputs were the example module below, this repository's LICENSE and the walkthrough notice. The [candidate Kit](https://github.com/wjhuang88/talos/pull/1329#issuecomment-7719147874) passed `validate`, `test` and `verify`. The executable reports 0.11.7 with SHA-256 `5cf465d7c71ef9b6b7e4724610aacc5607dc9b00e29ff9b3209695eb9e350c23`. The existing v0.11.7 release has no Kit.

Another run without network or project checkouts used the built tool, Kit and explicit inputs. Three successful files at version 1.0.0 are listed below. Each passed all three commands. Truncating any file caused all three to return 1. Changing the notice produced a new digest. Each invalid module and overwrite attempt failed. The Rust and Python examples use this repository's actual guest inputs and notices for compatibility testing only.

| Test ID | Binary module SHA-256 | Unsigned TBND SHA-256 |
|---|---|---|
| example-example | `715304242308b344b1c33cc787e03f5261f3f843299f6fe99fc0060b8aac7358` | `46038657035726c72eb68abb481997108387998de8deb4195679f3811e3c26e0` |
| example-rust | `9ab01b7e0c55b2d53af7c905fbae5889d04882a4bc043344b78c62d5a52008ac` | `e218b2daaea88af6eb4b6060f60b3138835e1eb3181d135dcd5e8ee33fcbd5e8` |
| example-python | `ad9fea22d443b32494dcaab9ecdb15fa2295200378af6de481f002afefd73692` | `de976a54eede53a1cdbb1a1ab797a62442ba4c5fe364d02479f2c2db087ce019` |

Rust 1.99.0, Clang 23.1.7 and Python 3.14.10 passed the locked build, grammar tests, workspace tests, strict Clippy and archive regression checks. The official eight development files and four candidate target files matched a fresh isolated build from `0d3c3fb5`. Compare disposable roots separately. [Main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49442511800) at `bcc0170b` used a different compiler environment. All twenty downloaded files matched that run's own inventory. Keep the implementation's CI and review with its PR. Signing, published Kit verification, host acceptance and closure of #50 remain open.

## Feasibility on 2026-12-15

A disposable Linux x86_64 experiment used [plugin dbe33b02](https://github.com/wjhuang88/talos-plugins/tree/dbe33b02f60d2d3ae308230dafa3764b41a6f615) and [Talos candidate 3ae97406](https://github.com/wjhuang88/talos/tree/3ae9740669ddbe7e7f82c9a8f15f318378d043a2). Rust 1.99.0 and `wat` 1.259.0 compiled the example. A temporary Python 3.14 script used Zstandard 1.6.0 level 9 and disposable Ed25519 keys. The isolated run used the module, license, test notice, script and two executables without either source tree. The [downloaded Kit](https://github.com/wjhuang88/talos/pull/1323#issuecomment-7707013765) passed all three operations on each file.

| Test input or output | SHA-256 |
|---|---|
| Example WASM | `715304242308b344b1c33cc787e03f5261f3f843299f6fe99fc0060b8aac7358` |
| Linux x86_64 musl Kit | `5cf465d7c71ef9b6b7e4724610aacc5607dc9b00e29ff9b3209695eb9e350c23` |
| Linux host executable | `ed34f13212c33a1fca62a1746a7cd67330661517c92daac8f5ce57b4288a38c4` |
| example-solo 1.0.0, 4,610 bytes | `9abf69f2287d1d1715186e24978d659e9bbd7a4e7b32d1af99b1e57c08d6d1b8` |
| example-solo 1.0.1, 4,610 bytes | `6351b0fc1186973ab84862ee020de490d31a4d0d93cf3a2c6bb7e3eed2ad76ab` |

The host installed 1.0.0 inactive, accepted a renewal and a root change meeting both two-of-three thresholds, upgraded, rolled back and recorded an approved withdrawal. It refused an unrelated root for the same ID and bytes, insufficient targets or root signatures, expired metadata and stale mirrors. After test removal, the matching reinstall preserved the exclusion. Separate trials used [producer CI modules](https://github.com/wjhuang88/talos-plugins/actions/runs/49318593196) under two distinct IDs in both orders. Rotation and withdrawal left the other installation byte-identical. Discovery reported two verified entries and two missing official IDs.

These are interoperability observations. The fixtures do not deliver the Rust author tool, durable signing, a published Kit, online distribution or authorization to load an independent guest.

## Archive acceptance on 2026-12-15

[PR #58](https://github.com/wjhuang88/talos-plugins/pull/58) delivered the [author command](../../README.md#package-your-own-language) at [d1305719](https://github.com/wjhuang88/talos-plugins/commit/d1305719eec14b8ec609e074976cfd22d531e2dd). The [security and API review](https://github.com/wjhuang88/talos-plugins/pull/58#issuecomment-7721055735), [four CI checks](https://github.com/wjhuang88/talos-plugins/actions/runs/49446044967), [download evidence](https://github.com/wjhuang88/talos-plugins/pull/58#issuecomment-7721136249) and [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/58#issuecomment-7721386525) apply to `4b22b1b012d6ba774af67f723b1432c70e1296cc`. The resulting tree `e0e61fd52a74b1a85f246a697624d60081c4395b` matched the reviewed tree. A fresh Linux x86_64 clone with cached dependencies and no network access passed the [build instructions](../../README.md#build-the-language-guests) and [example](../../examples/plain-text/README.md) without a Talos checkout.

[Main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49448627846) passed four checks. [The receipt](https://github.com/wjhuang88/talos-plugins/issues/50#issuecomment-7721517715) identifies all three downloads. All twenty files matched the build sizes and digests. The eight development files and four targets matched the PR. Both disposable root pins changed. The external candidate Kit passed the single-language and joint checks on 19 inputs.

With the two CI modules and the example, the clean-clone executable reproduced the three [PR output digests](https://github.com/wjhuang88/talos-plugins/pull/58#issuecomment-7721136249). Each unsigned file passed all three Kit commands. Each command rejected the corresponding truncated file. Notice changes altered the output digests. Invalid modules and attempts to overwrite an output failed. The Rust and Python CI inputs differ from the local builds in the [earlier table](#unsigned-archive-candidate-on-2026-12-15). Use the digest for the actual bytes being qualified.

Repeat the [walkthrough](../../examples/plain-text/README.md) with the pinned Kit from the candidate record above, or record the version and verified digest of a new Kit separately. The current v0.11.7 release lacks this tool. The next step needs independent signing, public export and host acceptance. Keep publication, production trust and activation separate.

## External signing assignment

[PR #59](https://github.com/wjhuang88/talos-plugins/pull/59) released the unsigned packaging assignment at [5bead2ad](https://github.com/wjhuang88/talos-plugins/commit/5bead2ad7a7c29714214a6f0c941a697c2f5a0f0). [Claim #60](https://github.com/wjhuang88/talos-plugins/pull/60) assigns external signing and verified offline export to maintainer @wjhuang88 and Codex / GPT-6 on 2026-12-15. This assignment and [decision 006](../decisions/006-external-author-signing.md) take effect only on merge to main. The assignment ends with reviewed implementation and recorded candidate acceptance. Keep [#50](https://github.com/wjhuang88/talos-plugins/issues/50) open for published qualification.

At selection on 2026-12-15 there are no numbered iterations in Active, Review, Planned or Blocked status. Preserve [#4](language-extraction.md) and open PRs #52 through #56 for official language checks, release recovery, Kit consumption and macOS. [#26](signed-candidates.md) and [#31](tbnd.md) remain complete. [Browser #9](browser-extraction.md) and [Computer #10](computer-extraction.md) remain unclaimed. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns operator authentication, consent, installation, lifecycle and any later activation.

Deliver a Rust command in the existing packager that prepares deterministic role bodies for external signing and verifies detached signatures before exporting a new offline repository. Support one independent portable language ID across initial publication, renewal, consecutive root rotation, upgrade, withdrawal and recovery. Preserve the unsigned command and both official producers. Use the public contracts pinned by decision 006. Neither a Talos checkout nor a signing service may be required. Keep private key handling outside the packager. Use only disposable test keys for acceptance.

### Verification and handoff

1. Verify the effective claim on main, then follow the [archive checks](#archive-acceptance) with the pinned Rust toolchain. Start by demonstrating that the existing command cannot prepare a signing request. Add failing tests before implementation. Update the [README](../../README.md#package-your-own-language), [example](../../examples/plain-text/README.md), author instructions and CI handoff. Cover public input formats, exact signer bytes, renewal, backup, independent distribution of the initial root digest and recovery.
2. Independently reproduce the canonical bodies and check every signature, role link, initial pin, target identity and digest. Exercise missing and duplicate signers, an unrelated key, wrong role, changed files between passes, stale signatures, both rotation thresholds, lost quorum, expiry, invalid predecessor, version reuse after withdrawal, input limits and interrupted output. Require failures to preserve prior files. Check that only approved public bytes enter the repository.
3. In a fresh checkout, reproduce the official CI downloads and verify the author files with the standalone Kit. In isolated directories without a network or source tree, operate on those same bytes with a separately built host. Exercise two independent publishers in both orders, conflicts over one ID, renewal, consecutive rotation from the initial pin, upgrade, explicit rollback, withdrawal, stale mirrors and recovery. Check that the other publisher and operator trust remain intact. Record the source commits, locked tools, artifact hashes, checks and host results.
4. Require independent security and API review, CI and a separate maintainer decision on each candidate. On regression suspend export, retain the last verified state and public files, and repeat the failing check before resuming. Leave the released Kit, official signing, online hosting and cutover to their respective gates.

Before implementation the [isolated host rehearsal](https://github.com/wjhuang88/talos-plugins/issues/50#issuecomment-7721968556) used the merged author command and an external test fixture. It confirmed that the host can consume an independently signed repository. The rehearsal left the command and published qualification open.

## External signing candidate on 2026-12-15

The signing assignment took effect at [ae48f893](https://github.com/wjhuang88/talos-plugins/commit/ae48f8931d5fbd028261ef6956ea96873b32cfd7) after [independent review](https://github.com/wjhuang88/talos-plugins/pull/60#issuecomment-7722488177), a [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/60#issuecomment-7723012461) and merge of #60. [Main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49460297831) passed four checks. The download contained twenty verified files. The Linux Rust and Python WASM inputs had SHA-256 `9fc56d315df56ca4a26eddce40ed24ad97cfc559ef656d70070c95ba26531fd5` and `ecb167f943fb30997eff752d97341225f11021fab396c96bdcd51f9f1a1932ef` respectively. The first three signing tests failed on that baseline with the command usage message.

Use [the offline procedure](../author-signing.md) and `cargo test --locked -p talos-plugin-package --test author_sign`. The packager now uses the workspace's locked Serde for the public plan and private state. No new registry package, guest dependency, hosted service or host source dependency. The native packaging tool alone processes these author records.

An isolated Linux x86_64 rehearsal used the compiled example from the earlier table and the two #60 CI modules. It used the [candidate Kit](#unsigned-archive-candidate-on-2026-12-15) and a separately built Talos executable from [25dc0907](https://github.com/wjhuang88/talos/tree/25dc0907705b7d95a06dc37c98e1063d97386c21) with SHA-256 `5bc682b637e0e8cabaecfaf4a996e0847215da3e6e1c42f4f46e534ffd328038`. All six test files passed `validate`, `test` and `verify`. The real modules used the plugin license and notices. The example used its walkthrough notice. The following digests identify the TBND files themselves.

| Test ID | SHA-256 of 1.0.0 | SHA-256 of 1.0.1 |
|---|---|---|
| example-example | `46038657035726c72eb68abb481997108387998de8deb4195679f3811e3c26e0` | `02936604491e763c1d1401b61ee6fec7365a60f82a74d89bbbbfc54803018d14` |
| example-rust | `bf2aa378fead8201b54255a6a2a1dadb16df4f810da1e35e1195c582229aeb07` | `078420158a4d9138497634c09fbd32b926f156f3dd6a40b22908e995bf550add` |
| example-python | `b4e113068ea661b836c37f0933e4c03bfdb65313635cb0d24a7a2588275bdecd` | `47669d24525aa522e41b861f72a823b705db1fdd208bf28fc9640f30dcf42bc2` |

With networking and both checkouts absent, an independent Python driver reconstructed each body, used ephemeral Ed25519 signers and checked each signature, complete envelope, role link, initial pin, public inventory and state digest against 33 exports from the Rust command. For each of the three guests, the same ID under another root failed after installation. Renewal excluded an older mirror. Both fresh and continuing operators used the initial pin through two consecutive root changes. Upgrade, authorized rollback, withdrawal of the last eligible version, uninstall and matching reinstall retained the expected trust and exclusions. Installing the two real guests in either order under independent IDs and rotating and withdrawing one left the other publisher's files unchanged.

In a separate run an interrupted write exposed no export and preserved prior files. With both old and new two-of-three root quorums the author reached root 33 and refused root 34. Renewing at root 33 worked with a new operator starting from root 1. Synthetic author states exercised metadata version exhaustion and the limit of 4,096 release identities. These producer limits keep the history bounded and preserve the host's bootstrap window.

An independent review found that the [signed store](https://github.com/wjhuang88/talos/blob/507ae02e617cf272a2abf61f50ad32f2ffe9145a/crates/talos-plugin/src/signed/mod.rs#L321) reserves `com0` and `lpt0` in addition to the archive rules. A fully signed empty target set reproduced the mismatch without relying on a filename. The shared author identity check now rejects both IDs during packaging, request and export. The regression test checks an accepted control and verifies that rejection leaves no output.

Keep the assignment open through exact implementation review, producer CI, a clean clone, download verification, independent host checks and a separate maintainer decision. Retain #50 for the released Kit even after candidate acceptance. No new trust is installed on a user's machine.

## External signing acceptance on 2026-12-15

[PR #61](https://github.com/wjhuang88/talos-plugins/pull/61) delivered `author-request` and `author-export` at [76cbbf56](https://github.com/wjhuang88/talos-plugins/commit/76cbbf5686f0248250e9a09cf572272963656869). The [security and API review](https://github.com/wjhuang88/talos-plugins/pull/61#issuecomment-7724069087), [four CI jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/49466902595), [download checks](https://github.com/wjhuang88/talos-plugins/pull/61#issuecomment-7724208076) and [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/61#issuecomment-7724708728) cover `1fb0d57ffde381e74fe76979a4fa598c5f553873`. The merged tree matched the reviewed tree.

All four [main checks](https://github.com/wjhuang88/talos-plugins/actions/runs/49471645115) passed. The [receipt](https://github.com/wjhuang88/talos-plugins/issues/50#issuecomment-7725226290) identifies the three archives and build record. All 20 files matched. The eight development files and four targets matched the PR. Each disposable root matched its own signing step. The Linux x86_64 candidate Kit passed the single-language and combined checks on 19 inputs.

Repeat the [offline procedure](../author-signing.md) with the [inputs and host above](#external-signing-candidate-on-2026-12-15). With the two main CI guests and the example, all six TBND digests matched the table and all 33 exports matched an independent reconstruction. The host verified both installation orders, two consecutive rotations from the initial pin, renewal, upgrade, rollback, withdrawal and reinstall. A conflicting publisher and stale copies were refused. Only disposable keys and isolated stores were used.

Release the #60 assignment here. Keep #50 open. The next maintainer must establish a new assignment, pin a released Kit by version and digest, then repeat the author and installed-host checks from a clean checkout. Preserve the public files and last verified state if verification fails. No release, production trust or guest activation follows from these candidate checks.

## Published Kit assignment on 2026-12-18

[Claim #100](https://github.com/wjhuang88/talos-plugins/pull/100) assigns the remaining offline qualification under [#50](https://github.com/wjhuang88/talos-plugins/issues/50) to wjhuang88 / Codex when it reaches main. [#58](https://github.com/wjhuang88/talos-plugins/pull/58) and [#61](https://github.com/wjhuang88/talos-plugins/pull/61) supply the author commands. [Decision 006](../decisions/006-external-author-signing.md) keeps keys with independent signers. The [released Linux Kit](../../.github/testkit-release.json) at Talos [v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) now provides the missing public consumer. Keep the [host boundary](https://github.com/wjhuang88/talos/issues/1189) and the official producer under [#4](language-extraction.md).

1. Verify this assignment on main and build the locked packager and [plain-text example](../../examples/plain-text/README.md) from a clean clone with no Talos checkout. Verify the published record, tag and executable digest. Use both downloaded language modules with separate example IDs. Check reproducibility, attribution, negative inputs and all three portable Kit commands in an isolated author directory.
2. Follow the [signing procedure](../author-signing.md) with disposable keys. Compare exported bytes with independent reconstruction. Hand the same repositories to the published CLI in isolated stores. Exercise two unrelated authors in both orders, a duplicate ID, missing quorums, expiration and renewal, two successive rotations, upgrade, rollback, withdrawal, stale copies and reinstall. Check that failures preserve the last authenticated history and unrelated publisher.
3. Record commands, source revisions, input and output digests, CI, Kit compatibility, review and host results here. Refresh the [CI guide](../language-ci.md), task index and migration register. Close this assignment only after independent review, maintainer approval and passing checks, citing already merged evidence. On failure retain the previous verified export and keep #50 open. Changes to author commands require a separate scope review.

This qualification covers the offline author workflow only. Delivery services, production credentials, official releases, user stores, automatic activation and device access stay outside #50.

## Published Kit acceptance on 2026-12-18

[Claim #100](https://github.com/wjhuang88/talos-plugins/pull/100) took effect at [75defc7c](https://github.com/wjhuang88/talos-plugins/commit/75defc7c5b8b91d8e51577a5600bd1fdf43afe3f) after independent review and maintainer approval. The [unsigned packager](#archive-acceptance-on-2026-12-15) and [signing commands](#external-signing-acceptance-on-2026-12-15) now have a public consumer. The PR and merge trees matched. All five checks passed on both commits. Each run supplied twenty verified files across three downloads.

| Language workflow | SHA-256 of the build record with LF endings |
|---|---|
| [PR d112c33e](https://github.com/wjhuang88/talos-plugins/actions/runs/50280297390) | `c9bb70cd00aedfd79b1bde4c4026efefda945dac4608957f46e9de20604533ee` |
| [Main 75defc7c](https://github.com/wjhuang88/talos-plugins/actions/runs/50280912506) | `ec426f5f0ac5a271ef5ae108edfeef3033dd7fae2f3b690164893ea0af3be512` |

### Reproduce the author checks

1. Start from a clean clone of the plugin merge above. With cached dependencies, Rust 1.99.0 and `Cargo.lock` SHA-256 `1d28e47dd8bea89182a617f223c4c972af4751d0eccbb8c66c7232e3c95076b2`, format, `cargo test --locked --offline --workspace` (36 tests) and strict Clippy passed. Use the [plain-text walkthrough](../../examples/plain-text/README.md) and copy the packager immediately after the package build. The Linux x86_64 copy had SHA-256 `d786fa910527250cc5d3f0360e836dc0abc8b163b38ecb139b3be466af8403c9`.
2. Check [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) against commit `bd9248f79a5dab4fd004543553781aefd23b33de`. The [Linux x86_64 musl record](../../.github/testkit-release.json) matched SHA-256 `0ffdd42c0cc38899287f86c259def2794d9a6e8947e31d3d01527500b1ff344b`. Its Kit matched `005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f`. It supports directory and TBND schema 1, portable manifest 3 and language ABI 1 and 2.
3. Run `author-archive` and the three Kit commands with only author inputs and the tools in the working environment. Both batches reproduced all six [TBND digests](#external-signing-candidate-on-2026-12-15) and the same Rust and Python module digests listed there. The compiled example module matched `715304242308b344b1c33cc787e03f5261f3f843299f6fe99fc0060b8aac7358`. The separate walkthrough ID `example-solo` at 1.0.0 produced `2992bd609aca76356329a65319f9077aba7353b71269dc0a0132ca2ec2d9267f`. Each archive reproduced in a new directory. Notice changes altered its digest. Overwrites and invalid modules failed. Each Kit command rejected each truncated archive. The isolated author check had no checkout, Talos executable, user configuration or network.

### Publisher and operator checks

Follow the [signing procedure](../author-signing.md) with disposable Ed25519 signers. For each batch, 33 exports matched independent reconstruction of the requests, signatures, metadata, repository inventory and private state. The [published CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) for Linux x86_64 musl matched SHA-256 `cf3f43247927003433ae56a7e833f5a215ca8c90757b13b73321c360759a5a5c`. In isolated offline stores it verified and installed the same bytes. Follow the [operator steps](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/docs/reference/OFFLINE-BUNDLES.md#independent-publishers) with the original pin and separate approval for each change.

- Each ID rejected another publisher after installation. Renewal rejected stale copies. Fresh and existing operators followed two consecutive rotations from the original pin. Upgrade, explicit rollback, withdrawal, uninstall and reinstall preserved trust and the removal choice. Installing two unrelated authors in either order and rotating or withdrawing one left the other's files intact.
- With the example, losing either root quorum or the targets quorum prevented export. The CLI refused both incomplete root changes. A correctly signed expired timestamp failed verification. Installation returned a blocked preview and failed on approval without changing the store. A current timestamp passed. Restoring the signatures allowed the upgrade. Interrupted export preserved the inputs. A new operator followed all 32 root changes and the publisher refused root 34.

Close the offline author assignment with these results. Independent publishers retain custody of their own keys. Keep official delivery under [#80](github-releases.md), other channels under [#81](distribution-followup.md), and host trust and execution under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).
