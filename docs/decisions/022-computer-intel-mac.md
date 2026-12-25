# 022 Secondary support for Computer on Intel Mac

Status: Effective on reviewed merge under [#10 and claim #157](../tasks/computer-extraction.md#macos-preview-support).

## Maintenance

We have no Intel Mac for an operator-led Accessibility (AX) session. We can
still build for Intel and exercise the installed host on a hosted Intel runner.
The [Rust project](https://blog.rust-lang.org/2025/08/19/demoting-x86-64-apple-darwin-to-tier-2-with-host-tools/)
kept shipping its compiler and standard library for `x86_64-apple-darwin` when
it moved to [Tier 2 with host tools](https://doc.rust-lang.org/1.99.0/rustc/platform-support.html#tier-2-with-host-tools)
in Rust 1.90. It guarantees builds without promising to run all tests.

Apply that distinction to the Computer developer preview. Keep building the
Intel binary on changes to the producer. Run the [cross-build](../../computer/README.md#intel-mac-secondary-support)
on Apple Silicon and keep the native Intel checks while runners are available.
Review regressions under [#10](https://github.com/wjhuang88/talos-plugins/issues/10).
If a runner disappears, record which checks are missing and review any change
to the qualification method before shipping. A known failure still needs
investigation. Review any further tier change with the host owner.

## One macOS preview

Ship both targets in the same approved macOS prerelease once the Apple Silicon
candidate qualifies. Do not publish either architecture alone. For each target
verify the exact release helper and TBND, source revision, dependencies,
notices, CLI and Kit reports, installed-host result and withdrawal procedure.
Keep provenance and SHA-256 values separate for each file.

| Target | Support | Evidence for this preview |
|---|---|---|
| `aarch64-apple-darwin` | Primary | Installed host and [interactive AX acceptance](../../computer/qualification/semantic/session.md) for the selected package |
| `x86_64-apple-darwin` | Secondary | Native build and installed CLI and TUI checks without desktop access. An operator-led Intel session is optional |

Label the Intel download **Secondary support. Interactive AX behavior unverified**
in the release notes and record `device: false` in the hosted evidence. This
includes unverified permission changes, writes, lock, logout and recovery.
Keep Apple Silicon observations attached to their own package. Runtime
permissions, target selection and recovery behavior remain identical in scope
to [decision 021](021-computer-desktop-sessions.md).

This changes only the Intel Mac preview device requirement under #157. Keep
the five Talos targets, Windows and Linux requirements, stable release review
and explicit local Mac package selection. No automatic downloads or publication
authority follow from a build or package comparison.
