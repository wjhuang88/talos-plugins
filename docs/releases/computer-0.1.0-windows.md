# Talos Computer 0.1.0 for Windows x64

## Scope of approval

The maintainer approved one immutable GitHub developer prerelease under
[#10 and #157](../tasks/computer-extraction.md#additional-native-targets),
tag `bundle-talos-computer-v0.1.0-windows`. Use an explicit local package with
[Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5).
[Talos #1192](https://github.com/wjhuang88/talos/issues/1192) retains
authorization and host acceptance. This approval excludes automatic downloads,
stable distribution and a separate Talos signing repository.

## Windows source acceptance

[PR #177](https://github.com/wjhuang88/talos-plugins/pull/177) fixed discovery
of selected WinForms controls that report zero for the UI Automation process
ID. The [Windows Sandbox tests](../tasks/computer-extraction.md#windows-winforms-qualification-on-2026-12-25)
found both windows in all six discovery checks and observed a single Unicode
change in the selected control. Independent tests covered denial, stale
references, lock, loss of a reply and SDK reconciliation without replay.

The tester reported that a clean build of the final PR head
`b3135fc572b1d80cf3cbc256f1f5911003a8fc4d` matched the original local TBND
and helper. Those local files are unavailable. The maintainer accepted the
results for the source change under [decision 024](../decisions/024-computer-source-acceptance.md).
The PR head and [release source ae5be74d](https://github.com/wjhuang88/talos-plugins/commit/ae5be74df4b84cfc3378b3f5f37ece67aa3cfe82)
have the same `computer/src` tree `5185c32d59188d928e6172122403ac6eecd939b6`.
From a full checkout, both commands should succeed without reporting a difference.

```sh
set -eu
tested=b3135fc572b1d80cf3cbc256f1f5911003a8fc4d
source=ae5be74df4b84cfc3378b3f5f37ece67aa3cfe82
git merge-base --is-ancestor "$tested" "$source"
git diff --exit-code "$tested" "$source" -- computer/src computer/v1 \
  computer/Cargo.toml computer/Cargo.lock computer/qualification/windows \
  Cargo.toml Cargo.lock package scripts/test_computer_fixture.py scripts/check_computer_notices.py
```

The [local and hosted builds differ](../tasks/computer-extraction.md#windows-build-comparison-on-2026-12-25).
The cause is unresolved. The release file received no separate interactive
UIA run. Manual CLI and TUI authorization and recovery remain unverified.

[Talos #1518](https://github.com/wjhuang88/talos/pull/1518) records a separate
[real logoff test](../tasks/computer-extraction.md#standalone-windows-logoff-on-2026-12-25)
with the local standalone helper. The helper, driver and test application
had all exited at the five-second check. Logoff during a managed Talos
session, user switching, unlock and reconnection remain unverified.

## Qualified package

The [native job](https://github.com/wjhuang88/talos-plugins/actions/runs/51760679736/job/160014931369)
built the release helper twice with Rust 1.99.0, `windows-uia`, MSVC 14.52.37025,
SDK 10.0.26100.0 and `/Brepro`. The PE imports include `EnumWindows`,
`GetClassNameW`, `IsWindowVisible`, `GetWindowThreadProcessId` and
`GetAncestor` used by [the ownership checks](../decisions/023-winforms-window-identity.md).
The package contains the Rust helper, project license and
[Windows notices](../../package/COMPUTER-WINDOWS-NOTICES.txt). The C# and
PowerShell test applications stay outside the package.

The [installed-host results](../tasks/computer-extraction.md#installed-windows-and-macos-hosts-on-2026-12-25)
cover the CLI, TUI, Kit, withdrawal and restoration with the matching native
package. Both hosted receipts retain `device: false`. The release provenance
records the source acceptance separately.

| File | Bytes | SHA-256 |
|---|---:|---|
| talos-computer-0.1.0-x86_64-pc-windows-msvc.tbnd | 260,331 | `8e4e70a3cbd279be2ebe33dd53963efa774252eb28024703b976b382cf0de85d` |
| Packaged helper.exe | 601,088 | `d985c44acfbe69893abe753a67f5d4f5bc7ddf292b391da618f227611cea5e4d` |
| SHA256SUMS | 115 | `0f8d7aad1c26efeb1706f140d965750e612ecdbcb25554a23ea1accb44c1b873` |
| provenance.json | 9,687 | `bb41f503bbd6a767782237d13dfd0b8d0a3659a98f252d7ef52dc4e79a75e961` |

## Publication and withdrawal

Only publish the three reviewed files in draft 497410444. The restricted
job checks the source runs and native ZIP, draft identity, metadata and
downloads, protected main and the unused tag. Verify the repository's
immutable release setting before dispatch. After publication compare the
public tag, GitHub attestation, anonymous downloads and installed CLI and
Kit inspections with this record. GitHub attests to the tag and files.
The helper has no Authenticode signature or independent Talos signature.

For this first Windows preview, stop the session, resolve any uncertain
effect independently, stop selecting the package and remove the local copy.
Never repeat an uncertain write. Check the application and confirm that the
old helper exited before [manual reconciliation](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/reference/COMPUTER.md#recover-after-interruption).
Use a new release for any correction.
