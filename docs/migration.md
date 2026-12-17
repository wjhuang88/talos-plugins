# Migration register

The cross-repository delivery owner is [PLUGIN-002](https://github.com/wjhuang88/talos/issues/1189). The [language source and CI](tasks/language-extraction.md) are here. The final producer switch awaits release and host acceptance. Browser has a task handoff and a future implementation here. The [Computer workspace and CI](tasks/computer-extraction.md#standalone-import-on-2026-12-17) landed in #74. [#78](https://github.com/wjhuang88/talos-plugins/pull/78) delivered [unsigned fixture packages](tasks/computer-extraction.md#fixture-receipts-on-2026-12-17) on three targets. Claim [#77](https://github.com/wjhuang88/talos-plugins/pull/77) is released.

| Candidate | Host owner | Plugin deliverable | Acceptance before cutover |
|---|---|---|---|
| [GitHub Releases](tasks/github-releases.md) | [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) | [#80](https://github.com/wjhuang88/talos-plugins/issues/80) prepares official assets for signed packages and first setup | Verify the exact released bytes in Talos using a separate root pin |
| [Additional channels](tasks/distribution-followup.md) | [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) | [#81](https://github.com/wjhuang88/talos-plugins/issues/81) defers platform selection | Document mainland measurements, compare costs and demonstrate recovery |
| [Rust and Python](tasks/language-extraction.md) | [Language composition](https://github.com/wjhuang88/talos/issues/616) | [Language extraction #4](https://github.com/wjhuang88/talos-plugins/issues/4), portable guests, examples, [independent packages](tasks/language-extraction.md#per-language-packages) | Clean independent build, pinned Test Kit pass, same-session requests from installed host |
| [Signed candidates](tasks/signed-candidates.md) | [Official delivery](https://github.com/wjhuang88/talos/issues/1189) | [Publisher #26](https://github.com/wjhuang88/talos-plugins/issues/26), metadata and candidate CI | Pin the host contract, qualify the exact bytes and verify recovery before official release |
| [TBND producer](tasks/tbnd.md) | [Official delivery](https://github.com/wjhuang88/talos/issues/1189) | [TBND #31](https://github.com/wjhuang88/talos-plugins/issues/31), single distribution format, signing and CI | Fresh contract pin, deterministic output and signed host round trip |
| [Independent authors](tasks/independent-authors.md) | [Official delivery](https://github.com/wjhuang88/talos/issues/1189) | [Author tools #50](https://github.com/wjhuang88/talos-plugins/issues/50), portable TBND packaging and a separate signing workflow | Reproducible third-party guest, pinned Kit, independent root lifecycle and isolated host acceptance |
| [Browser](tasks/browser-extraction.md) | [WEB-007](https://github.com/wjhuang88/talos/issues/452) | [Browser extraction #9](https://github.com/wjhuang88/talos-plugins/issues/9), backend selection, new executor and tests in a separate plugin iteration | Authorized real browser operation through production carrier |
| [Computer](tasks/computer-extraction.md) | [COMPUTER-001](https://github.com/wjhuang88/talos/issues/1192) | [Computer extraction #10](https://github.com/wjhuang88/talos-plugins/issues/10), unsigned fixture accepted, native backend qualification and device receipts pending | Linux, macOS and Windows evidence, reconnect recovery and [Windows cleanup](https://github.com/wjhuang88/talos/issues/1267) |

The [license decision](decisions/001-project-license.md) applies to original work. Preserve applicable upstream notices at import. At transfer, link the plugin-side owner and host evidence, then update both registers.

The [language CI handoff](language-ci.md) maps producer, consumer and host-release steps for the first candidate.

## Computer source inventory

The [import](tasks/computer-extraction.md#standalone-import-on-2026-12-17) matches the tracked `plugins/computer` subtree at Talos commit `006684546dcaa94bdb82ec92811c3a6df20177b4`. Its locked workspace includes the helper under src, two examples, local v1 fixtures, and qualification directories for Linux, macOS, Windows and shared semantic replay. Preserve the nested Windows UIA workspace lockfile and the WGC qualification inputs. The fixture includes and Windows replay driver resolve inside the subtree. The domain owner retains the host contract vectors and associated acceptance records in Talos.

From this exported subtree alone, `cargo metadata --locked --offline --no-deps --format-version 1` succeeded and `cargo test --locked --offline --no-default-features` passed 13 tests on Linux using a populated registry. Native features and interactions require separate platform qualification. Record those device receipts and backend selection before source cutover.
