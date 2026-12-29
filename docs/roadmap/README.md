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
| Native Computer actions | [I006](../iterations/I006-computer-actions.md) starts with a Windows x64 button that works without capture. | [#210](../tasks/computer-actions.md) tracks permission, target, action count and cross-platform handoff to Talos. |
| First new feature | [Browser #9](../iterations/I001-browser-local.md) can discover a button in a real, isolated browser and click it once. | A clean checkout reproduces the effect and rejects a stale target. This first run is local to the plugin. |
| In parallel | [Computer #10](../backlog/active/computer.md) maintainers can check a five-target delivery offline and identify which device cases need new evidence. | Separate reports for the exact files, the tested source and the outstanding operator checks. A missing desktop only holds its own checks. |
| Installed Browser milestone | [I002](../iterations/I002-browser-session.md#installed-result) verified one-shot actions and target changes on two local origins. | [Installed acceptance](../tasks/browser-extraction.md#mainline-handoff) passed with the Talos consumer under [#452](https://github.com/wjhuang88/talos/issues/452). Wider browsing and public distribution remain separate decisions. |
| Additional local languages | [I003](../iterations/I003-language-guests.md#delivery) delivered 21 additional guests for explicit selection. | [Local acceptance](../tasks/language-migration.md#final-local-handoff) retains existing query and embedded highlighting limits. Built-in defaults stay in place. |
| Direct language downloads | [I004](../iterations/I004-language-releases.md#delivery) delivered one regular 0.1.0 GitHub Release per new language. | All [21 public files](../releases/languages-0.1.0.md#packages) match the accepted packages. Host cutover remains separate. |
| Regular Rust and Python downloads | [I005](../iterations/I005-regular-languages.md#delivery) delivered both [0.3.2 downloads](../releases/languages-0.3.2.md) and the [version index](../releases/index.md). | [Talos main](https://github.com/wjhuang88/talos/issues/616#issuecomment-8180443499) supports 0.3.2 installation and independent rollback. Client discovery remains separate. |
| Next language maintenance | [Rust and Python](../backlog/active/language.md) maintainers can detect position errors in each packaged guest. | An isolated run verifies the actual WASM responses against expected positions. A behavior change needs its own review. |

Keep the [five Computer preview targets](../tasks/computer-extraction.md#match-the-talos-release-targets)
aligned with Talos. A single Browser development target makes no release or
platform support commitment. Keep the [0.3.0 previews](../releases/language-0.3.0.md)
available to compatible clients. [Publisher trust](../tasks/github-releases.md#hold-on-2026-12-21)
and [additional channels](../tasks/distribution-followup.md) remain deferred.
