# I002 · One installed Browser fixture across two origins

**Complete under [#186](https://github.com/wjhuang88/talos-plugins/pull/186) · 2026-12-26 to 2026-12-27 · wjhuang88 / Codex · [Browser #9](../tasks/browser-extraction.md)**

[The first local click](I001-browser-local.md#execution-record) passed on
the source in [#185](https://github.com/wjhuang88/talos-plugins/pull/185).
I002 used the same Linux x86_64 musl target. Talos owns host changes under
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
path and retain the bounded failure case. I002 excludes general-site
browsing, credentials, screenshots, other targets and publication.

## Producer results on 2026-12-26

The [B4 exercise](../tasks/browser-extraction.md#b4-two-origin-acceptance-on-2026-12-26)
verified both loopback origins. The [B5 build](../tasks/browser-extraction.md#b5-package-acceptance-on-2026-12-26)
supplies the normal candidate and three test variants. Use the commands
and per-file digests in that record. [Talos I420](https://github.com/wjhuang88/talos/blob/6e26c9214370f602351a81ccf82480dbf876e22e/docs/iterations/I420-browser-session.md)
owns the CLI and admission path for B6. Its claim was accepted in
[Talos #1523](https://github.com/wjhuang88/talos/pull/1523).

The [helper lifecycle check](../tasks/browser-extraction.md#helper-lifecycle-checks-on-2026-12-26)
adds eight live teardown cases and an independent unmount check. It
reproduced the same four B5 packages. Use the normal package for an
installed session and the other three only for the named failure cases.

## First installed check

The [B6 record](../tasks/browser-extraction.md#b6-first-installed-run-on-2026-12-26)
covers the first three CLI installations and the two independent
[drivers](../../browser/README.md#verify-an-installed-host).
The [host review](https://github.com/wjhuang88/talos/pull/1526#issuecomment-8093001859)
required revisions to numeric admission, CLI compatibility, cancellation
and process ownership.

## Installed result

The [mainline handoff](../tasks/browser-extraction.md#mainline-handoff)
links plugin #195 and Talos #1526, the CLI and Test Kit digests and the
final GNU and musl results. The earlier runs below document the fixes.

The [B6 acceptance](../tasks/browser-extraction.md#b6-installed-acceptance)
uses the same four B5 files through [#192](https://github.com/wjhuang88/talos-plugins/pull/192).
After the [second review](https://github.com/wjhuang88/talos/pull/1526#issuecomment-8097360045)
the [deadline checks](../tasks/browser-extraction.md#deadline-and-cleanup-checks-on-2026-12-27)
verified that late terminal input was rejected and that a timed-out
call left no helper or staging directory before explicit shutdown.
The record also covers one missing prompt after setup approval. Its
cause and cleanup remain unconfirmed. Fresh sessions passed.
Both repositories checked selection, one-shot approvals, three independent
counters, failure handling, cleanup and restoration. Follow the
[operator guide](../../browser/README.md#try-the-isolated-browser-session)
to repeat one action. A killed CLI can leave an empty private directory.
Keep broader [WEB-007](https://github.com/wjhuang88/talos/issues/452)
work and release decisions separate.
