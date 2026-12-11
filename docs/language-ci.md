# Language producer and consumer handoff

Source inventory at [Talos e9c764d81](https://github.com/wjhuang88/talos/tree/e9c764d81dd6195fef8597853d329159ce305e4e). The existing macOS language job runs on macos-15 after governance and full-validation classification, with a 35-minute acceptance step. It pins Rust 1.99.0, installs the wasm32-unknown-unknown target and LLVM tools, and selects Homebrew LLVM clang and llvm-ar for the guest target. Its registry-only cache saves on main pushes.

| Existing step in scripts/validate_language_plugins.sh | Receiving responsibility and cutover check |
|---|---|
| Verify clang advertises wasm32; build each guest separately with the lockfile and release profile | Plugin CI builds Rust and Python separately to preserve grammar isolation. Record toolchain, target, source SHA and both guest digests. |
| Format, test and lint the plugins workspace | Plugin CI runs the workspace checks on the extracted source with its own lockfile. |
| Package each guest with talos-plugin-package | Plugin CI publishes candidate bytes once. Both consumers verify matching digests. |
| verify_language_guests and verify_installed_languages | Host CI consumes the candidate bytes using the production loader. The independent Test Kit also needs conformance vectors against the same contracts. |
| TUI installed-language segments, tools integration and CLI permission tests | Host CI retains all three suites. Check both installed guests in one real session at cutover. |

The Talos release workflow accepts a version tag or a manual dispatch, runs its release gate, builds macOS ARM and Intel, Linux x86 and ARM, and Windows packages, then downloads those artifacts for publication. These jobs deliver the host. The plugin workflow needs its own release tag, restricted publisher and verified Bundle bytes. For each replacement record the job URL, candidate SHA, digests and consumer result before retiring the corresponding host producer. The initial plugin governance run covers documentation only. Production replacement job evidence is pending.
