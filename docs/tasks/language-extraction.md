# Language source extraction

Receiving issue: [#4](https://github.com/wjhuang88/talos-plugins/issues/4). Host owner: [language composition](https://github.com/wjhuang88/talos/issues/616).

The receiving slice covers the two language guests, shared guest library, packager, standalone workspace, author instructions and producer CI. Use host source revision f46e3d0596c042d8b94bfba804a177fec1b55c1b and the existing explicit WASM ABI. Copy applicable license information and record the provenance of both symbol modules. Build each guest independently with the pinned toolchain, run locked tests and lint, then package the exact bytes. Validate from a fresh clone and retain CI evidence and checksums here.

Host trust, discovery, Test Kit publication, product composition and final source removal retain their separate acceptance gates. Keep the host producer until replacement coverage passes. Release the claim after the receiving source and CI evidence are merged or explicitly handed off.

## Imported source

The root Cargo workspace, lockfile, languages and package trees originate in plugins/ at the source revision above. The pinned toolchain comes from the host root. The two shared source files originally at crates/talos-text/src/symbol.rs and symbol_queries.rs now compile from languages/guest/src/ in the standalone guest. The host retains its built-in source analyzer. Source is Apache-2.0 under the repository license; locked third-party dependencies retain their licenses. Build both development bundles with scripts/build-language-guests.sh as documented in README.
