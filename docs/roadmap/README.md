# Roadmap

Owner: wjhuang88

## After the producer transfer

[Talos #1189](https://github.com/wjhuang88/talos/issues/1189) closed after the
language and Computer producers moved here. This repository develops the
executors, language guests, qualification tools and packages. Talos owns the
public contracts, authorization, installation, process supervision and Test Kit.
Use the [development backlog](../backlog/PRODUCT-BACKLOG.md) to pick work and
the [Board](../BOARD.md) to check who can implement it.

| Order | Outcome for users or maintainers | Evidence that unlocks the next step |
|---|---|---|
| First new feature | [Browser #9](../iterations/I001-browser-local.md) can discover a button in a real, isolated browser and click it once. | A clean checkout reproduces the effect and rejects a stale target. This first run is local to the plugin. |
| In parallel | [Computer #10](../backlog/active/computer.md) maintainers can check a five-target delivery offline and identify which device cases need new evidence. | Separate reports for the exact files, the tested source and the outstanding operator checks. A missing desktop only holds its own checks. |
| Next Browser milestone | [Browser integration](../backlog/active/browser.md#b4-frame-and-session-changes) refuses stale targets when frames, tabs and connections change. | The backend passes the real lifecycle tests. Packaging and installed use also need a reviewed Browser process contract and a Talos consumer under [#452](https://github.com/wjhuang88/talos/issues/452). |
| Next language maintenance | [Rust and Python](../backlog/active/language.md) maintainers can detect position errors in each packaged guest. | An isolated run verifies the actual WASM responses against expected positions. A behavior change needs its own review. |

Keep the [five Computer preview targets](../tasks/computer-extraction.md#match-the-talos-release-targets)
aligned with Talos. A single Browser development target makes no release or
platform support commitment. The [language downloads](../tasks/language-extraction.md#current-language-handoff)
remain at 0.3.0. [Publisher trust](../tasks/github-releases.md#hold-on-2026-12-21)
and [additional channels](../tasks/distribution-followup.md) remain deferred.
