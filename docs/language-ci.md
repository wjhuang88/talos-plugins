# Language producer and consumer handoff

## Receiving checks

For each PR, inspect the **Language delivery** check in **Language bundles** at the candidate commit. The workflow runs the governance validator and its missing-source regression before building. It skips the producer only for PRs limited to Markdown under docs, README.md and AGENTS.md. Main pushes and manual release verification run the full build. An unavailable diff selects the full build. An unsuccessful governance or scope job, an absent decision, or a skipped, cancelled or failed required build fails the aggregate check.

The build compares each packaged provider with its Cargo output and rejects duplicate Rust and Python payloads before artifact upload. Python 3.14 independently decodes the single Zstandard frame. The archive checks compare every payload and digest with the development directories and license files, reproduce the TBND file and reject modified or missing entries. They also compare the locked WASM dependency set with the notice inventory. The manual invocation additionally requires a released Test Kit supporting directories and TBND v1 files with schema 3 manifests. Record the run and check the repository's required-check settings separately before cutover.

Download the `language-development-bundles` artifact, unpack the Actions wrapper and compare the SHA-256 of `talos-languages-portable.tbnd` with the run summary. Use that inner TBND file unchanged for consumer checks. Keep the two directories available for explicit legacy checks. Publisher signing, regional replication and rollback remain [release work](releases/distribution-options.md).

## Host baseline

Source inventory at [Talos e9c764d81](https://github.com/wjhuang88/talos/tree/e9c764d81dd6195fef8597853d329159ce305e4e). The existing macOS language job runs on macos-15 after governance and full-validation classification, with a 35-minute acceptance step. It pins Rust 1.99.0, installs the wasm32-unknown-unknown target and LLVM tools, and selects Homebrew LLVM clang and llvm-ar for the guest target. Its registry-only cache saves on main pushes.

| Existing step in scripts/validate_language_plugins.sh | Receiving responsibility and cutover check |
|---|---|
| Verify clang advertises wasm32; build each guest separately with the lockfile and release profile | Plugin CI builds Rust and Python separately to preserve grammar isolation. Record toolchain, target, source SHA and both guest digests. |
| Format, test and lint the plugins workspace | Plugin CI runs the workspace checks on the extracted source with its own lockfile. |
| Package each guest with talos-plugin-package | Plugin CI publishes candidate bytes once. Both consumers verify matching digests. |
| verify_language_guests and verify_installed_languages | Host CI consumes the candidate bytes using the production loader. The independent Test Kit also needs conformance vectors against the same contracts. |
| TUI installed-language segments, tools integration and CLI permission tests | Host CI retains all three suites. Check both installed guests in one real session at cutover. |

The Talos release workflow accepts a version tag or a manual dispatch, runs its release gate, builds macOS ARM and Intel, Linux x86 and ARM, and Windows packages, then downloads those artifacts for publication. These jobs deliver the host. The plugin workflow needs its own release tag, restricted publisher and verified Bundle bytes. For each replacement record the job URL, candidate SHA, digests and consumer result before retiring the corresponding host producer. The [language workflow run](https://github.com/wjhuang88/talos-plugins/actions/runs/48927767088) built both development bundles in the plugin repository. The [receiving task](tasks/language-extraction.md#receiving-build-evidence) records the CI digests and the host consumers that exercised those exact bytes. The [author commands](../README.md#check-the-packaged-language-guests) also validate each bundle with the standalone development Test Kit. The remaining cutover gates are a pinned released Kit, signed plugin release artifacts, and both languages serving requests in one installed host session. Keep the existing host producer until those gates and rollback verification pass.

## Signed test repository

The build signs only after checking the TBND file and provider identities. The read-only job uploads the four public JSON files and two TBND files as `language-signed-candidate` for seven days. It prints their SHA-256 values to the run summary. Retain the run URL and exact source commit. Never reuse a previous run's test root.

Unpack the Actions wrapper for each artifact into its own fresh directory. In the signed directory, compare `sha256sum metadata/*.json targets/*.tbnd` with the run summary. Expect exactly four metadata files and two targets. Compare the original target byte for byte with the development TBND file. The other target increments the patch version and has identical provider, license and notice payloads. Only extract the Actions wrappers. Keep the signed TBND files intact.

For the independent host exercise, give the operator the root SHA-256 from the selected run separately. Use the [reviewed host contract](decisions/003-tbnd.md) and a fresh private installation root. Check denial, install, upgrade, repeated install, explicit rollback and rejection of a changed TBND file and wrong root. Record the results and both revisions in [#31](tasks/tbnd.md). An expired or broken fixture requires a fresh run. Keep released Kit consumption and official trust decisions separate.
