# 004 One portable TBND per language

Status: Accepted in [#36](https://github.com/wjhuang88/talos-plugins/pull/36) under [#4](https://github.com/wjhuang88/talos-plugins/issues/4). Implementation still requires independent security and API review and a separate maintainer decision.

## Decision

A user requesting Rust should be able to leave Python uninstalled. Replace only the combined distribution unit in [decision 003](003-tbnd.md) for future official language candidates. Keep the exact [TBND profile](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md), [per-ID trust rules](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/117-signed-offline-bundle-installation.md) and [disposable signing boundary](002-ephemeral-signing.md). A TBND file can contain one component. The host retains its multi-component tests for independent authors.

| Language | Bundle ID and sole component ID | Capability | Target |
|---|---|---|---|
| Rust | `talos-language-rust` | `language.rust` | `portable` |
| Python | `talos-language-python` | `language.python` | `portable` |

Each file includes the ABI 2 WASM module for that language, the license and third-party notices. Keep the exact module from its own locked build. Compare the module digest and declared language against the independent build output before signing. A binary with valid WASM structure alone cannot establish its language. Verify actual language behavior with the pinned Kit and language fixtures. Keep development directories separate.

Build both packages in one CI run if convenient. Each has its own version, filename, signed repository, four disposable role keys, independently checked initial root, retained eligible target and artifact download. The metadata for one ID may never select the other ID. Preserve `metadata/` and `targets/` below each ID. Offer one CI download per signed ID so users need no combined artifact. Use 0.3.0 and synthetic 0.3.1 for the first rehearsal. This implies no release, tag or version lockstep for future updates.

The two packages may repeat notices and common compressed content. Accept the measured cost for users installing both in exchange for individual downloads, smaller one-language updates and independent rollback. Record both file lengths and complete cold-install bytes. Preserve previous combined candidate receipts and private installations. Never infer split trust, approval or activation from the old ID. Stop on failure and keep the prior candidate available for diagnosis. Do not distribute a second combined default, rewrite old versions or add another file format.

## Handoff

The [language task](../tasks/language-extraction.md) owns producer changes, independent CI and documentation. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns endpoint policy, trust verification, user consent, local selection and discovery. [Talos #616](https://github.com/wjhuang88/talos/issues/616) owns language routing. Require both installed providers to work in one authorized session before final cutover. Neither package belongs to the first-run starter set. Production signing, public releases and regional delivery qualification remain separate.
