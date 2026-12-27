# Lessons learned

Owner: wjhuang88

Record the observed failure, its cause, correction and a regression check that would have detected it.

## Exercise the compiled guest on mixed syntax

The initial Swift highlighter exhausted the host fuel budget even on
`42`. An early correction passed the Kit probe but still failed on short
examples combining declarations, calls and conditionals. The
[Swift comparison](../../languages/guest/src/swift/tests.rs) checks the
original capture names, ranges and priorities as well as the flattened
tokens. Run the [mixed fixture](../../languages/guest/src/swift/mixed.swift)
under the unchanged host limits before accepting the [compiled guest](../tasks/language-migration.md#swift-highlighting).
For negative checks require the specific failure. A command-line usage
error cannot demonstrate cancellation.

## Check the handoff after package verification

The first full [local producer run](../language-ci.md#reproduce-the-local-set)
passed the package checks but failed while writing the inventory. A local
Kit record shadowed the writer. Keep the writer's name distinct and run
the complete command in CI. Check the source revision, count and digests
of the files listed in `SHA256SUMS` before handing them to the host.

## Wait for a changed control before checking stale input

An early [Linux session run](../tasks/computer-extraction.md#linux-session-acceptance-on-2026-12-23) checked the window state too soon after asking GTK to destroy or move a control. Sending the signal did not establish that the GTK event loop had processed it. The [qualification driver](../../computer/qualification/linux/atspi/verify-session.py) now waits for independent readback of the expected change before approving the old target. It then requires a stale response, unchanged values and no additional bus call.

## Computer fixture build paths

The [Computer fixture](../tasks/computer-extraction.md#fixture-packaging) first embedded absolute registry paths. With both checkout and Cargo paths remapped, moving the cache inside the checkout still changed the executable and TBND. The registry appeared under `source/isolated cargo/`. Rust applies the [last matching prefix](https://doc.rust-lang.org/rustc/remap-source-paths.html#--remap-path-prefix). Map the checkout first and Cargo home last in the [CI build](../../scripts/test_computer_fixture.py). Rebuilding from a clean export with a nested cache containing a space then matched both Linux digests. Compare the executable before investigating compression differences.

Stage 0 initially verified the migration Board while documentation categories were missing. The governance check now verifies each required index and its registration in the documentation router.

## Grammar features in guest tests

The workspace test enabled both grammars and hid two unconditional Rust fixtures. The Python-only run failed to find a Rust definition and reported `language not loaded` instead of the expected depth error. Select fixtures by feature and check the depth limit with each language's syntax. Keep separate [Cargo test invocations](../../README.md#build-the-language-guests) in producer CI so the other grammar cannot mask a missing dependency.

## Language callbacks

In a temporary copy of `dbe33b02`, passing only the first line to each highlighter left the shared request tests green. The archive reproduced those bytes and the candidate Kit's single-line probe succeeded. On multiline input the WASM returned just the first comment. The [workspace tests](../../README.md#build-the-language-guests) now call each language's callback and require the exact multibyte function name on the next line. Keep the host check on the compiled modules as well.

## Cargo registry paths in language packages

A clean Linux rebuild in a different Cargo home changed the WASM and TBND digests even with an unchanged lockfile. Rust dependency diagnostics contained the absolute registry source path. Repacking the same module could never detect that difference. Compare the actual modules and TBND files under two cache paths with the same compiler and options. The guest build now maps the Cargo home to `cargo`. The packager and archive test reject the local registry path.

Review found that a target-level override silently dropped lower-priority build options. Both a config file and `CARGO_BUILD_RUSTFLAGS` reproduced the problem with `-Copt-level=z`. Start at the build level, preserve explicit environment overrides and keep the native packager outside the mapping. The archive suite compiles a tiny locked WASM fixture to check that Cargo actually receives each option.
