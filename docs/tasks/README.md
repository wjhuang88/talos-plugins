# Long-running tasks

Owner: wjhuang88

At each handoff record revisions in both repositories, completed validation, remaining dependencies, next command and accountable actor.

Resume the language migration from the [producer and consumer inventory](../language-ci.md). Verify the two guest source imports have been replaced before building from an isolated checkout.

The receiving work item is [language extraction #4](https://github.com/wjhuang88/talos-plugins/issues/4). Source revision `f46e3d0596c042d8b94bfba804a177fec1b55c1b` uses two source-relative imports in `plugins/languages/guest/src/lib.rs`. With the exported workspace and pinned toolchain alone, `cargo check --locked --workspace --offline` reaches the guest and fails to find `symbol.rs`. The second import is `symbol_queries.rs`. Record ownership and conformance for both during extraction. The stage 0 specification is under [host review](https://github.com/wjhuang88/talos/pull/1276).
