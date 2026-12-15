# Independent author delivery

Status: In Progress

[Claim #51](https://github.com/wjhuang88/talos-plugins/pull/51) assigns step 1 to maintainer @wjhuang88 and Codex / GPT-6 on 2026-12-15. The assignment and decision take effect together on main. The implementation PR has not started. Require independent security and API review and a separate maintainer merge decision. Release the archive assignment after the tested unsigned file, documentation and CI evidence reach main. Keep signing and final acceptance open.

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
