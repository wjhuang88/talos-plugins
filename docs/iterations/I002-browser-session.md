# I002 · One installed Browser fixture across two origins

**Activated on merge of [#186](https://github.com/wjhuang88/talos-plugins/pull/186) · 2026-12-26 · wjhuang88 / Codex · [Browser #9](../tasks/browser-extraction.md)**

[The first local click](I001-browser-local.md#execution-record) passed on
the source in [#185](https://github.com/wjhuang88/talos-plugins/pull/185).
Use the same Linux x86_64 musl target. Verify the effective assignment on
main before implementing this iteration. Keep Talos host changes with
[WEB-007](https://github.com/wjhuang88/talos/issues/452).

## Delivery order

1. **[B4](../backlog/active/browser.md#b4-frame-and-session-changes)** adds
   frame-local counter reads and one-shot clicks on same-named children of
   different origins. Observe actual effects and blocked requests. Require
   refusal on replacement, wrong origin, tab changes, disconnect and stale
   references. Establish cancellation and unknown-effect handling.
2. **[B5](../backlog/active/browser.md#b5-package-a-native-candidate)** follows
   B4 acceptance and review of [decision 026](../decisions/026-browser-session.md).
   Build the helper from clean locked source and verify the reproducible
   schema 4 TBND with both pinned tools, including wrong-target and modified
   payload controls. Test bounded frames and no browser on handshake.
3. **[B6](../backlog/active/browser.md#b6-verify-an-installed-operation)** needs
   the exact B5 package and a verified Talos consumer. Check fresh approval,
   denial, one effect, lifecycle loss, teardown, withdrawal and restoration.
   Link independent receipts from both repositories and name any gap.

## Verification and limits

Run the [offline and disposable tests](../../browser/README.md) for B4.
Repeat the two commands below from a clean checkout with an empty build
directory after setting `TALOS_TEST_CHROMIUM` to a trusted installation.

```sh
cargo test --manifest-path browser/Cargo.toml --locked --offline
cargo test --manifest-path browser/Cargo.toml --locked --offline --target x86_64-unknown-linux-musl -- --ignored
```

Record the exact packaging and installed commands, source and tool digests,
platform, reviewers, device and recovery outcomes in
[the receiving task](../tasks/browser-extraction.md). Check the
[governance fixtures](../../AGENTS.md) before submission. Disable a failing
path and retain the bounded failure case. Keep #9 open until the installed
evidence lands. Exclude general-site browsing, credentials, screenshots,
other targets and publication from I002.
