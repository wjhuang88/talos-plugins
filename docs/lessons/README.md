# Lessons learned

Owner: wjhuang88

Record the observed failure, its cause, correction and a regression check that would have detected it.

Stage 0 initially verified the migration Board while documentation categories were missing. The governance check now verifies each required index and its registration in the documentation router.

## Cargo registry paths in language packages

A clean Linux rebuild in a different Cargo home changed the WASM and TBND digests even with an unchanged lockfile. Rust dependency diagnostics contained the absolute registry source path. Repacking the same module could never detect that difference. The guest build now maps the Cargo home to `cargo`. The archive test rejects a module containing the local registry path. Compare the actual modules and TBND files under two cache paths with the same compiler and options. Repeat with global Rust flags because they can override target configuration.
