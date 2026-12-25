# Computer receiving inventory

Status: In Progress

[Receiving #10](https://github.com/wjhuang88/talos-plugins/issues/10) covers the existing Computer helper. The [standalone workspace and CI](#standalone-workspace-and-ci) assignment under [claim #72](https://github.com/wjhuang88/talos-plugins/pull/72) is released. [#78](https://github.com/wjhuang88/talos-plugins/pull/78) delivered the [unsigned test packages](#fixture-receipts-on-2026-12-17) under [#77](https://github.com/wjhuang88/talos-plugins/pull/77). That assignment is released. The [host team](https://github.com/wjhuang88/talos/issues/1192) owns the public contract, grants, supervision and integrated host behavior. The [migration](https://github.com/wjhuang88/talos/issues/1189) transferred the producer. Talos #1192 accepts the isolated Linux path. This repository owns the remaining release and device checks.

The [five Talos targets](#match-the-talos-release-targets) have public 0.1.0 developer previews. Use [on-demand downloads](#linux-musl-downloads-on-2026-12-24) for [Linux musl](../releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24) under [Talos #1496](https://github.com/wjhuang88/talos/issues/1496). Select a verified local file for [macOS](../../computer/README.md#use-the-macos-preview-in-chat) or [Windows x64](../../computer/README.md#use-the-windows-preview-in-chat). [Plugin #10](https://github.com/wjhuang88/talos-plugins/issues/10) retains the [remaining device checks](../../computer/README.md#interactive-acceptance). The historical six-target fixture records predate this alignment.

The [source tree](https://github.com/wjhuang88/talos/tree/006684546dcaa94bdb82ec92811c3a6df20177b4/plugins/computer) has Git tree ID `afffbd83b52cabfaf64ed99e0485876c1947545f`. The [received workspace](../../computer/) preserves the relative paths under `computer/`. The existing source, build jobs and probes now live here.

## macOS preview support

On 2026-12-25 the maintainer selected [secondary support for Intel Mac](../decisions/022-computer-intel-mac.md)
under [#10](https://github.com/wjhuang88/talos-plugins/issues/10) and [#157](https://github.com/wjhuang88/talos-plugins/pull/157).
Keep both Mac targets in one prerelease. Retain the
[existing local observations](#apple-silicon-interactive-evidence-on-2026-12-25).
For Intel, require the [build and installed-host checks](../../computer/README.md#intel-mac-secondary-support)
and disclose the lack of interactive AX verification. No Intel desktop is available
for operator testing. This replaces the earlier Intel device prerequisite for this preview only.

The Mac release qualification pinned [Talos #1507](https://github.com/wjhuang88/talos/pull/1507)
at `e72782b262e76fd45e823abd6fe7a50a035d50dc`. [Talos #1492](https://github.com/wjhuang88/talos/issues/1492)
retains the explicit local package path and host permissions. The [two-package check](../../computer/README.md#compare-both-mac-packages-before-release)
accepted the two [#171 main exports](https://github.com/wjhuang88/talos-plugins/actions/runs/51710555312)
at `60f8830cb16576e40acde550e4c50acb3ca84bc3` with the [candidate digests](#current-desktop-candidates-on-2026-12-24)
and the Linux musl x86_64 CLI and Kit from Talos `e3a2384b`. Swapping the pins
failed. This static comparison leaves Apple Silicon device evidence attached to
the original `0aa620a3…` package. Neither Mac package was public at that point.

The maintainer approved the [two-file macOS developer preview](../releases/computer-0.1.0-macos.md)
together after matching both recorded Apple Silicon digests and passing
native rebuild, installed-host, withdrawal and restoration checks. For this
0.1.0 preview the maintainer accepted the documented limits of the historical
device results. The approval excludes stable distribution and Windows.
Keep the remaining device work under #10.

### Where the Mac fixes shipped

[Plugin #170](https://github.com/wjhuang88/talos-plugins/pull/170) corrected
the disposable AppKit setter. [Plugin #171](https://github.com/wjhuang88/talos-plugins/pull/171)
kept the test windows available for independent review. The Swift fixture
and optional counter patch stay outside both Mac packages.
[Talos #1507](https://github.com/wjhuang88/talos/pull/1507) keeps the
private helper image until the child exits. The [corrected host file](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/computer_host/local/peer.rs#L225-L227)
has Git blob `a0b9b8fa1d497886b80352b5c9dc69fb1ec4aff8` in both the fix and
the preview.5 release source. The [ARM64](https://github.com/wjhuang88/talos/actions/runs/51722005310/job/159904307148)
and [x86_64](https://github.com/wjhuang88/talos/actions/runs/51722005310/job/159904307202)
CLI builds use this file. Both [Mac package jobs](../releases/computer-0.1.0-macos.md#qualified-packages)
tested the host with the fix.

We compared both public CLI archives with the files inside the original
[release run](https://github.com/wjhuang88/talos/actions/runs/51722005310)
artifacts. Each archive matched byte for byte. The entire
`crates/talos-tools/src/computer_host` directory has Git tree
`9d5d561bc16e147f0cb1ab80ba6f4a565cd23b7d` at both revisions.

| Public CLI archive | Actions artifact ID | SHA-256 of the unpacked CLI |
|---|---|---|
| [Apple Silicon](https://github.com/wjhuang88/talos/releases/download/v0.12.0-preview.5/talos-aarch64-darwin.tar.gz) | `17825204747` | `2c877d92ce92bcdc7eb31ed6a7dec89373d69f10afbc04aea4b2d68d0bea140a` |
| [Intel Mac](https://github.com/wjhuang88/talos/releases/download/v0.12.0-preview.5/talos-x86_64-darwin.tar.gz) | `17826013966` | `c553e5fd3bf99cbdecb71a69068d7272807f2a66b20a964f6080a03279b5d6d2` |

The CLI checks use the public [Talos release checksums](#talos-v0120-preview5-on-2026-12-25).
GitHub's immutable plugin release attestation covers the plugin files only.

### Public Mac packages on 2026-12-25

The [restricted publisher from #175](https://github.com/wjhuang88/talos-plugins/pull/175)
passed independent technical, security, API and release review. All nine
checks passed on the [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51726244436)
and [protected main](https://github.com/wjhuang88/talos-plugins/actions/runs/51727673605).
The [single dispatch](https://github.com/wjhuang88/talos-plugins/actions/runs/51728612658)
from `ef5b3f055c2508cc10d67dfab6809d55491283f2` published both
[qualified packages](#joint-mac-candidates-on-2026-12-25) under one
[immutable tag](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-macos).
The tag points to the producer at `f41ec29d6de7c9bb6f7158a3c78d83034403bf5f`.
The [public receipt](../releases/computer-0.1.0-macos.md#public-verification-on-2026-12-25)
records the four anonymous downloads, GitHub attestations and offline
inspection results. Keep the [withdrawal instructions](../releases/computer-0.1.0-macos.md#publication-and-withdrawal)
available after retiring the workflow.

### Talos v0.12.0-preview.5 on 2026-12-25

[Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5)
at `bcc02b95948378e70d42a3c512ff9da275591ad7` includes the [local session path](https://github.com/wjhuang88/talos/pull/1494),
[Linux downloads](https://github.com/wjhuang88/talos/pull/1498) and [macOS lifetime fix](https://github.com/wjhuang88/talos/pull/1507).
All 12 [host release jobs](https://github.com/wjhuang88/talos/actions/runs/51722005310)
passed. We checked the 16 public files against the GitHub asset digests and
verified all 15 entries in [checksum.sha256](https://github.com/wjhuang88/talos/releases/download/v0.12.0-preview.5/checksum.sha256)
(SHA-256 `ae58342f41804d3d586e364de45720b3137066704af11d3d75985389972b8771`).
The five CLI and Kit pairs matched the [target matrix](#match-the-talos-release-targets)
by archive name, executable header and Kit record. Both Linux pairs were static.

The published Linux x86_64 musl CLI
(`00eb36ed94246d891846fdc9078b4674bc9e5814bc8681d2afac823ea6364a94`)
and Kit (`9c04a347b934d34d632e78bbd0ddd0d2811846774d8d1176feec071d116a14d4`)
inspected the four published TBNDs and the [Windows candidate](#joint-mac-candidates-on-2026-12-25)
with networking disabled. The 20 original and restored inspections matched
their build records. Both tools rejected each of the four other targets,
a missing file, truncation, an appended byte and an altered payload for
each package, for 80 rejections. The CLI reported the Linux download option
and the local package arguments. Both tools accepted the complete [simulator
recording](../../computer/README.md#record-computer-replies) from `f41ec29d`
and reported `helper reply indeterminate` for each missing or late reply.
These were offline checks. No downloaded helper ran. The native session and
device evidence retains its original host revisions.

### Joint Mac candidates on 2026-12-25

[PR #174](https://github.com/wjhuang88/talos-plugins/pull/174) passed 20 checks
on [44828995](https://github.com/wjhuang88/talos-plugins/commit/44828995d121dc9b13ee0beeff9721e69b89c72d).
Its [main merge](https://github.com/wjhuang88/talos-plugins/commit/f41ec29d6de7c9bb6f7158a3c78d83034403bf5f) has the same file tree. All 20 checks
passed again in [Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51721506289) and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51721506244) CI.
The [protected manual run](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372) on
`f41ec29d6de7c9bb6f7158a3c78d83034403bf5f` built each package twice on its native
CPU. Both the release helpers and TBND files matched byte for byte within
each job. The [installed CLI and Kit](https://github.com/wjhuang88/talos/commit/e72782b262e76fd45e823abd6fe7a50a035d50dc) agreed with each build
record. All three hosts passed refusal, capabilities, open, close, stop,
target loss, teardown, TUI selection and disable. The [Windows build](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372/job/159894046987)
retained the [existing Windows digest](#current-desktop-candidates-on-2026-12-24).
No job requested window inventory, AX or UIA operations.

The earlier [Windows job](https://github.com/wjhuang88/talos-plugins/actions/runs/51721546337/job/159889175719)
passed the CLI checks but the host driver stopped at `wrong Computer setup review`
before confirming TUI setup. Its log does not identify which prompt field failed.
The complete second dispatch used the same two source revisions and the same
Windows TBND digest. Keep the original failure separate. All three installed
receipts here come from the second dispatch.

| Mac job | SDK | TBND bytes | TBND SHA-256 | Helper SHA-256 |
|---|---|---:|---|---|
| [aarch64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372/job/159894046627) | 26.5 | 351,900 | `0aa620a30384568128dc30fb3907cf0dd4087f6d5fd973e232da85ee8323cc99` | `11e157d414ef92eafe7147e645d3b4ccbdf2cd1d3e14f67894bd691d8197c798` |
| [x86_64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/51723045372/job/159894047013) | 15.5 | 362,128 | `148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52` | `93fe4335d62cfc03d20c6379563e586b7b3f259ca57c2d22efdc92f81f415eb0` |

Each Mac started with a fresh private copy. After confirmed shutdown,
removing the copy caused the installed CLI to reject that path. Restoring
the same bytes at the same path enabled another CLI session and TUI
selection. Both jobs ended with an empty pending record and no live staging
directory. In an offline Linux check, the [pinned CLI](../../.github/computer-hosts.json)
and [Kit](../../.github/testkit-release.json) and both inspectors from Talos
`e72782b2` agreed on all 16 original and restored inspections. All 64 missing,
modified, truncated, appended and incorrect target cases were rejected.

Both Apple Silicon digests match [the local AX evidence](#apple-silicon-interactive-evidence-on-2026-12-25).
Those observations retain their original limits. The compatibility job using
SDK 15.5 produced different Apple Silicon bytes. Only the SDK 26.5 build
matches the device record. Intel Mac has [secondary support](../decisions/022-computer-intel-mac.md)
with interactive AX behavior unverified. Continue to use explicit local paths
and separate device authorization. Keep [#10](https://github.com/wjhuang88/talos-plugins/issues/10)
open under [#157](https://github.com/wjhuang88/talos-plugins/pull/157).

### Apple Silicon package reproduction

The local Apple Silicon package and helper documented in [#171](https://github.com/wjhuang88/talos-plugins/pull/171)
are unavailable. On 2026-12-25 the [read-only reproduction job](https://github.com/wjhuang88/talos-plugins/actions/runs/51716339904/job/159872202021)
from [draft #173](https://github.com/wjhuang88/talos-plugins/pull/173) checked out
the original producer `99e648a37b7b83495009c655fddfba6791390994` on a fresh
macOS 26 ARM64 runner. Rust 1.99.0, Command Line Tools, Apple clang
`2100.1.1.101` and SDK 26.5 produced the exact [two recorded digests](#apple-silicon-interactive-evidence-on-2026-12-25).
The TBND is 351,900 bytes and the helper is 945,648 bytes. The SDK 15.5
[compatibility build](#current-desktop-candidates-on-2026-12-24) differs.
Use the [native build instructions](../../computer/README.md#check-a-current-build-with-the-installed-host)
to reproduce the device package.

The same job installed the debug CLI and Kit from Talos `e72782b2`. The
driver built the same TBND again, passed refusal, capabilities, open, close,
stop, target loss, cleanup and TUI selection and disable. Both inspections
agreed. CLI SHA-256 was `6bfb1123cb6727214b01f890f57b861e0ca78703bec02538a4eeac107ac5c778`
and Kit SHA-256 was `0ab42b6f4f802bb5e212a0e28e602c87a232489ed8dce38ba635cb18c0444339`.
The archived export preceded these checks. Use the completed job log for the
installed-host result.

On Linux the [pinned published Kit](../../.github/testkit-release.json) and
[CLI](../../.github/computer-hosts.json) and a second pair installed from
Talos `e72782b2` inspected the reproduction and [native Intel build](https://github.com/wjhuang88/talos-plugins/actions/runs/51714960875/job/159867681011)
offline. Each accepted both original and restored files and rejected missing,
truncated, appended, altered or wrong-target inputs. This preserves the
association with the historical AX observations. No hosted run exercised AX
or repeated the device cases with a single installed host.

## Apple Silicon interactive evidence on 2026-12-25

Under [#157](https://github.com/wjhuang88/talos-plugins/pull/157), a standard
local console account on macOS 26.5.2 arm64 at 2× used a local package from
`99e648a37b7b83495009c655fddfba6791390994`. CLI and Kit inspection agreed.
The TBND SHA-256 was `0aa620a30384568128dc30fb3907cf0dd4087f6d5fd973e232da85ee8323cc99`
and the helper SHA-256 was `11e157d414ef92eafe7147e645d3b4ccbdf2cd1d3e14f67894bd691d8197c798`.
The original Talos base was `e3a2384b7cf68796823d6f4ef83690efbea39b3d`.
Failures led to [host lifetime](https://github.com/wjhuang88/talos/pull/1507)
and [test field](https://github.com/wjhuang88/talos-plugins/pull/170) fixes.
The following observations span several local builds.

- With Terminal Accessibility enabled, two windows exposed zero and one eligible
  control. A delivered replacement matched the Unicode value with one setter.
  Refusal and interruption left the fields intact. The refusal message also
  covers unsupported operations. Move, replace and destroy rejected old
  references with zero writes.
- With Accessibility off, initial inventory returned `StaleTarget`. Withdrawal
  during approval also gave `StaleTarget`. Neither result alone identifies
  the cause. Restoring access allowed enumeration. Process exit, lock and
  user switching left the fixture unchanged. A separate system event
  corroborated the switch. During logout a standalone driver retained the
  input pipe across the console owner change and helper exit with status 1.
- Delayed writes had no success receipt. The exact host error was unclassified.
  Restart stayed blocked after declined reconciliation. One recovery prompt
  came after fixture exit, so that run lacks visual confirmation.
- A fresh delay run used local instrumented CLI SHA-256
  `ec51bed975290908b67157da5e1441a0f3d9ab8a62668f4b8e7bf7afeecd63d8`
  and fixture SHA-256 `b8077ebb28bdbc088342d30e86e7a9e5582e61ca60aaa421f422d75b919b6e4e`.
  One write attempt and one flushed frame matched one setter and intact
  protected fields. The fixture recorded a separate button confirmation at
  02:19:22 UTC. Recovery cleared the marker at 02:19:34 UTC before final
  readback and fixture exit zero.

These are development receipts. The [reusable checks](../../computer/qualification/semantic/session.md)
differ from those temporary builds. Keep #10 open for fresh matching
installed-host and device evidence, including other platforms, and release
verification. No publication follows from this run.

## Native Computer session

[Host #1192](https://github.com/wjhuang88/talos/issues/1192) and [receiving #10](https://github.com/wjhuang88/talos-plugins/issues/10) need one real backend usable as a Rust library and from an on-demand helper. Keep permissions, process supervision and application acceptance with Talos. Preserve the no-device simulator and give real packages a distinct identity.

The maintainer transferred formal release and the new Windows and macOS interactive checks to #10 on 2026-12-23. Windows cross-session cleanup stays under [#1267](https://github.com/wjhuang88/talos/issues/1267). The original assignment took effect on merge of #148 and ended with [Linux acceptance](#linux-session-acceptance-on-2026-12-23).

[Claim #148](https://github.com/wjhuang88/talos-plugins/pull/148) assigns wjhuang88 / Codex this session, its local package and tests after merge. Follow [decision 020](../decisions/020-computer-session.md) and the [host claim](https://github.com/wjhuang88/talos/pull/1481). The v1 fixtures at both bases have tree `972c36d882dee84dec060ce4f8ca3f3f613b1f21`. Check the merged contract before implementation.

1. Exercise the reusable native session and the supervised entry point from a clean locked checkout. Test invalid original bytes and frame limits, wrong sessions, stale and consumed targets, cancellation, terminal uncertainty and shutdown. Keep the existing simulator and its six target checks.
2. Build a real local Linux TBND. Verify target, exact executable, dependencies and notices. Run the Talos consumer against these bytes in a private session. Require separate grants for semantic observation and replacement, independent GTK readback, zero changes to the other window, one actual write across a lost reply and recovery, and a delivered-receipt control.
3. Document Rust embedding, build and use, user consent and limitations in the helper and root guides. Record both revisions, command, SHA-256, OS, application, permission state and outcomes here. Require governance tests, applicable CI and independent technical, security and API review. Record the sole maintainer's conditional merge authorization separately. Release this assignment only after recording tested evidence.

### Local Linux session candidate on 2026-12-23

[Claim #148](https://github.com/wjhuang88/talos-plugins/commit/b82cdd4d8c11dd29702b0604bd90268275bb9ac7) and [host #1481](https://github.com/wjhuang88/talos/commit/7010991939d240502520fe2e41e338ac260e476c) reached main before implementation. Follow the [build and verification steps](../../computer/README.md#use-a-local-linux-session). The [acceptance record](#linux-session-acceptance-on-2026-12-23) identifies both merged revisions.

Rust 1.99.0 produced the local x86_64 GNU Linux helper (5,172,680 bytes, SHA-256 `142795fe793318947b7cbc4d55165e6eca6d7c720615348f034e638102203483`) and TBND (1,423,576 bytes, `398a8cf50d447df3942d0489f644a71a9d92b066f18bcfc9ddc8b2472b7fb687`). Talos and its Kit reported the same static identity, license and notices. On Linux 7.3.9-arch1-1 with GTK 4.24.2 and AT-SPI 2.62.2 the [disposable runner](../../computer/README.md#qualify-a-disposable-desktop) created its own bus, Xvfb and same-user GTK application. This used explicit operator challenges inside the fixture. There was no user desktop or external model access.

Independent readback covered A, B and an empty window. The method counter reached five for the delivered, interrupted, newly approved, Rust embedding and model cases together. Killing the selected helper after application but before acknowledgement left a pending record. Restart and declined recovery remained blocked. Confirmation after inspection never resent input. Reusing an old target, moving a control, destroying a window, declining, requesting pixels or cancelling approval added zero writes. The final model turn exposed only Computer and required five operation grants. The selected helper exited in every group. The x86_64 musl archive passed local packaging only.

### Linux session acceptance on 2026-12-23

[PR #149](https://github.com/wjhuang88/talos-plugins/pull/149) merged `62965e06a1fe59ea1ff5f8b69afd9450840d65eb` at [`6f1875ad`](https://github.com/wjhuang88/talos-plugins/commit/6f1875ad31f5ba5f1175eac65e18d8d593e7c2d7). All 21 checks passed on the PR and again on main. The [independent Agent review](https://github.com/wjhuang88/talos-plugins/pull/149#issuecomment-7982577103) covered the Rust API, framing, target binding, cancellation and recovery. The [sole maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/149#issuecomment-7982936845) was separate. [Talos #1483](https://github.com/wjhuang88/talos/pull/1483) merged the tested consumer `5c928235975ec9deaa95fdfe7eb92a60c5162ee8` at [`0d67b7ae`](https://github.com/wjhuang88/talos/commit/0d67b7ae99e1594670087718ac096201abc9e12f). This releases [claim #148](https://github.com/wjhuang88/talos-plugins/pull/148) for the local session. [#10](https://github.com/wjhuang88/talos-plugins/issues/10) stays open.

The [build instructions](../../computer/README.md#use-a-local-linux-session) produced two local Linux x86_64 GNU builds. Each passed the [seven checks](../../computer/README.md#qualify-a-disposable-desktop) with a temporary offline Cargo installation of Talos. The [device and recovery results above](#local-linux-session-candidate-on-2026-12-23) apply to both. A fresh export reproduced the first package byte for byte. The second used the Rust-only instructions without path remapping. Its 45 normal dependencies excluding procedural macros matched the notices. Each run used its own reviewed digest. A separate Cargo project linked the helper crate with only the `atspi` feature and ran the qualification caller against the same isolated GTK fixture.

| Local build | Helper SHA-256 | TBND SHA-256 |
|---|---|---|
| Remapped paths | `142795fe793318947b7cbc4d55165e6eca6d7c720615348f034e638102203483` | `398a8cf50d447df3942d0489f644a71a9d92b066f18bcfc9ddc8b2472b7fb687` |
| Cargo only | `c2f951611fef0994bc66e856669cb84acb16edef8b18d55e3734bc598d26afae` | `2fc0acde627bbf8677ca141ef2d936b4fd1e9000aa5ea9b20fd5e916266d24f5` |

The [candidate Linux x86_64 musl Kit](https://github.com/wjhuang88/talos/actions/runs/51268483696) at SHA-256 `4615f9365e13993efc9f9c36f1e6cc1e72727509fc50005ead90efdf5d6f9c5e` agreed with the installed CLI on both live packages offline. CI built its own Linux packages for static inspection only. The GNU digest there was `25da66843a62fcbaa0c7b1413e39d4d31cfd8a8964dbc85c4ec34a480f520ea7`. No CI session package was published or qualified for interaction.

| Build | Computer fixtures | Language bundles |
|---|---|---|
| PR | [51268116894](https://github.com/wjhuang88/talos-plugins/actions/runs/51268116894) | [51268116902](https://github.com/wjhuang88/talos-plugins/actions/runs/51268116902) |
| Main | [51270464163](https://github.com/wjhuang88/talos-plugins/actions/runs/51270464163) | [51270464064](https://github.com/wjhuang88/talos-plugins/actions/runs/51270464064) |

For each run we checked six simulator downloads, 18 protocol recording digests, 12 static target reports and all 20 language files against that run's records. The Windows simulator differed only in COFF and debug timestamps and its CodeView identifier. The Linux GNU CLI kept the simulator inactive across installation, upgrade and rollback. Both language installation orders passed the isolated session checks. No downloaded Computer executable ran. The existing simulator checks confer no release approval.

### Additional native targets

[Claim #157](https://github.com/wjhuang88/talos-plugins/pull/157) assigns wjhuang88 / Codex the next platform work for [#10](https://github.com/wjhuang88/talos-plugins/issues/10) on merge. [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) retains the host contract, permission boundary and supervision. [#154](#linux-preview-assignment) ends with the verified GNU preview. Keep its tag and files immutable.

1. Qualify real 0.1.0 AT-SPI packages for x86_64 and aarch64 Linux musl on matching CPUs. Rebuild from a clean locked checkout, compare notice inventories and Test Kit inspection, install the matching Talos consumer and run all seven private GTK groups. Record build, receipt, cleanup and restoration per target. Keep desktop access out of ordinary CI. Require separate maintainer approval, restricted publication and public download checks for additional previews.
2. Connect the Windows UIA and macOS AX adapters to the Rust session and framed entry point under [decision 020](../decisions/020-computer-session.md). Preserve original-byte checks, opaque references, terminal uncertainty, privacy, the existing simulator and Linux path. Review dependency changes and applicable notices. Test the no-device path and candidate packaging on matching runners. Record limitations and isolated operator instructions.
3. Keep interactive Windows and macOS acceptance separate. The [original CLI](https://github.com/wjhuang88/talos/blob/0d67b7ae99e1594670087718ac096201abc9e12f/crates/talos-cli/src/computer.rs) selected Linux only. The [new source build](https://github.com/wjhuang88/talos/blob/83d4262f34b5f5420d242d95e79df95a6f90d1c6/docs/reference/COMPUTER.md) also accepts matching local Windows and Mac packages. Require operator grants and device receipts before claiming desktop verification. The [Intel Mac preview](#macos-preview-support) has a separate publication rule. [Talos #1267](https://github.com/wjhuang88/talos/issues/1267) records the standalone logoff result. Require review and applicable CI before merging each implementation.

#### Public Windows package on 2026-12-25

[PR #180](https://github.com/wjhuang88/talos-plugins/pull/180) passed independent technical, security, API
and release review. All 20 checks passed in [PR Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51804100171)
and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51804100282) CI and again on
[main Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51805178841) and
[language](https://github.com/wjhuang88/talos-plugins/actions/runs/51805178592).
[PR #181](https://github.com/wjhuang88/talos-plugins/pull/181) pinned the clarified logoff notes and made the
tag and source explicit in the release request. Independent review and all
nine applicable checks passed on the [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51808413924)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/51809392313). The [single dispatch](https://github.com/wjhuang88/talos-plugins/actions/runs/51810296120/job/160173508662) from protected main
`cd4d25319cb7de19bead9608fe6e156b6c5bda70` published the
[Windows developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-windows).
The tag points to the [#179 producer](#installed-windows-and-macos-hosts-on-2026-12-25).
The [receipt](../releases/computer-0.1.0-windows.md#public-verification-on-2026-12-25)
links the [accepted WinForms fix](#windows-source-acceptance-on-2026-12-25)
to the public download and records the limits of the Sandbox evidence.

We verified all three immutable prereleases, their 11 attachments and the
anonymous downloads. The [preview.5 Linux x86_64 musl CLI and Kit](#talos-v0120-preview5-on-2026-12-25)
checked the five published packages offline. All 20 original and restored
inspections matched. The tools rejected all 80 wrong-target, missing,
truncated, appended and modified inputs. No downloaded helper ran.

#### Installed Windows and macOS hosts on 2026-12-25

[PR #179](https://github.com/wjhuang88/talos-plugins/pull/179) merged
`e91573c1e07d50940cd9ddf78f23c05d3e72fcd4` at
[`ae5be74df4b84cfc3378b3f5f37ece67aa3cfe82`](https://github.com/wjhuang88/talos-plugins/commit/ae5be74df4b84cfc3378b3f5f37ece67aa3cfe82).
The [PR Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51758903710)
and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51758903733)
jobs and [main Computer](https://github.com/wjhuang88/talos-plugins/actions/runs/51760365211)
and [language](https://github.com/wjhuang88/talos-plugins/actions/runs/51760365293)
jobs passed all 20 checks on each revision. The helper, packager and lockfiles
are unchanged from [#177](#windows-build-comparison-on-2026-12-25).

The [installed-host run](https://github.com/wjhuang88/talos-plugins/actions/runs/51760679736)
built and installed the debug CLI and Kit from [Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/commit/bcc02b95948378e70d42a3c512ff9da275591ad7).
All three native jobs compared the v1 fixture trees, built their local release
helper and archive twice, checked both static reports and exercised refusal,
capabilities, open, close, stop, target loss, TUI selection and disable.
Withdrawing a private copy made the CLI reject it. Restoring the same bytes
passed CLI and TUI checks with an empty pending record and no staged helper.
The Windows test retained the same disposable profile throughout.
These tests requested no window inventory or desktop operations.

| Native job | GitHub artifact | Compared with |
|---|---|---|
| [Windows x64](https://github.com/wjhuang88/talos-plugins/actions/runs/51760679736/job/160014931369) | `17839159105` | [#177 main](#windows-build-comparison-on-2026-12-25) and both #179 exports |
| [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/51760679736/job/160014931405) | `17837844524` | [Published Apple Silicon package](../releases/computer-0.1.0-macos.md#qualified-packages) |
| [Intel Mac](https://github.com/wjhuang88/talos-plugins/actions/runs/51760679736/job/160014930957) | `17838474405` | [Published secondary Intel package](../releases/computer-0.1.0-macos.md#qualified-packages) |

The Windows job used MSVC 14.52.37025 and SDK 10.0.26100.0. Its ZIP digest
was `a65b93d21b013820710bb773e9d3afed45ed1d67a024ae9c454734a587a0a4aa`.
The archive and helper were byte-identical to the [#177 main files](#windows-build-comparison-on-2026-12-25).
The pinned preview.2 and public preview.5 Linux x86_64 musl CLI and Kit each
accepted the Windows archive twice and refused nine invalid or missing inputs.
A separate offline run used both preview.5 tools on all five matching files.
The two musl and two Mac previews plus this Windows candidate passed all 20
inspections and 80 rejection cases. None of the downloaded helpers ran.

#### Windows source acceptance on 2026-12-25

The maintainer accepted [#177](https://github.com/wjhuang88/talos-plugins/pull/177)
for WinForms behavior and approved the [Windows x64 developer preview](../releases/computer-0.1.0-windows.md)
using the [#179 native package](#installed-windows-and-macos-hosts-on-2026-12-25).
The tester reported that a clean checkout of the PR head produced the
original device digests. The [source comparison](../releases/computer-0.1.0-windows.md#windows-source-acceptance)
shows the same Rust code, locked production inputs and package builder at
both revisions. The separate GitHub build had different output digests.
The acceptance follows [decision 024](../decisions/024-computer-source-acceptance.md).
Keep the Sandbox data attached to its original package and the new build
and host checks attached to theirs.

#### Standalone Windows logoff on 2026-12-25

[Talos #1267](https://github.com/wjhuang88/talos/issues/1267#issuecomment-8060208367)
and [the merged host record](https://github.com/wjhuang88/talos/blob/3b3e88e60640ece93ba3e12b971307471db6f75f/docs/backlog/active/COMPUTER-001-E-cua-backend.md#windows-logoff-on-2026-12-25)
report two local rebuilds of [the #177 merge](https://github.com/wjhuang88/talos-plugins/commit/c39b34874ba5b23177eb6d1bcc79da910a843bd3).
Both matched the standalone helper from the [WinForms tests](#windows-winforms-qualification-on-2026-12-25),
SHA-256 `4942cfcecf6be59f141c5f57a77417e8156e0e513095272dcbe7de83276d940e`.
The test used `--qualification-session` and read-only operations.

In an offline Windows Sandbox, a session 0 observer confirmed logoff of
session 1. At 5.003112 seconds after the notification the helper, driver
and fixture had all exited. Their exit times precede the notification.
The cause of exit is unknown. The [release package](../releases/computer-0.1.0-windows.md#qualified-package)
has a different helper digest. Managed logoff, user switching, unlock and
reconnection remain unverified. [Talos #1518](https://github.com/wjhuang88/talos/pull/1518)
changed documentation only.

#### Windows build comparison on 2026-12-25

[PR #177](https://github.com/wjhuang88/talos-plugins/pull/177) merged
`b3135fc572b1d80cf3cbc256f1f5911003a8fc4d` at
[`c39b34874ba5b23177eb6d1bcc79da910a843bd3`](https://github.com/wjhuang88/talos-plugins/commit/c39b34874ba5b23177eb6d1bcc79da910a843bd3).
It supersedes the [#166 Windows candidate](#current-desktop-candidates-on-2026-12-24).
Independent technical, security and public API review found no new blocker in
[decision 023](../decisions/023-winforms-window-identity.md). The production
lockfile and v1 contract are unchanged. All 20 checks passed on each revision.
The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51731967640/job/159922871779)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/51733729031/job/159928453246)
downloads matched their own Actions digests. The unpacked TBND and helper
were byte-identical across both runs. The build records identify the distinct
commits and runs.

| Windows x64 MSVC candidate | Bytes | SHA-256 |
|---|---:|---|
| TBND | 260331 | `8e4e70a3cbd279be2ebe33dd53963efa774252eb28024703b976b382cf0de85d` |
| PE helper | 601088 | `d985c44acfbe69893abe753a67f5d4f5bc7ddf292b391da618f227611cea5e4d` |

The Windows jobs used Rust 1.99.0, MSVC linker 14.52 and the locked
`windows-uia` feature. Both archives passed offline static inspection with the
x86_64 musl CLI and Kit from Talos v0.12.0-preview.2 and v0.12.0-preview.5.
For each archive all four inspectors accepted the original twice and rejected
the other four targets, a truncated file, trailing data, damaged magic, changed
payload and an absent file. These checks executed no downloaded helper.

The [offline Windows Sandbox tests](#windows-winforms-qualification-on-2026-12-25)
used different bytes. Their original files are unavailable for comparison.
[Investigation #178](https://github.com/wjhuang88/talos-plugins/pull/178) ran
[default and explicit linkers](https://github.com/wjhuang88/talos-plugins/actions/runs/51748770228),
[paired native tools and libraries](https://github.com/wjhuang88/talos-plugins/actions/runs/51749893398)
and [four additional toolsets](https://github.com/wjhuang88/talos-plugins/actions/runs/51750840169)
on Windows Server 2022 and 2025 from the same `c39b3487` source. Across
34 builds there were 22 distinct pairs, spanning MSVC 14.29, 14.38, 14.42,
14.44, 14.50, 14.51 and 14.52. None matched either recorded device digest.
The cause remains undetermined. Preserve the original observations separately.
The investigation closed without merging its temporary workflow.

The [follow-up installed-host checks](#installed-windows-and-macos-hosts-on-2026-12-25)
record Windows link inputs, withdrawal and restoration on all three desktop
targets. Review behavioral changes against the [source evidence](#windows-source-acceptance-on-2026-12-25).
Keep operator approval, uncertain-write reconciliation and
[standalone logoff](#standalone-windows-logoff-on-2026-12-25) separate.

#### Windows WinForms qualification on 2026-12-25

At plugin base `7e99951d3e5672e045f1d1d9b473d01d0372d1b6` the local session package found both .NET Framework fixture windows but returned no windows in four PowerShell 7 cases. In the disposable Windows x64 26100.10251 guest, PowerShell 7.6.11 and 7.7.1 both exposed zero as the UIA PID. Independent USER32 checks still identified the creating process. Windows PowerShell 5.1 also lost the probe exit code before the launcher retained a process handle.

[Decision 023](../decisions/023-winforms-window-identity.md) specifies the restricted native lookup. The [probe](../../computer/qualification/windows/uia/README.md) distinguishes a wrong parent from other failures and verifies actual value transitions separately from duplicate notifications. Keep the independent probe, private replay and installed package results separate. Retain the operator, logoff and publication gates above.

The unmerged local snapshots `19205d7799038add870b9223a604770f74ed2c16` (Windows path and UTF-8 governance checks) and `1f5ce8d77a7855c9b1e0f7f778be010923d27cd2` (Computer) were built from the base above. This receipt was added after testing. Rust 1.99.0 MSVC with locked dependencies and `python scripts/test_computer_fixture.py x86_64-pc-windows-msvc --session --output <new-directory>` reproduced the same local TBND and release helper twice. The locally installed debug CLI and Test Kit (source version 0.12.0-preview.4) from Talos `83d4262f34b5f5420d242d95e79df95a6f90d1c6` agreed on static inspection. All 24 inspection, fixture and negative checks passed. The production lock and v1 protocol fixtures are unchanged.

| Local Windows x64 input | SHA-256 |
|---|---|
| TBND, 260783 bytes | `e3b45d80db70f9f579637bf2b6ccebcdc4884daee8be2f2f5876466c9c1ea6e0` |
| Packaged helper, 600064 bytes | `4942cfcecf6be59f141c5f57a77417e8156e0e513095272dcbe7de83276d940e` |
| Installed CLI | `449d49b1fbca4f3d7533fd2403b066fdd88d49c8a360db4abf3f7e9e0b424759` |
| Installed Test Kit | `98e3e4b0c9df57b833e5cfe54391a35c2f68bfb7e9838f782faac67aa54e763a` |
| [Standard test app](../../computer/qualification/semantic/session.md) | `fed1e70720ef11a70b8c58e8772f9441b2ac825a3efef4fcc23e4bdcbd9db3de` |

Unattended tests used fresh offline Windows Sandbox guests on build 26300.10251. Guest build 26100.10251 ran the test processes in session 1 at 96 DPI with a restricted medium-integrity token. Only disposable fixtures received requests. Camera, audio input, network and clipboard sharing were disabled. No desktop capture was requested. The SDK fixture issued individual grants for the selected test process only. No model or system keyboard input was used.

- In run `a1a47f7d0d` the independent probe, wrong-PID control and private replay passed on Windows PowerShell 5.1 and PowerShell 7.6.11 and 7.7.1. The supervised package found both test windows in 6/6 read-only checks, up from 2/6. Fifteen modern WinForms cases kept a second process unchanged. A single approved test replacement produced one value transition and two matching notifications. Refusal, cancellation, withdrawal, expiration, stale references and ineligible edits produced no changes.
- All 15 host SDK and four embedded API cases passed. A high-integrity target was refused before host staging and at the first embedded window query. Five zero-input CLI cases passed. A genuine lost reply blocked reopening before and after the recovery prompt expired. Two independent checks confirmed one change. The SDK fixture reconciled without replay. All 214 monitored processes, including 41 helpers, had paired exits. A previous trial `bff6705ada` stopped a case before helper launch when Windows reused a fixture PID. Per-launch identifiers fixed the test driver. The package did not change.
- In run `2290ee634b` the guest stayed WTSActive while the unlocked flag changed to locked. Event 4800 and the application lock notification agreed. No disconnect occurred. The pending request lost eligibility, the helper exited, the embedded API returned `stale_target` and the live fixture reported zero changes.
- In run `da54588360` the installed CLI declined selection on an empty response. The TUI cancelled at the picker and at the verified application review. Both status checks reported Computer off. No helper started. Each target reported zero changes.
- In run `7b215b5b1c` a new delayed fixture caused a real pending write. Declining CLI recovery preserved the journal. A new CLI session was refused. TUI status and enable both required recovery before selection. The only helper had already exited. Two independent readbacks agreed, the SDK fixture reconciled and the installed CLI then found an empty journal. One request, one actual change, no replay.

The local evidence archive `WINDOWS-REPAIR-EVIDENCE.zip` (SHA-256 `69f4e16823b547db0593d933aeb15fb1fe8e043b82e74f49e5f11fe8e03e71af`) contains the run records, test sources, original failures and offline checks. The pre-integration archive uses decision number 022 for Windows. The merged Intel Mac decision now owns 022, so this change uses 023. These receipts cover the local development files. The [subsequent preview](#public-windows-package-on-2026-12-25) has its own verification. See the [standalone logoff result](#standalone-windows-logoff-on-2026-12-25). Manual CLI and TUI approval, manual recovery, managed logoff, cross-session cleanup and independent signing remain open.

#### Match the Talos release targets

Claim [#157](https://github.com/wjhuang88/talos-plugins/pull/157) merged at `1e27eb40f7caaf4a7f9e4e05bed8c6bc102a7cb1`. The maintainer requested exact alignment with Talos and removal of the additional GNU target. Match the [CLI workflow](https://github.com/wjhuang88/talos/blob/78570d5ab2eaf43a8aa6bd1b89d310fd1cdae35e/.github/workflows/release.yml) and [Test Kit](https://github.com/wjhuang88/talos/blob/78570d5ab2eaf43a8aa6bd1b89d310fd1cdae35e/.github/workflows/plugin-testkit.yml) on five targets. Replace the six-input rehearsal with five builds, ten signed fixtures and five inactive host checks. Use the original source for historical receipts. The GNU tag stays immutable.

The maintainer separately approved a supplemental immutable GitHub developer preview limited to the two Linux musl packages that pass [the full qualification](../../computer/README.md#qualify-the-two-linux-release-targets). The installed consumer requires version 0.1.0. Use a dedicated musl release tag, exact target filenames and digests. Keep stable, Windows and macOS publication out of this approval. The host and plugin Computer v1 trees match at `972c36d882dee84dec060ce4f8ca3f3f613b1f21`. The static runtime notice includes [musl 1.2.5](https://git.musl-libc.org/cgit/musl/plain/COPYRIGHT?h=v1.2.5) and the LLVM exceptions from Rust 1.99.0.

The [two published musl packages](../releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24) from [#158](https://github.com/wjhuang88/talos-plugins/pull/158) passed seven isolated groups each with the matching installed Talos build. [#160](https://github.com/wjhuang88/talos-plugins/pull/160) delivered the restricted job. GitHub release 495465838 and all four public downloads passed attestation and byte verification.

#### Linux musl downloads on 2026-12-24

[Talos #1498](https://github.com/wjhuang88/talos/pull/1498) merged at [`e3a2384b7cf68796823d6f4ef83690efbea39b3d`](https://github.com/wjhuang88/talos/commit/e3a2384b7cf68796823d6f4ef83690efbea39b3d). The [host selection table](https://github.com/wjhuang88/talos/blob/e3a2384b7cf68796823d6f4ef83690efbea39b3d/crates/talos-cli/src/bundle/computer.rs) matches both [original attachments](../releases/computer-0.1.0-linux-musl.md#qualified-packages) by target, URL, length and whole-file SHA-256. Use [`/computer enable`](../../computer/README.md#request-the-linux-preview-in-chat) in the matching source build. The public v0.12.0-preview.4 predates this entry point.

All [17 host checks](https://github.com/wjhuang88/talos/actions/runs/51525260339) passed on `f07af549d5179003d526f77a9439f65c1d33f8e9` with the same tree as the merge. The [ARM64](https://github.com/wjhuang88/talos/actions/runs/51525260339/job/159240475205) and [x86_64](https://github.com/wjhuang88/talos/actions/runs/51525260339/job/159240475303) jobs each passed two entry checks and five selection, transport and offline cache tests using the matching public file as data. See the [installed x86_64 TUI checks](https://github.com/wjhuang88/talos/pull/1498#issuecomment-8023260701) and the [five-target host report](https://github.com/wjhuang88/talos/pull/1498#issuecomment-8024133947). Windows and Mac still use explicit local packages. Their [installed-host checks](#installed-windows-and-mac-hosts-on-2026-12-24) remain separate from device acceptance.

#### Windows and macOS candidate handoff

[Host COMPUTER-003](https://github.com/wjhuang88/talos/issues/1492) owns the installed path under [Talos #1192](https://github.com/wjhuang88/talos/issues/1192). [Plugin #10](https://github.com/wjhuang88/talos-plugins/issues/10) under [#157](https://github.com/wjhuang88/talos-plugins/pull/157) owns [the native adapters](../decisions/021-computer-desktop-sessions.md) and the [candidate build and checks](../../computer/README.md#windows-and-macos-candidates). Keep the handoff on local 0.1.0 schema 4 packages and independent SHA-256 values for the exact native CPU. No protocol change. Retain earlier fixture evidence separately.

The locked graphs now contain 45 normal dependencies on Linux musl, 20 on Windows and 16 on each Mac, excluding procedural macros. The 59 distinct records include Windows bindings already in the lockfile. Replacing the macOS wrappers removes the two unresolved sources from production builds. The [Mac](../../package/COMPUTER-MACOS-NOTICES.txt) and [Windows](../../package/COMPUTER-WINDOWS-NOTICES.txt) assets use the reviewed MIT or Apache-2.0 license text. The earlier [review](#native-notice-source-review) records the historical dependency graph. Preserve denial, withdrawal, logout, loss of acknowledgement and no-replay gates.

#### Current desktop candidates on 2026-12-24

For current Mac downloads and digests use the [published Mac pair](#public-mac-packages-on-2026-12-25).
The earlier Apple Silicon package below uses a different SDK and digest. The [#177 Windows fix](#windows-build-comparison-on-2026-12-25) supersedes this Windows package.

[PR #166](https://github.com/wjhuang88/talos-plugins/pull/166) at `4bed2c3acbc378366dce71da31ba0e19891f269a` merged at [`c7aa8e6b5cf288c6205e527b017ac567037db739`](https://github.com/wjhuang88/talos-plugins/commit/c7aa8e6b5cf288c6205e527b017ac567037db739). The [Windows adapter](../../computer/src/windows/platform.rs) now also requires an active, explicitly unlocked, matching nonzero session before UIA operations. The [PR job](https://github.com/wjhuang88/talos-plugins/actions/runs/51494298068/job/159137388319) and [main job](https://github.com/wjhuang88/talos-plugins/actions/runs/51495411544/job/159141037304) exercised synthetic WTS records, including locked, disconnected, unknown and mismatched states. Each reproduced both the helper and TBND from an empty target directory. A real session transition still requires a disposable Windows desktop.

All 20 checks passed on the [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51494298068) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/51495411544). The three pairs of desktop archives matched byte for byte. Each download matched its Actions digest, byte count, independent CLI and Kit reports, native header, runtime dependencies, notices and original job log. The [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/51495411544/job/159141036838) and [Intel Mac](https://github.com/wjhuang88/talos-plugins/actions/runs/51495411544/job/159141037474) builds retained the previous helper bytes. Treat these as pre-release candidates for [static inspection](../../computer/README.md#windows-and-macos-candidates). Build locally on the matching OS and CPU before execution.

| Target | TBND bytes | TBND SHA-256 | Helper SHA-256 |
|---|---:|---|---|
| `x86_64-pc-windows-msvc` | 257370 | `47f98fb1d7e88156cda2b4a65b28fb75235d7334d99028bffdc6ea47d4cd25ed` | `332063ec33f661e847f5810d22041c7491213a22d343c388223a45d4a1c3ab3e` |
| `aarch64-apple-darwin` | 351895 | `2555984ecab9752d50b14cd731be8821a2842cd51acb99d18821afc4715fddd8` | `86fe5920d259dd680d6ff350a3a9146031beffa4ba83dce7341e1fdc8b8cac0e` |
| `x86_64-apple-darwin` | 362128 | `148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52` | `93fe4335d62cfc03d20c6379563e586b7b3f259ca57c2d22efdc92f81f415eb0` |

[Talos #1494](https://github.com/wjhuang88/talos/pull/1494) merged at [`83d4262f34b5f5420d242d95e79df95a6f90d1c6`](https://github.com/wjhuang88/talos/commit/83d4262f34b5f5420d242d95e79df95a6f90d1c6) after [the three native jobs](https://github.com/wjhuang88/talos/pull/1494#issuecomment-8021648099) and all other checks passed. From a clean checkout, the Linux x86_64 musl debug CLI (`87cd61ff10c4f4d07da63b913837e0a815b558876838e33b8eb538aa3c3e989d`) and Kit (`278f0cc8f3770cc2fa50a0e5020b0999a160692c4300ce38826045cf8b8971ab`) inspected the three #166 main files and both published Linux files offline. All ten reports matched. Both tools rejected the four other target choices, truncation, appended data and an altered payload for every file, for 70 rejections. The CLI passed the seven isolated GTK groups and [ordinary TUI test](#host-checks-on-2026-12-24) against the public x86_64 musl file.

#### Installed Windows and Mac hosts on 2026-12-24

[PR #167](https://github.com/wjhuang88/talos-plugins/pull/167) added [manual installed-host qualification](../../computer/README.md#check-a-current-build-with-the-installed-host). The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51516553804) at `bf0f67deb2f8a0d28a76a8f0df637934b17d1103` and [merge](https://github.com/wjhuang88/talos-plugins/actions/runs/51517904310) at `4ee75ccf557a0e590009a05a8a3ff96012420bd2` passed 20 checks each. Both produced byte-identical copies of all three #166 packages. An independent clean Linux musl x86_64 build matched the [local regression package](#packaging-and-notice-checks-on-2026-12-24). Rust formatting, Clippy, 80 Rust tests, 52 Python tests and all 59 dependency records passed.

[Run 51519066844](https://github.com/wjhuang88/talos-plugins/actions/runs/51519066844), attempt 1, built the exact [packages above](#current-desktop-candidates-on-2026-12-24) on three fresh native GitHub-hosted runners from `4ee75ccf`. Each installed the debug CLI and Kit from [Talos 83d4262f](https://github.com/wjhuang88/talos/commit/83d4262f34b5f5420d242d95e79df95a6f90d1c6) using Rust 1.99.0, locked dependencies and no incremental builds. The [Talos driver](https://github.com/wjhuang88/talos/blob/83d4262f34b5f5420d242d95e79df95a6f90d1c6/scripts/accept_computer_host.py) used Python 3.14, a private test terminal and a disposable local process. Windows used the hash-pinned `pywinpty` 3.1.2 test wheel.

| Target and job | Runner image version | Installed CLI SHA-256 | Installed Kit SHA-256 |
|---|---|---|---|
| [`aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/51519066844/job/159218279901) | 20261215.0602.1 | `548114f3a4f24188f4e39ca644285d7657a0ab7513bf7807d35ec4a3e5c77776` | `939d07cc2794bad2adc8d7638a350a574a1d5b14a95f02064306a3498a53fcba` |
| [`x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/51519066844/job/159218280425) | 20261215.0925.1 | `d1c2173d8b6218628f71ebbb72dc7ff456d8e62017c4e3ccdd377911d8b05c76` | `1a6e6c775060768390ddef4d96195af1128db56fcf8d327a29a9210dc30d362d` |
| [`x86_64-pc-windows-msvc`](https://github.com/wjhuang88/talos-plugins/actions/runs/51519066844/job/159218280418) | 20261213.340.1 | `746fc011741aa3f1911b330d70e91271af479111c6697c295e7f72bc802126d8` | `18d52d533b1ea451eb615a3cb764894f11ce16bf7cd8fd6054bd8c6d789c3df8` |

Each job passed the direct exchange, a declined operation, approved capability query, open, close, stop, target loss and cleanup. The installed TUI selected the process, confirmed the exact package and PID, disabled Computer and exited. The CLI and Kit agreed on the entire static inspection. Independent checks matched the downloaded ZIP length and SHA-256, the three expected entries, both JSON records against the job log, the runner and both source commits. The resulting TBND bytes matched #166 for each CPU, including the clean second Windows build.

The original producer receipt has `installed_host: false`. The separate installed-host receipt has `installed_host: true`. Both have `device: false`. No runner requested UIA or AX access, listed windows or dispatched a write. The next step is [interactive acceptance on isolated devices](../../computer/qualification/semantic/session.md) with independent readback, revocation and recovery. Keep the earlier operator receipts separate. The three packages remain unpublished.

#### Candidate checks on 2026-12-24

[PR #159](https://github.com/wjhuang88/talos-plugins/pull/159) at `90bbc7d46f4fea1f3106b3ff2fa732e8df35ba4c` merged at `936f0deded569b8ad16bb745e3022a9e4aa3bab5` under [#157](https://github.com/wjhuang88/talos-plugins/pull/157). All 20 checks passed on the PR and main. Independent technical, API and safety reviews led to stable control ordering, balanced COM initialization, AX type checks, logout supervision, cancellation checks, strict JSON evidence and a common LF lockfile. The first Windows runner produced a different lockfile checksum after CRLF conversion. Requiring LF on checkout restored exact cross-runner comparisons. The table covers the two final runs for #159.

| Target | [PR TBND SHA-256](https://github.com/wjhuang88/talos-plugins/actions/runs/51479148017) | [Main TBND SHA-256](https://github.com/wjhuang88/talos-plugins/actions/runs/51480671838) |
|---|---|---|
| Windows x64 | `7caeb6c3bfc79e50d4be8347c9c34e6b4794396ccda9d30fc121778a31a8a8fc` | `27970759b5eaca66749e96aa305da769309cf8184464ceab74c7653a5a4be053` |
| Apple Silicon | `2555984ecab9752d50b14cd731be8821a2842cd51acb99d18821afc4715fddd8` | `2555984ecab9752d50b14cd731be8821a2842cd51acb99d18821afc4715fddd8` |
| Intel Mac | `148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52` | `148c7e7c8751b1d45eb8a58476c3bb98844e070bad9c168ae230914dd26dcb52` |

The native runners exercised hello, capabilities, open, close and stop with a live parent PID. No device operation was requested. The pinned published Kit and independent installed CLI and Kit from Talos `78570d5a` verified all six downloaded archives as data. The [host owner](https://github.com/wjhuang88/talos/issues/1492) independently confirmed offline static inspection of both sets and will rebuild locally. The two commits have identical trees. Windows executables differed in 24 bytes confined to COFF and debug timestamps and the CodeView identifier. Use the matching build record for every package. No interactive session or public release is implied.

The [disposable acceptance applications](../../computer/qualification/semantic/session.md) cover independent readback, protected controls, field movement and replacement, destruction and a delayed reply. The hosted checks exercise only their in-memory verdicts. Retain the installed-host and real desktop gates below.

#### Reproducible candidates on 2026-12-24

[PR #162](https://github.com/wjhuang88/talos-plugins/pull/162) added the [WinForms and AppKit test applications](../../computer/qualification/semantic/session.md) at `f28e8bdf1c11852d19231e94887178c11794686c`. The [hosted checks](https://github.com/wjhuang88/talos-plugins/actions/runs/51486011590) compiled them and ran the in-memory `--check` cases. The three [candidate packages](../../computer/README.md#windows-and-macos-candidates) each contain a Rust executable, the license and notices. The Windows helper imports the x64 Visual C++ runtime `VCRUNTIME140.dll` and has no CLR header. Only the C# test application needs .NET Framework. Both Mac helpers link system libraries and frameworks. The Swift application stays outside the package.

[PR #163](https://github.com/wjhuang88/talos-plugins/pull/163) enabled MSVC `/Brepro` for the Windows session. All 20 checks passed on the [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51485277712) at `c1ffaaa8795401ea3da245282a53ab54d26ce2c3` and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/51486688037) at [`e2755209d20d4b946626c5f4b3265ef3674876b3`](https://github.com/wjhuang88/talos-plugins/commit/e2755209d20d4b946626c5f4b3265ef3674876b3). Both runs used clean checkouts and tested hello, capabilities, open, close and stop before packaging the local helpers. Archives matched byte for byte across runs for each target. Each Windows job also compiled again in an empty Cargo target directory and required identical executables and packages before export. Always verify the file produced by your own toolchain.

The [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/51486688037/job/159112168366) and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/51486688037/job/159112168435) Mac archives match the [current candidates](#current-desktop-candidates-on-2026-12-24). The earlier [Windows build](https://github.com/wjhuang88/talos-plugins/actions/runs/51486688037/job/159112168371) produced 258136 bytes, TBND SHA-256 `f82486b9adf8dee894ddf3a20770626b82a1720177001908f83612f301e1c458` and helper SHA-256 `e9ca2181802a422af327f4c534c8044df3aeabb4b982b16b3e39f36dde9eb9d9`. The session change in #166 supersedes this Windows build.

For each of the six downloads, the independent checks compared the Actions ZIP digest and length, the JSON receipt with the build log, and the schema 4 manifest with the executable, license and notices. They also verified the native headers and CPU. The [five Talos targets](#match-the-talos-release-targets) and v1 contract matched [Talos 977d10e4](https://github.com/wjhuang88/talos/commit/977d10e4cf5264739f5b4ce383bb1352e91b11cf).

#### Packaging and notice checks on 2026-12-24

[PR #164](https://github.com/wjhuang88/talos-plugins/pull/164) merged at [`e69d7838`](https://github.com/wjhuang88/talos-plugins/commit/e69d7838b583aca7fbf328997c37bba70a6d92b6). A manual packager invocation had accepted a dynamic x86_64 GNU helper under the x86_64 musl target. Both installed inspectors rejected it. The [static ELF check](../../package/src/archive/linux.rs) now rejects the same input before writing a file. Packaging the two published musl executables and the three #163 desktop executables as data reproduced all five exact TBND files. Keep the locked build receipt to identify the libc and features.

The [first Windows host job](https://github.com/wjhuang88/talos/actions/runs/51488133713/job/159118574261) forced terminal color. Cargo decorated the repeated dependency marker `(*)` and the producer counted 21 entries instead of 20. [PR #165](https://github.com/wjhuang88/talos-plugins/pull/165) uses `cargo tree --color never` for both the strict review and package builds. With `CARGO_TERM_COLOR=always`, the five session inventories match the reviewed Windows 20, macOS 16 each and Linux 45 each. All five fixture inventories have seven entries each. The strict inventory matches all 59 records byte for byte under `always`, `auto` and `never`.

All 20 checks passed for each PR and merge. The [#164 PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51490853385), its [merge](https://github.com/wjhuang88/talos-plugins/actions/runs/51492027295), the [#165 PR](https://github.com/wjhuang88/talos-plugins/actions/runs/51492089194) and its [merge at `2c7442c2`](https://github.com/wjhuang88/talos-plugins/actions/runs/51493561589) reproduced all three #163 desktop archives byte for byte. Each download matched its own Actions digest, build receipt, log and independent static checks. For each Linux CPU the helper and package digests in all ten PR and main runs from #163 through #167 matched the #163 build for that target.

From a clean checkout at [`9084c2c8`](https://github.com/wjhuang88/talos-plugins/commit/9084c2c8107dd5ea391cd479a4006f7d253cd5b1), the x86_64 musl no-device build and [isolated qualification](../../computer/README.md#qualify-the-two-linux-release-targets) both produced TBND SHA-256 `4ca5da47b55c552291e1c04038925588298a5ffaf2737205cf75ab02aa86049c` and helper SHA-256 `1418fccd2216c20c161ed791c8785d197adcd3050d35563f3331bddb66ded690`. The installed Talos `78570d5a` release-profile build and Kit agreed on the static report. All seven groups passed on Linux 7.3.9 with a non-root, network-isolated Debian 13 Xvfb desktop, GTK 4.18.6 and AT-SPI 2.56.2. This is a local regression build. Continue to use the [published digests](../releases/computer-0.1.0-linux-musl.md#qualified-packages) for downloads.

#### Host checks on 2026-12-24

The Talos driver builds a fixed [earlier producer](https://github.com/wjhuang88/talos-plugins/commit/90bbc7d46f4fea1f3106b3ff2fa732e8df35ba4c) to test the host. In [run 51494866022](https://github.com/wjhuang88/talos/actions/runs/51494866022) Windows passed the no-device checks. Both Macs completed the direct protocol exchange but returned `Unsupported` on the first approved host request. After the [Darwin descriptor change](https://github.com/wjhuang88/talos/commit/04651e0c7f50bb412f71681d3aea2e2e1e2b3b45), [Apple Silicon](https://github.com/wjhuang88/talos/actions/runs/51502151768/job/159164852471) and [Intel](https://github.com/wjhuang88/talos/actions/runs/51502151768/job/159164852480) passed both CLI groups, including loss of the selected process. Neither verified TUI exit. The [Windows job](https://github.com/wjhuang88/talos/actions/runs/51502151768/job/159164852524) passed all three checks on its own build. Keep those development runs separate from acceptance of the current producer.

The [host driver fix](https://github.com/wjhuang88/talos/commit/c658b36b8d2a7ed8a85815f71bd7bfddc12a1414) drains final terminal output while waiting for the real child status. [Apple Silicon](https://github.com/wjhuang88/talos/actions/runs/51511297429/job/159194525141), [Intel Mac](https://github.com/wjhuang88/talos/actions/runs/51511297429/job/159194525079) and [Windows](https://github.com/wjhuang88/talos/actions/runs/51511297429/job/159194525168) then passed the three host groups with the fixed earlier producer. On each Mac the TBND and installed CLI digests matched the previous attempt. The original Windows producer predated reproducible linking. Its run-specific SHA-256 was `ac79de5a23b27d0cb7c86bb5614b21d939a05c9eb36490f499fb8c025856b0dd`.

The installed Linux x86_64 musl CLI and Kit from [Talos 78570d5a](https://github.com/wjhuang88/talos/commit/78570d5ab2eaf43a8aa6bd1b89d310fd1cdae35e) and the [#1494 candidate](https://github.com/wjhuang88/talos/pull/1494) at [`ccb0b295e016ae68e548801025ecc08663c60286`](https://github.com/wjhuang88/talos/commit/ccb0b295e016ae68e548801025ecc08663c60286) each produced the expected static reports on the three #163 candidates and the [two published musl files](../releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24). With networking disabled and an empty tool path, both inspectors rejected the other four target choices, truncation, trailing bytes and an altered payload for every file. No downloaded Windows or Mac executable ran.

A clean Rust 1.99.0 build of the host candidate used `cargo install --offline --debug --locked --target x86_64-unknown-linux-musl` for the CLI and Kit with the corresponding crate paths, musl-gcc, debug symbols off and incremental builds disabled. The CLI SHA-256 was `ca683bca0c348921601851362d45786797efc07b31ee75417178c8a2871ee5f4` and the Kit SHA-256 was `278f0cc8f3770cc2fa50a0e5020b0999a160692c4300ce38826045cf8b8971ab`. The published x86_64 musl file matched the locally rebuilt package and passed all [seven interaction groups](../../computer/README.md#qualify-a-disposable-desktop) again with this CLI in the isolated non-root Debian 13 GTK desktop. The ARM64 interaction receipt remains tied to the [original ARM64 host](../releases/computer-0.1.0-linux-musl.md#qualified-packages).

The published x86_64 musl package also passed a separate [ordinary TUI](https://github.com/wjhuang88/talos/blob/78570d5ab2eaf43a8aa6bd1b89d310fd1cdae35e/docs/reference/COMPUTER.md#use-computer-in-chat) check with the locally installed Talos `78570d5a` release-profile CLI, SHA-256 `f268a69bc2356bc00c7ba79d3351b0e564da2cce7aab5958b27d87c8e49d7016`. A disposable terminal ran `talos --tui --no-init --no-context` in the isolated desktop with a fresh profile and a loopback test provider. The fixture checked the default off state, used `/computer enable SHA256 /local.tbnd` with the published digest and selected only the [test application](../../computer/qualification/linux/atspi/same-app.py) by PID. Setup alone started no helper.

Five private decisions covered opening, listing, observing, replacing and closing. The AT-SPI counter recorded one setter. Independent GTK readback confirmed the Unicode value in B and no change in A. A further capabilities request in the same turn returned `PermissionDenied`. The next turn omitted Computer, the literal and the control identities and received redacted history. Disabling and quitting left no live helper, staged executable or pending write. This check used local file selection. Automatic download and the installed Windows and Mac paths have separate acceptance.

### Remaining release and device work

The [development backlog](../backlog/active/computer.md) separates the offline
package check from operator and session tests. Keep results here under #10.
The plan preserves the existing scope of #157 and all preview receipts.

The [Mac preview decision](../releases/computer-0.1.0-macos.md#scope-of-approval) accepts the recorded Apple Silicon evidence for this preview only. Retain full single-host Apple Silicon AX qualification for future work. The [Windows preview](../releases/computer-0.1.0-windows.md#scope-of-approval) uses the WinForms source results and separate native package verification. Retain manual Windows approvals and recovery as independent work. Apply the [secondary support policy](#macos-preview-support) to Intel Mac. Record OS, session, build, process integrity or grant identity, DPI, denial, withdrawal, target destruction and cleanup. Keep the earlier standalone receipts distinct. The Linux interaction records cover GTK on Xvfb for the historical GNU x86_64 build and both musl CPUs. Require separate measurements for full GNOME, KDE or COSMIC sessions. Verify dependencies and notices, exact release bytes, supported target matrix, fresh installation, rollback, distribution approval and GitHub Release provenance. Talos [closed #1267](https://github.com/wjhuang88/talos/issues/1267#issuecomment-8069909652) after the [standalone logoff test](#standalone-windows-logoff-on-2026-12-25). Keep #10 open for integrated checks, including managed logoff and session changes.

### Linux preview assignment

[Claim #154](https://github.com/wjhuang88/talos-plugins/pull/154) extends the current wjhuang88 / Codex assignment under [#10](https://github.com/wjhuang88/talos-plugins/issues/10) on merge. Retain [#151](https://github.com/wjhuang88/talos-plugins/pull/151) for notice evidence. [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) owns the consumer. The maintainer authorized one immutable GitHub developer prerelease of the real `talos-computer` 0.1.0 Linux x86_64 GNU AT-SPI package after verification of the exact bytes. Exclude other targets, simulator packages, independent signing repositories and stable distribution.

Use source `ccd4dd65b4dd994bee49cf9124edcb7622865f1d` with the remapped digest above. Require green source CI, installed Talos verification in the disposable desktop, an explicit first-release withdrawal plan and a restricted publishing job. Check the draft against the reviewed bytes and metadata. Verify the public tag, GitHub attestation and downloaded asset digests. Record the receipt here. Keep the other platform gates open.

[Published and verified on 2026-12-23](../releases/computer-0.1.0.md#public-verification-on-2026-12-23) under [#154](https://github.com/wjhuang88/talos-plugins/pull/154). The public download passed the installed session tests. Keep #10 open for stable packaging, remaining notice sources and device checks.

### Native dependency review on 2026-12-23

[Claim #151](https://github.com/wjhuang88/talos-plugins/pull/151) assigns wjhuang88 / Codex the native dependency and notice checks for [#10](https://github.com/wjhuang88/talos-plugins/issues/10) on merge. [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) retains permissions and installed acceptance. Preserve the [#148 release record](#linux-session-acceptance-on-2026-12-23).

From a clean checkout, add a device-free check for the four target and feature pairs below. Compare locked normal dependencies with reviewed inventories, bind notice evidence to crate versions and flag unresolved sources. Test missing, extra and changed dependencies and missing notice evidence. Keep unresolved items visible even when the inventory matches. Record commands and CI results here. Leave lockfile changes, device access, signing and publication outside this assignment.

At `b25ec752b83fbeebf54c22969db43bae1d92fbe9` on Linux with Rust 1.99.0, the SHA-256 of `computer/Cargo.lock` was `23e3652e2fa9854d5085df35c9650a47470b22305dc7ae6bcc663fe9649e8fb7`. All sampled graphs' cached crate archives matched their lockfile checksums. These results describe Cargo resolution only. Native builds and distribution review remain open.

| Target | Feature | Crates | Inventory SHA-256 |
|---|---|---:|---|
| aarch64-apple-darwin | macos-ax | 28 | `01527de9e7076bf6b6e03cb7a5548dff75ff343b5ccb036dbc52bf147e58b64d` |
| x86_64-apple-darwin | macos-ax | 28 | `01527de9e7076bf6b6e03cb7a5548dff75ff343b5ccb036dbc52bf147e58b64d` |
| x86_64-pc-windows-msvc | windows-uia | 19 | `42368842aef5f6be9cf762b314ca084bba2382b680a3930f699fecf7ad5af332` |
| x86_64-unknown-linux-gnu | atspi | 45 | `dc6f77fb8c9cb2a9098905aa03b0b3423189234483495a8e7a25cf236510ae24` |

Run in `computer/` with `target` and `feature` set from one row. Drop the local root and Cargo's repeated dependency markers.

```bash
set -eo pipefail
cargo tree --locked --no-default-features --features "$feature" --target "$target" \
  -e normal,no-proc-macro --prefix none |
  sed '1d;s/ (\*)$//' | LC_ALL=C sort -u | sha256sum
```

Six crate archives lacked a file whose name starts with LICENSE, LICENCE or COPYING (case insensitive). Review embedded notices and upstream sources for `accessibility 0.2.0`, `accessibility-sys 0.2.0`, `macos-accessibility-client 0.0.2` and `uiautomation 0.25.3`. The last two declare Apache-2.0 only. For the two historical MIT crates, both [block 0.1.6](https://github.com/SSheldon/rust-block/tree/47178790cfc9d4a8b092051d8b413b78bd31254a) and [malloc_buf 0.0.6](https://github.com/SSheldon/malloc_buf/tree/a7811e5f4c6f9685dd57ad9bfe34e9bf6b0ba4f9) also lack standalone license files at their tags. Confirm applicability before using the [later malloc_buf license](https://github.com/SSheldon/malloc_buf/commit/d9a3e539642bd90e07df458d226b19cdfa606863).

#### Native inventory implementation

[Claim #151](https://github.com/wjhuang88/talos-plugins/pull/151) merged at `5b1327921d347909893e6f964aae1a6eb7c0e3c8` after nine successful checks. The [device-free check](../../computer/README.md#review-native-dependencies) matched all four inventory digests above on Linux. The [70 distinct records](../../package/COMPUTER-NATIVE-INVENTORY.tsv) include 64 with root notice files and six unresolved sources. Five local tests passed. Strict mode exited 1 with the six names above. The Computer workflow runs the comparison on its GNU Linux runner. [Implementation #152](https://github.com/wjhuang88/talos-plugins/pull/152) merged at `ccd4dd65b4dd994bee49cf9124edcb7622865f1d` after all 21 checks passed, including the [Computer workflow](https://github.com/wjhuang88/talos-plugins/actions/runs/51299446355).

#### Native notice source review

Under #151, compare the [preserved texts](../../package/computer-notices/) with the following sources at the revisions in the published crates' `.cargo_vcs_info.json`. The inventory binds the archive checksum and notice digest to each version. No lockfile or release payload changed.

| Crate | Evidence and disposition |
|---|---|
| accessibility and accessibility-sys 0.2.0 | Both crates point to the same workspace. Select its [MIT option](https://github.com/eiz/accessibility/blob/63a4a9c4ecdc143bed1d65b989aa18bbc5fd8129/LICENSE-MIT) and preserve the full text including Mackenzie Straight's copyright. Git blob `79a8a204a4093da9d032addb8d09f3dca328024e`. |
| uiautomation 0.25.3 | Preserve the exact [workspace Apache license](https://github.com/leexgone/uiautomation-rs/blob/56173c2ef461af24ca94500112f0ad81d182873c/LICENSE), including the Steven Lee appendix. Git blob `689d4aabe901b9d449fb0879167a5243c34a3481`. |
| macos-accessibility-client 0.0.2 | The [upstream README](https://codeberg.org/fresskoma/macos-accessibility-client/src/commit/6f9ccbaf60a4682da92c5b63c76e9ad8017e20c9/README.md) and crate README share SHA-256 `c0249c1523372efba39a6311d8218b204b53249c9f1008e261437215952ec972`. Preserve Lucas Jenss's embedded notice and include Apache-2.0 terms when distributing. |
| block 0.1.6 | Unresolved. [Proposed license #14](https://github.com/SSheldon/rust-block/pull/14) is unmerged. Obtain an applicable MIT notice for the tagged source before distribution. |
| malloc_buf 0.0.6 | Unresolved. The maintainer merged [license PR #3](https://github.com/SSheldon/malloc_buf/pull/3) in 2020. The crate and tag share `src/lib.rs` blob `24066b69d418d50a507fb91c0db3d4f607590680`. The later license commit has `3116c4df48da76cb9633feb6f9fc4447baf732f5`. Confirm coverage of the older version before applying that notice. |

Seven local notice tests passed. The default comparison reports two outstanding sources among 70 entries. Strict mode still exits 1. Keep #10 open for the historical notices, actual package contents and device acceptance.

## Producer transfer on 2026-12-22

The [last host copy](https://github.com/wjhuang88/talos/tree/f0fd1fd558a40d90edd90353f80d148c1d75c35f/plugins/computer) contained 53 files. Of these, 52 match the [receiving tree](https://github.com/wjhuang88/talos-plugins/tree/90697170abd34de8a2866a201301fe59e409de86/computer) byte for byte. The README here adds instructions. [Talos #1451](https://github.com/wjhuang88/talos/pull/1451) at [56b45f39](https://github.com/wjhuang88/talos/commit/56b45f39cbb36f14336d3860eb6c740c4685838a) removed duplicate source and producer checks. Use the [helper guide](../../computer/README.md) in this repository and the [SDK example](https://github.com/wjhuang88/talos/blob/56b45f39cbb36f14336d3860eb6c740c4685838a/crates/talos-core/examples/computer_helper_interop.rs) for host interoperability.

The [Computer CI run](https://github.com/wjhuang88/talos-plugins/actions/runs/50443370543) covered six builds and five published host checks. The exported helper passed 13 default fixture tests, 10 Linux adapter tests and a local host SDK exchange. No real desktop was used. Keep [#10](https://github.com/wjhuang88/talos-plugins/issues/10) open for backend qualification and [Talos #1192](https://github.com/wjhuang88/talos/issues/1192) for contracts, device evidence and product integration. The language installer cannot execute a native helper. Earlier references below to a pending source transfer are historical.

## Record local Computer replies

[Claim #113](https://github.com/wjhuang88/talos-plugins/pull/113) assigns wjhuang88 / Codex the offline protocol examples for [#10](https://github.com/wjhuang88/talos-plugins/issues/10) on merge. [Claim #106](#published-cli-receipts-on-2026-12-18) ended after the five published host checks. Follow [decision 014](../decisions/014-computer-recordings.md). The [domain owner](https://github.com/wjhuang88/talos/issues/1192) retains Computer v1 and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) retains the frame checker, process supervision and recovery.

Extend the six fixture builds to compare the local simulator's success and stale target replies with the v1 vectors. Produce deterministic examples for a complete exchange, a missing reply and a late reply after cancellation. Include a local reproduction command and expected diagnostics in the author instructions. Verify byte identity across targets, reject changed replies, check the three examples with a reviewed candidate Kit and Talos offline, and preserve the published preview checks and package receipts. Record the exact inputs, CI, independent review and maintainer decision here before releasing this assignment. Leave the actual device and installed execution work open.

### Local recording checks on 2026-12-19

[Claim #113](https://github.com/wjhuang88/talos-plugins/commit/1fd53aabb5c3ae5295baf6c2dcbf98c98c174994) reached main before implementation. The [author procedure](../../computer/README.md#record-computer-replies) on Linux x86_64 produced identical recordings with GNU and musl. The v1 tree matches [Talos](https://github.com/wjhuang88/talos/tree/4b02f1c30ac539d966f4655cb0101b28300cb747/crates/talos-core/tests/fixtures/computer/v1) at `972c36d882dee84dec060ce4f8ca3f3f613b1f21`. Changing either reply, using an existing directory or selecting a symlink for output failed.

| Example | SHA-256 | Talos and Kit result |
|---|---|---|
| `complete.bin` | `b67643ec90a4310a38d13380797bcd19e5bfcdd76ccd07db4fbb3df0873271d5` | One result and one error |
| `missing.bin` | `ff455e67e594a5c4e34dd1b4147861d184d7443f2402feac36e06db0cf7f5af9` | Indeterminate |
| `late.bin` | `24dae582a47fbe376626ff341b374d7d1f5366ad4ac67c0cfb9cab1fa452bf0c` | Indeterminate |

The [Linux x86_64 musl Kit](https://github.com/wjhuang88/talos/actions/runs/50323146362) from `5022966ee3259cecbd1ff473954ce03d5589eada` matched SHA-256 `c85b0f0d57cf4f9cf62e6f4bd9791d589c27cd5a61bfdeb51956fc1a59521675`. Its output, errors and exit codes matched the local [Talos checker](https://github.com/wjhuang88/talos/pull/1422) offline with an empty PATH and private homes. The files and homes stayed unchanged.

A local trial caught a recording digest replacing the package digest in the printed archive line. The recording check now keeps its digests local. Before accepting a run, compare the archive's SHA-256 and size with the printed archive line and the build record. Both Linux builds passed this check. Keep the published Kit pin and real device tests separate.

### Recording acceptance on 2026-12-19

[PR #115](https://github.com/wjhuang88/talos-plugins/pull/115) merged `32d5ffdc790deadb6b33f1a216d122135a346f2e` at [`4524098da376e6bfc5f4f6fe74fbb4ddee147a04`](https://github.com/wjhuang88/talos-plugins/commit/4524098da376e6bfc5f4f6fe74fbb4ddee147a04). Independent technical, security and API review checked the local simulator, exact domain replies, archive digest and unchanged published Kit pin. The maintainer authorized merging after the 17 checks passed. This releases [claim #113](https://github.com/wjhuang88/talos-plugins/pull/113).

Each job below checked the same [three recording digests](#local-recording-checks-on-2026-12-19). The signed packages used the local executable from each job. Each archive digest and size matched the build record and download in that run.

| Target | PR job | Main job |
|---|---|---|
| `x86_64-unknown-linux-gnu` | [155267056106](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267056106) | [155272978397](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272978397) |
| `x86_64-unknown-linux-musl` | [155267056192](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267056192) | [155272978512](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272978512) |
| `aarch64-unknown-linux-musl` | [155267056404](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267056404) | [155272978558](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272978558) |
| `x86_64-pc-windows-msvc` | [155267056233](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267056233) | [155272977802](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272977802) |
| `aarch64-apple-darwin` | [155267055626](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267055626) | [155272978189](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272978189) |
| `x86_64-apple-darwin` | [155267056081](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605/job/155267056081) | [155272978460](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217/job/155272978460) |

| Computer run | Disposable root SHA-256 | Language run and 20-file record SHA-256 |
|---|---|---|
| [50333494605](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494605) | `69ffd412251c9b54009b2c77fadfe3fa3db9da9938fae81d0d38f77856f77c68` | [50333494666](https://github.com/wjhuang88/talos-plugins/actions/runs/50333494666) `32507cebb18f5f14355a01963638a22bd8721794581e510b31fcd5df67704bee` |
| [50335171217](https://github.com/wjhuang88/talos-plugins/actions/runs/50335171217) | `5e8f03bc63db0bf4d0b766b108d94c45c1ae55cc2ac7c92c75145c5e3670e5ce` | [50335170868](https://github.com/wjhuang88/talos-plugins/actions/runs/50335170868) `e38f91a9b3d87349ca9b549ede261adbfd90faed38dfc44ec6c2f916da8cdee0` |

Both runs passed seven artifact checks, twelve static target checks, five published CLI installation checks and the separate offline GNU and musl rollback checks. No downloaded helper ran. Keep [#10](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7846383111) open for live transport, recovery, devices, publication and the coordinated switch.

## Check the published hosts

[Claim #106](https://github.com/wjhuang88/talos-plugins/pull/106) assigns wjhuang88 / Codex a producer compatibility check on merge under [#10](https://github.com/wjhuang88/talos-plugins/issues/10) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). Follow [decision 012](../decisions/012-computer-host-checks.md) and the [native installation contract](https://github.com/wjhuang88/talos/blob/bd9248f79a5dab4fd004543553781aefd23b33de/docs/reference/OFFLINE-BUNDLES.md#store-a-native-bundle). The previous assignment ended in [#96](https://github.com/wjhuang88/talos-plugins/pull/96).

Extend the Computer workflow with an isolated install, upgrade and rollback check for each of the five pinned preview downloads on the matching runner. Bind each check to the signed output and build evidence from the same run. Exercise rejection controls and document how to reproduce the check. Preserve the existing producer jobs, Kit validation and GNU coverage. Record exact inputs, reviewer findings, CI runs and remaining platform gaps before releasing the assignment. Keep real device acceptance and the producer switch open.

### Local preview checks

[Claim #106](https://github.com/wjhuang88/talos-plugins/commit/ca7b90263cd6e1caec272d9391fec2e56d1f9f97) took effect before this implementation. The [five archive pins](../../.github/computer-hosts.json) match the public release assets and the five unpacked executable digests. The tag resolves to `bd9248f79a5dab4fd004543553781aefd23b33de`. Run `python3 -B scripts/test_computer_host.py` for archive, executable, extra entry, link, path and mixed build controls. An early test caught a binary digest check after file creation. Mismatches now stop before writing the executable.

On Linux x86_64, the [replay procedure](../../README.md#check-inactive-installation-on-a-matching-runner) with the archived and freshly downloaded GitHub preview accepted [run 50287063315](https://github.com/wjhuang88/talos-plugins/actions/runs/50287063315). Talos selected musl, rejected the wrong root and a modified package, and stored 0.1.0 inactive. The upgrade selected 0.1.1. Rollback restored the original digest `87ac98c566bb516a8f91e09b384a8e91dbad9944fde62fbc692b349ef411b197`. Require CI on all matching hosts, review and the merged revision before releasing the assignment. Keep #10 open for native and integrated acceptance.

### Published CLI receipts on 2026-12-18

[PR #107](https://github.com/wjhuang88/talos-plugins/pull/107) merged `210e56f3cd1c80732e0eee02f9347a988bf19e71` at [`b037e4102d1788486bf4814624bb1e99d2f2f6bb`](https://github.com/wjhuang88/talos-plugins/commit/b037e4102d1788486bf4814624bb1e99d2f2f6bb). Independent technical, security and API review found no blockers in digest checks, build identity, the root handoff or inactive installation. The maintainer authorized the merge separately after all 17 checks passed. This releases [claim #106](https://github.com/wjhuang88/talos-plugins/pull/106). Keep #10 open for real devices, backend notices, recovery, production signing, publication and the coordinated producer switch.

The [pinned release](../../.github/computer-hosts.json) records both archive and executable SHA-256 values for Talos 0.12.0-preview.2 at `bd9248f79a5dab4fd004543553781aefd23b33de`. Each runner rejected a wrong pin and changed bytes, stored 0.1.0 inactive, upgraded to 0.1.1 and restored the original archive. Each version retained only its archive and receipt. Follow the linked jobs to compare each executable digest and package with the corresponding run.

| Attempt 1 | Disposable root SHA-256 | Six build records SHA-256 |
|---|---|---|
| [50309445794](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794) | `e6911342eb61548aab48aca8a95b4afce73471fc536f6e28316e60cd601fbfc7` | `b0602c0dba6092ef8450037f0359a7cc9cb200c05f002bd558bfc05b323c0270` |
| [50310739195](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195) | `7057798ab99c9a6193221e79bf8f1870b2f9f780c4b8d19a7e1cadff17f7e85d` | `8b9bc49bb97181d97b6bb4f799fc1653fa704cbe578e3d30f15ab1f32727fcac` |

| CLI target | Jobs | Install and rollback SHA-256 | Upgrade SHA-256 |
|---|---|---|---|
| `aarch64-apple-darwin` | [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794/job/155186430261) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195/job/155190079585) | `f5442d2ede34acaf752d99078e8b88a822e3491df14ea019026608e197cbf676` | `349e39545997a3a197429c033763f32cb4159965958f9f1ffe47ed23ebd024bf` |
| `aarch64-unknown-linux-musl` | [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794/job/155186430310) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195/job/155190079573) | `e580812cc7cbec8831dfa0c360400722a539e8d5bd3d3917787846870e8a8925` | `572f7600fcf4b634f3d1ea77ef4f5d181ae3b1036b2c73720567edf5cde5117f` |
| `x86_64-apple-darwin` | [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794/job/155186430318) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195/job/155190079591) | `207a52764414b3aa15afefd1d34631e09e258a69c385f36fe3bf1f7ed1df55bc` | `16e5553f0c0ab5278d20e7939f041b707c3d46eb00bb99fb2c7431a2b54f1a7d` |
| `x86_64-unknown-linux-musl` | [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794/job/155186430287) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195/job/155190079680) | `87ac98c566bb516a8f91e09b384a8e91dbad9944fde62fbc692b349ef411b197` | `c6a4c41fa262f13c7e757a9423fd5675e55039b94aba84a390fd22807e25c2ac` |
| `x86_64-pc-windows-msvc` | [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50309445794/job/155186430288) | `9ab985178515e0618715b4a1ed801e41fc7a13acab7f90ae00068a3f567fcb4e` | `1fa4c578be18505e4c806445839ca1b180cb7fdba02dd2f81770157ebc8cfd8f` |
| `x86_64-pc-windows-msvc` | [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50310739195/job/155190079943) | `5831e2e17e6bf62876a2789ea8c084b8a3393ff9965794bcb372463d221b26d1` | `65f71c42e906d3cb2d308d3960b04588b81b561c37830207d3236f2f23159be7` |

For both runs, all seven downloads matched the GitHub digests. We checked each build record, four signatures, all twelve signed archives and five CLI logs against that run. On isolated Linux x86_64 both published Kits and both hosts inspected every archive. The crates.io GNU and GitHub musl hosts also completed the offline install, upgrade and rollback checks. No downloaded helper ran. Discard these roots after testing. Repeat the whole Computer workflow if another attempt is needed.

## Matching the published CLI targets

The [Talos preview](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) uses musl for both Linux downloads. The [existing signed rehearsal](https://github.com/wjhuang88/talos-plugins/actions/runs/50105636574) offers Linux x86_64 GNU, Windows x86_64 MSVC and macOS arm64. With that rehearsal, the published Linux x86_64 CLI correctly refused the GNU archive. The GNU CLI built from crates.io completed inactive installation, upgrade and rollback. Both Kits inspected all six archives. A local experiment with temporary GNU and musl samples confirmed that each CLI chose its own ABI. That run covered the original three targets.

[Claim #94](https://github.com/wjhuang88/talos-plugins/pull/94) assigns wjhuang88 / Codex the [six-target rehearsal](../decisions/010-computer-preview-targets.md) on merge, under [#10](https://github.com/wjhuang88/talos-plugins/issues/10) and [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). The preceding assignment ended in #88. Talos retains host validation, trust, permissions and execution.

1. Build and check all six local simulated helpers with `python3 -B scripts/test_computer_fixture.py TARGET` on matching runners. Verify the exact v1 result, dependency notices, deterministic output and rejection of invalid inputs. Preserve the original unsigned packages and existing platform checks.
2. Feed six independent records and their packages to `sign-computer-fixtures`. Require a single complete disposable index, twelve signed targets and tests for wrong or missing targets, changed files, crossed records and mixed runs. Run pinned format, locked workspace tests, strict Clippy and governance checks.
3. Update the [project guide](../../README.md) and [Computer guide](../../computer/README.md). Record the run, commit, four public metadata files, root digest, all package digests and published CLI and Kit results. Verify every target statically and check both Linux ABIs through inactive installation, upgrade and rollback on isolated stores. Require CI, independent technical, security and API review, separate maintainer authorization and a fresh merge check.
4. Release this assignment after acceptance. Keep #10 open for device qualification, backend notices, production signing, recovery, publication and the coordinated switch.

### Local verification for the six targets

[Claim #94](https://github.com/wjhuang88/talos-plugins/commit/34b00f4624e2a154b6cb71a1d771f329bb1b0e5a) took effect before this implementation. The expanded packaging tests first failed on the old producer. On Linux x86_64 with Rust 1.99.0 the updated producer passed the 33 locked workspace tests, format, strict Clippy and the Windows MSVC cross-check including tests. Fourteen offline Kit consumer tests passed. The local GNU and musl builds passed the v1 check and produced identical archives on repeat packaging. The [published Kit](../../.github/testkit-release.json) inspected both original packages and their synthetic upgrades. Swapped records and changed digests failed. These local probes cover two ABIs. See the [six-target receipts](#six-target-receipts-on-2026-12-18) for the complete run.

### Six-target receipts on 2026-12-18

[PR #95](https://github.com/wjhuang88/talos-plugins/pull/95) merged `27b431ce5c73630ed83f4d263f0f6a01e53cc63a` at `d320c9735e35e5f9a41735d510e0d0605b3e9b16` after independent technical, security and API review and a separate maintainer decision. This releases claim #94 for the six simulated builds. [#10](https://github.com/wjhuang88/talos-plugins/issues/10) remains open for backend notices, real devices, recovery, production signing, publication and the coordinated producer switch.

The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50271638058) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50272539877) runs used Rust 1.99.0 and attempt 1. Each runner exercised its own local mock before packaging. For each run we matched the seven download digests to GitHub, the six original files to independent [build records](../../computer/README.md#sign-a-test-repository) and the disposable root fingerprint to the sign job. We verified four independent Ed25519 signatures, metadata links, expiry and every target. The table gives SHA-256 values for exact bytes. The build records use the documented order with one LF per row.

| Item | PR | Main |
|---|---|---|
| 1.root.json | `f46e56967178ea0057da9cfad693f9ad5d664ae6540d72f501d9d3ef47dab55d` | `905470b5cc0834109128cd3955e8e5e060249988cc6771d918ce8b7817873f2e` |
| 1.targets.json | `6947c5b1a0658c3734983bd77f6589b360a8bebf89992b0aa3ecbb31e5cb2262` | `745201814000e7be260b7a5b99276a8a59926fff65c6e78ba4059d6493fa70d6` |
| 1.snapshot.json | `75feff9fc296c843a9b13159ed05154169f0b1869cc8c15d4f6a7d9fc9ed507e` | `0aaef75f90e11686d49607a55cdb79dca79878f9f2d38592857f75682686efa1` |
| timestamp.json | `b04c9d288f0ccbffb255370ce27a498e92828e422406c46c225a410367c7112e` | `914b44b49915fd89a787a582ccb801cba49d8483c65cb506d07a78778262d95c` |
| Signed ZIP | `7cef3d24761fb5d5485d9e212540d655fef2e7a5c565062cba7044a6033a53c9` | `975da99dde5b01904d28b4b033328509e1c8d7c5bfff1e83b29c7bedec3e7ce6` |
| Six build records | `a8c22b67a1cfb99f22c4b0cca072a9cafee43bd091d2fc14dccf00278bb66c76` | `f53866b8375f19d70c064cdbb640293714ec8ee3a64cb38f770535fc45051d3d` |
| Role expiry (UTC) | `2026-12-25T10:03:27Z` | `2026-12-25T10:09:42Z` |

| Build | Helper | Original 0.1.0 | Synthetic 0.1.1 |
|---|---|---|---|
| x86_64-unknown-linux-gnu (both) | `b1b328d5dd4a5d703a590522013f1165d1d0e60fcf8946abefa209efd1c3ec0b` | `8916b4c6c7422e4fbcc7e3495f710356e1736f62003375d4de7292d75fb09adf` | `37c1983aea319a2413af88cd76e28e12b0ab1883e17965a6d099308769da8a23` |
| x86_64-unknown-linux-musl (both) | `1fbdaf56960f5a4a8bf6310fd30d9bc19415ee1dfd7b2d17a82924a45f55e3a3` | `87ac98c566bb516a8f91e09b384a8e91dbad9944fde62fbc692b349ef411b197` | `c6a4c41fa262f13c7e757a9423fd5675e55039b94aba84a390fd22807e25c2ac` |
| aarch64-unknown-linux-musl (both) | `b6f52dd2a23e3dac1850b7455ac250356c6bccd019968b22d6f2ec989ddc2622` | `e580812cc7cbec8831dfa0c360400722a539e8d5bd3d3917787846870e8a8925` | `572f7600fcf4b634f3d1ea77ef4f5d181ae3b1036b2c73720567edf5cde5117f` |
| x86_64-pc-windows-msvc (PR) | `29008d4449a5c5139ba37d7f0861c29ceb971e3f480e23d3f60a1bfa3642889f` | `dcd7e5dc159efcfe78a0722b91c489ea7704c684a52e12397366944639d02d34` | `6eb35ea4c57e81ea75133b214ff7e7ca637ccf674febad39c8bff2188a67798d` |
| x86_64-pc-windows-msvc (main) | `7263299511524a28951b3fb64b224e0599c1defbcfa4815a1a741fe34517ba24` | `164838537724978b3dc25de8b337d42ada1054fbdc803c1a9a6db998fa455a09` | `8ada207c6b2789d3b42a4a46cc52854a60ec528fbda37b6944d626423cc8b447` |
| aarch64-apple-darwin (both) | `43fceb0170d6a9622e4d9c78c7a27deaeaf799f19f23ef15582028fb12b45116` | `f5442d2ede34acaf752d99078e8b88a822e3491df14ea019026608e197cbf676` | `349e39545997a3a197429c033763f32cb4159965958f9f1ffe47ed23ebd024bf` |
| x86_64-apple-darwin (both) | `3bc530c3341fd4d2d31f2d5c7b06628748e7663ecd8c268576ccfbc6a7528666` | `207a52764414b3aa15afefd1d34631e09e258a69c385f36fe3bf1f7ed1df55bc` | `16e5553f0c0ab5278d20e7939f041b707c3d46eb00bb99fb2c7431a2b54f1a7d` |

The Windows helpers differed at 24 of 295,424 bytes across the two builds. A static comparison located every change in the PE file and debug directory timestamps and the CodeView GUID. Repackaging a given helper reproduced the exact archive. Always use the digest from the selected build. The five other helpers matched across runs.

The [GitHub preview](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) and locked crates.io builds of Talos and the Test Kit at 0.12.0-preview.2 inspected all twelve targets from each run on Linux x86_64. Each report matched the target, helper, ABI 1, capability, license and notices. Wrong targets, portable checks on native files and inconsistent build records failed. The [pinned Kit](../../.github/testkit-release.json) ran in the signing job as well.

With networking disabled, an empty PATH and private stores, the GitHub CLI selected musl and the Cargo CLI selected GNU. Each accepted only its own approved bytes, stored 0.1.0 inactive, upgraded to 0.1.1 and rolled back to 0.1.0. A wrong root, changed archive, invalid timestamp signature and crossed version or platform approval failed. Each version held only the archive and receipt. No downloaded helper ran. The other four targets have static download checks and runner-local mock evidence only. Discard the temporary roots after testing and repeat the whole build for fresh evidence.

## Disposable fixture signing

[Claim #85](https://github.com/wjhuang88/talos-plugins/pull/85) assigned [decision 009](../decisions/009-computer-fixture-signing.md) to wjhuang88 / Codex. The [signed fixture receipts](#signed-fixture-receipts-on-2026-12-18) release this assignment. Retain [#77's unsigned evidence](#fixture-receipts-on-2026-12-17), all three native build jobs and the original [ownership split](#handoff-on-2026-12-16).

1. Provide a locked Rust packaging command and a read-only CI job that consume the three tested fixture builds from one commit. Verify each original TBND against its tested inputs. Generate the matching synthetic upgrade and one disposable, four-role repository. Document the exact command, inputs, expiry, file set and failure recovery in [the README](../../README.md) and [the helper guide](../../computer/README.md).
2. Exercise missing and changed inputs, substituted build or target, wrong versions, file limits, malformed metadata, incorrect signatures, expired roles and existing output. Include positive checks for all targets, independent fresh roots, deterministic package bytes and coexistence with the language and author tools. Run pinned format, strict Clippy, locked tests, governance and its fixtures. Review changes to the common package path for regressions.
3. Download the three unsigned and six signed packages from CI. Verify run, commit and digests. Compare the three originals. Require offline checks by Talos and the candidate Test Kit. Use an isolated matching host for inactive installation, upgrade and rollback. Record the verified revisions, root digest, package digests and platform limits. Obtain independent security, technical and API review, CI and a separate maintainer decision before merging the implementation.
4. Release this assignment after recording the result. Leave #10 open for platform-specific backends, device and recovery receipts, production signing and release, and the coordinated producer switch. No packaged executable may run in this rehearsal. Keep the official download route with [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Signing rehearsal on 2026-12-18

The input review found that a Windows hard link could still name a regular file. The signer checks link counts on the opened handles for both archives and build records. The Windows packager uses [winapi-util 0.1.11](https://docs.rs/winapi-util/0.1.11/winapi_util/file/struct.Information.html#method.number_of_links) under MIT because [Rust 1.99.0](https://doc.rust-lang.org/1.99.0/std/os/windows/fs/trait.MetadataExt.html#tymethod.number_of_links) exposes the Windows count only on nightly. Revisit when the standard API stabilizes. The dependency stays outside the helper, guest and Talos runtime. All three native jobs test refusal of an extra hard link.

[Assignment #85](https://github.com/wjhuang88/talos-plugins/commit/e5b7a8fab5ca54f6793bd8c3ae2648b763dcf6a7) took effect before implementation. The [signing command](../../computer/README.md#sign-a-test-repository) takes three independent job records and the original unsigned packages. In a local rehearsal, reconstructing the records from [run 49997681246](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681246) at `4ab47105` reproduced the three original packages. The six targets passed static inspection with [Talos a205cd56](https://github.com/wjhuang88/talos/commit/a205cd56c9dd4722d629b09f6467440068fddbaf) and the [Linux Test Kit](https://github.com/wjhuang88/talos/actions/runs/50074035982). With a temporary store, no network and an empty executable search path, the Linux GNU host selected its own target, installed it inactive, upgraded and rolled back. Portable mode, an incorrect pin, changed bytes and crossed approvals were refused.

The rehearsal used a fresh test root with SHA-256 `e2dd3b10bbb5f9652845bc7a3740b8cb535967a6cf470b8d3865f8aab8afb374`. The Windows and macOS checks were static. The following record covers the subsequent CI downloads.

### Signed fixture receipts on 2026-12-18

[PR #87](https://github.com/wjhuang88/talos-plugins/pull/87) at `97ce3c77ac7e9dfaf8b965c25cdd9a61328fdcbd` passed [independent review](https://github.com/wjhuang88/talos-plugins/pull/87#issuecomment-7812911638) and all nine checks. The [maintainer decision and merge](https://github.com/wjhuang88/talos-plugins/commit/20959cb3bfd974eaa04ef6bb61dead15c45de0b1) preserved tree `8ff5cff28c67020738876a48e6578ebb16eb75ef`. This releases only the signing assignment under [#85](https://github.com/wjhuang88/talos-plugins/pull/85).

[Computer run 50102376679](https://github.com/wjhuang88/talos-plugins/actions/runs/50102376679), attempt 1, produced three unsigned archives and a signed test repository. Each 0.1.0 matched its original archive byte for byte. Each synthetic 0.1.1 kept the same simulated helper. The four role signatures, metadata links, expiry and target records matched the [independently checked downloads](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7813307727). The disposable root SHA-256 for this run was `f4a85818f94cdcefcd576efa01c8883658097432b5522e62b78f68b92441af8e`. Never reuse this root for a later run.

| Target | 0.1.0 TBND SHA-256 | 0.1.1 TBND SHA-256 |
|---|---|---|
| `aarch64-apple-darwin` | `f5442d2ede34acaf752d99078e8b88a822e3491df14ea019026608e197cbf676` | `349e39545997a3a197429c033763f32cb4159965958f9f1ffe47ed23ebd024bf` |
| `x86_64-pc-windows-msvc` | `ecc1289af900c29314522477667aeee81a0f388c72cc5f0f2672bde2bd28e78d` | `7ed4220c95742e2d9926f12d93261939c235643f189966c0abd75a4ae5adb188` |
| `x86_64-unknown-linux-gnu` | `8916b4c6c7422e4fbcc7e3495f710356e1736f62003375d4de7292d75fb09adf` | `37c1983aea319a2413af88cd76e28e12b0ab1883e17965a6d099308769da8a23` |

[Talos a205cd56](https://github.com/wjhuang88/talos/commit/a205cd56c9dd4722d629b09f6467440068fddbaf) and the [candidate Linux Test Kit](https://github.com/wjhuang88/talos/actions/runs/50074035982) returned matching static reports for all six packages. The isolated Linux x86_64 GNU host selected its own target offline, installed 0.1.0 inactive, upgraded to 0.1.1 and rolled back. It rejected changed bytes, a different root, crossed approvals and portable mode. Windows and macOS received static checks only. No downloaded helper ran.

The [language run](https://github.com/wjhuang88/talos-plugins/actions/runs/50102376775) passed the 20-file comparison, four positive and ten negative single-language checks, and offline upgrades and rollback for Rust and Python. Keep [#10](https://github.com/wjhuang88/talos-plugins/issues/10) open for platform features and notices, device and recovery evidence, production signing and release, and coordinated cutover. Retain both producers.

## Fixture packaging

Under [claim #77](https://github.com/wjhuang88/talos-plugins/pull/77), wjhuang88 / Codex delivered the [test-only producer](../decisions/007-computer-fixture-package.md), its CI and documentation. The [import](#standalone-import-on-2026-12-17) was the starting point. Preserve the standalone helper, protocol fixtures and all existing checks.

1. In a clean checkout build the [helper](../../computer/) with Rust 1.99.0 and `cargo build --locked --release --no-default-features` in its workspace. Verify that exact executable against `v1/request.json` and `v1/success.json` before packaging. This test may run the local build only. Keep device access out of CI.
2. Add `cargo run --locked -p talos-plugin-package -- computer-fixture TARGET HELPER OUTPUT.tbnd` at the repository root. Produce a deterministic archive for the exact runner target, include the applicable license and notices, and report its byte count and SHA-256. Reject an unsupported target, empty or oversized input, link, non-file, invalid extension and existing destination. Test that packaging reads the helper as data. Document the complete commands in both [README](../../README.md) and [helper guide](../../computer/README.md).
3. On Linux, Windows and macOS, compare two fresh packages of the same input. Independently check the frame, manifest, paths and bytes against the tested binary and license sources before uploading a test artifact. Include mismatched bytes, target, trailing data and damaged archive controls. Record the source commit, toolchain, target, helper and package digests. Exercise the producer and locked tests when packaging inputs change. Retain the portable language checks.
4. Download each CI artifact, check the reported digests and compare the complete reports from Talos and the standalone Kit in isolation. Reject a different target and preserve refusal by the portable commands. Record both tool revisions and the actual result for each target here. Require independent technical and security review and a separate maintainer decision for the implementation. Release only this assignment after acceptance.

Keep #10 open for the actual platform features and their notices, signing, device receipts, installation, recovery, rollback and the coordinated switch. On regression withdraw the test artifact and revert the packaging change. Keep the [Talos producer](https://github.com/wjhuang88/talos/tree/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/plugins/computer) and both repositories' existing checks.

### Local packaging checks on 2026-12-17

[Claim #77](https://github.com/wjhuang88/talos-plugins/pull/77) took effect at [631fcf8c](https://github.com/wjhuang88/talos-plugins/commit/631fcf8cbc4fb183653cced903788ba596c286bd) after [independent review](https://github.com/wjhuang88/talos-plugins/pull/77#issuecomment-7797681558) and a [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/77#issuecomment-7797778724). The [producer](../../README.md#package-the-simulated-computer-helper) shares TBND framing with the language packager. Its test identity, helper and notices are separate. The [CI script](../../scripts/test_computer_fixture.py) tests the compiled bytes and checks the resulting file against the no-default-features inputs.

On Linux x86_64 GNU, the v1 release fixture and its archive matched across two checkout and Cargo cache paths with Rust 1.99.0. The 664,680-byte helper had SHA-256 `cf5e8ce34959824ffd178581907af30eda6d1b3296832abb106e19579eb60def`. The 278,767-byte TBND had SHA-256 `b9939e1dce98806a84356278303acc661aba640b4c2f2b1895bab90ba5e39327`. The seven normal dependencies excluding procedural macros matched across the three target graphs. The [notices](../../package/COMPUTER-FIXTURE-NOTICES.txt) use the MIT texts from their locked crate archives.

The CLI built at [Talos 986fa070](https://github.com/wjhuang88/talos/commit/986fa0705bb1e0eb3ede31fc63028ba314099e66) and the [Linux musl candidate Kit](https://github.com/wjhuang88/talos/actions/runs/49974894120/artifacts/17080835527) gave identical static reports offline with an empty PATH. Both refused mismatched targets, corruption and trailing bytes. The language commands refused the native file. See the [separate download checks](#fixture-receipts-on-2026-12-17) and the [operator procedure](../../computer/README.md#package-the-fixture).

### Fixture receipts on 2026-12-17

[#78](https://github.com/wjhuang88/talos-plugins/pull/78) merged `1f39eb6069b8109750de694fa9d1e3f9547d1668` as [4ab4710523739b27f798f6f5d8f614f892b6ed42](https://github.com/wjhuang88/talos-plugins/commit/4ab4710523739b27f798f6f5d8f614f892b6ed42) after [technical and security review](https://github.com/wjhuang88/talos-plugins/pull/78#issuecomment-7798026440) and the [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/78#issuecomment-7798121148). The merge matched the reviewed tree `da5509e621f5bd6a2f9a18e2f3b54a16aa0947f6`. This releases only the [#77](https://github.com/wjhuang88/talos-plugins/pull/77) assignment.

[PR CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49996711065) and [main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681246) used Rust 1.99.0. Each runner tested its own release helper against v1 without a desktop. Two packages of the same input were identical. The independent decoder compared each entry with the tested helper, project license and seven dependency notices. The following byte counts and SHA-256 values belong to the helper and the unsigned TBND inside each CI download.

| Run | Target | Helper bytes | Helper SHA-256 | TBND bytes | TBND SHA-256 |
|---|---|---:|---|---:|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/49996711065/artifacts/17089378983) | `x86_64-unknown-linux-gnu` | 664840 | `b1b328d5dd4a5d703a590522013f1165d1d0e60fcf8946abefa209efd1c3ec0b` | 278770 | `8916b4c6c7422e4fbcc7e3495f710356e1736f62003375d4de7292d75fb09adf` |
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/49996711065/artifacts/17089047951) | `aarch64-apple-darwin` | 611056 | `43fceb0170d6a9622e4d9c78c7a27deaeaf799f19f23ef15582028fb12b45116` | 248883 | `f5442d2ede34acaf752d99078e8b88a822e3491df14ea019026608e197cbf676` |
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/49996711065/artifacts/17089119980) | `x86_64-pc-windows-msvc` | 295424 | `4eeca959229e1c2b555080ebe28d8dadc4b9ab33d6fdf256e9d2ccd3f429d163` | 154580 | `7150e465c1ee7618fb84bf3872ca50b3278ca5a90eb20c9e0f4f6d3f1ef1c15a` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681246/artifacts/17089857886) | `x86_64-unknown-linux-gnu` | 664840 | `b1b328d5dd4a5d703a590522013f1165d1d0e60fcf8946abefa209efd1c3ec0b` | 278770 | `8916b4c6c7422e4fbcc7e3495f710356e1736f62003375d4de7292d75fb09adf` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681246/artifacts/17090156529) | `aarch64-apple-darwin` | 611056 | `43fceb0170d6a9622e4d9c78c7a27deaeaf799f19f23ef15582028fb12b45116` | 248883 | `f5442d2ede34acaf752d99078e8b88a822e3491df14ea019026608e197cbf676` |
| [Main](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681246/artifacts/17089872734) | `x86_64-pc-windows-msvc` | 295424 | `ac153a0abe82218244f82f9de2819fe6e45c1272178e346513ca9bb0e2038dc2` | 154581 | `21a75cb8620c230c7124ce7647e8c2a144cec48118fa9def498a34b1439fa779` |

The Linux and macOS packages matched across runs. The Windows helper differed by 47 bytes in the Rich header, COFF and debug timestamps and CodeView identifier. Keep each build's own digest. Rebuilding a helper can change the input to the packager.

All six downloads matched their respective upload records. The [CLI and candidate Kit](#local-packaging-checks-on-2026-12-17) at `986fa070` returned identical static reports on Linux with networking disabled and an empty PATH. CLI SHA-256 was `d28d555266a069886f7d68f167ae59c9d53523e4adb4bd04a52ff09533c0a77b`. Kit SHA-256 was `a3a4b27e291720f0bcdd47dc0d62a4c9ec9c993391b0e0b9cceb0e0d11749faa`. Both rejected wrong targets, altered payloads, truncation and trailing data without writing to the private home. The earlier and current Kits rejected each native file in the language commands. No downloaded helper ran.

[PR](https://github.com/wjhuang88/talos-plugins/actions/runs/49996711074) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/49997681325) language checks passed. All 20 files per run matched the corresponding sizes and digests. The eight development files and four targets matched across runs. Eleven workflow scenarios per run used a real candidate Kit with simulated tag and download responses. Keep the [release pin](../../.github/testkit-release.json) empty until publication. [#10](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7798222997) retains the platform, device and release work above.

## Standalone import on 2026-12-17

[PR #74](https://github.com/wjhuang88/talos-plugins/pull/74) merged as [ca68be18](https://github.com/wjhuang88/talos-plugins/commit/ca68be18b7d2865a30cc546200601f490fb2a280) after [independent review](https://github.com/wjhuang88/talos-plugins/pull/74#issuecomment-7777842572) and a [maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/74#issuecomment-7778364958). The merge preserved the reviewed tree of `b8d756da`. A fresh clone without a Talos checkout passed the Linux workflow commands and the independent language workspace tests.

[PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/49844334522) and [main checks](https://github.com/wjhuang88/talos-plugins/actions/runs/49849515119) ran the deterministic fixture on Linux, Windows and macOS. Linux also tested X11 and AT-SPI adapters. Windows checked UI Automation and the nested probe. macOS checked Accessibility and compiled the Swift probes. These jobs use no interactive desktop. Keep #10 open for device receipts, notices, signed delivery, installed recovery and rollback. The Talos helper and its CI stay in place.

Claim [#72](https://github.com/wjhuang88/talos-plugins/pull/72) took effect at `c3c310bc`. The [import](https://github.com/wjhuang88/talos-plugins/commit/f384938dd0d56d62cc81e238a8a7a9c2a1ed9293) preserves the 53 file paths, modes and blobs from [Talos 41755820](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/plugins/computer). [Talos 83223fce](https://github.com/wjhuang88/talos/tree/83223fceeb02e70bb338ec3d0901547ad38af40f/plugins/computer) has the same tree and v1 fixtures. The project licenses match. Only the [guide](../../computer/README.md) inside that tree changes after import. The [workflow](../../.github/workflows/computer.yml) uses a separate locked workspace.

On Linux x86_64 GNU with Rust 1.99.0, `CARGO_INCREMENTAL=0` and `CARGO_PROFILE_DEV_DEBUG=0`, the fixture SHA-256 was `7c42d947ba20e7cf7feb666e312c42b33a975d963fdabbbf0fe219e1f3b734e0`. With no network, display or tools on PATH, the Talos SDK example at `83223fce` enumerated the fixture, focused window 2 and rejected window 3 as stale. Thirteen default tests and ten Linux adapter tests passed. Windows MSVC UIA and macOS ARM64 AX cross-checks passed. The AX graph includes both historical dependencies through `accessibility 0.2.0`. Rust reported a future compatibility warning for `block 0.1.6`. See the [notice review](#recheck-the-53-source-paths) before distributing binaries.

## Handoff on 2026-12-16

At [Talos 41755820](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/plugins/computer), all 53 paths still match the source tree above. The helper and host v1 fixture trees both match `972c36d882dee84dec060ce4f8ca3f3f613b1f21`. Start #10 from this existing implementation after a receiving claim. The default helper runs a deterministic desktop. A passing fixture establishes protocol compatibility only.

This repository takes ownership of the helper, private platform adapters, backend tests, native qualification, build CI and per-target release artifacts. Talos keeps the public SDK and wire contract, permission checks, process supervision, session recovery and installed application tests. Agree on the source revision with [COMPUTER-001](https://github.com/wjhuang88/talos/issues/1192) before export. Switch the producer once, after equivalent CI and device results, installed recovery and a verified rollback release. Retire the old helper and duplicate producer jobs together.

| Source under Talos plugins/computer | Receiving disposition and acceptance |
|---|---|
| Cargo.toml, Cargo.lock, rust-toolchain.toml, .gitignore, README.md | Keep the pinned workspace and original qualification history. Adapt the README to distinguish standalone commands from the host SDK example. |
| src/, examples/ | Receive helper sources, platform backends, local tests and the niri and X11 examples. Verify locked builds and tests independently on the advertised platforms. |
| v1/request.json, v1/success.json, v1/error.json | Keep local inputs for the deterministic helper. Compare them with the host-owned SDK contract in the domain review before cutover. Talos retains its public contract and computer_helper_interop example. |
| qualification/linux/ | Carry the X11, niri and AT-SPI probes and replay scripts. Record display environment, target identity, granted permissions and observed results for each supported backend. |
| qualification/macos/ | Carry Swift AX/window probes, paired_pixels.rs and the README. Replace the host CI compilation step with plugin CI and retain device evidence for authorized accessibility and capture operations. |
| qualification/windows/ | Include the nested UIA workspace and lockfile, PowerShell drivers, WGC manifest, source and xcap lockfile. Record native UIA and capture results. Keep [Windows cleanup #1267](https://github.com/wjhuang88/talos/issues/1267) visible at handoff. |
| qualification/semantic/ | Keep the replay harness with backend qualification. Compare outcomes with versioned host fixtures. |

After an effective receiving claim, verify the exported tree in isolation with `cargo test --locked --no-default-features` and `cargo run --locked --quiet < v1/request.json` from the helper root. The prior Linux export passed 13 fixture tests. Native platform receipts, signed artifacts and host recovery remain open. The host must independently read the target after a lost write receipt, observe one dispatch across reconnect, reject stale references and run a delivered-receipt control. Link both source revisions and the verified rollback release before retiring the previous producer.

## Recheck the 53 source paths

At [Talos 3f654982](https://github.com/wjhuang88/talos/tree/3f65498286add0d4b50859c1edcde2fa65a74a46/plugins/computer) the tree still matches the baseline above. Replace only the prefix `plugins/computer/` with `computer/`. Each row lists the files directly in that directory. Check the unmodified tree before adapting the README.

| Relative directory | Files |
|---|---|
| `.` | `.gitignore`, `Cargo.lock`, `Cargo.toml`, `README.md`, `rust-toolchain.toml` |
| `examples/` | `niri_inventory.rs`, `qualify_x11_capture.rs` |
| `qualification/linux/atspi/` | `ancestry-niri.sh`, `ancestry.py`, `ancestry.sh`, `probe.rs`, `replay.sh`, `same-app.py` |
| `qualification/linux/` | `capture.c`, `capture.sh`, `listener.c`, `niri.sh`, `probe.py`, `replay-helper-capture.sh`, `replay.sh`, `run.sh` |
| `qualification/macos/` | `README.md`, `check-ax.swift`, `paired_pixels.rs`, `replace-ax.swift`, `replay-ax.swift`, `replay-window.swift` |
| `qualification/semantic/` | `replay.py` |
| `qualification/windows/` | `replay-wgc.ps1`, `wgc_pixels.manifest`, `wgc_pixels.rs`, `xcap-0.9.11.lock` |
| `qualification/windows/uia/` | `Cargo.lock`, `Cargo.toml`, `README.md`, `replay-uia.ps1` |
| `qualification/windows/uia/src/` | `main.rs` |
| `src/` | `atspi.rs`, `lib.rs`, `macos.rs`, `main.rs`, `native_session.rs`, `niri.rs`, `semantic_binding.rs`, `windows.rs`, `x11.rs` |
| `src/atspi/` | `inventory.rs` |
| `src/x11/` | `bounded_stream.rs`, `connection.rs`, `target.rs` |
| `v1/` | `error.json`, `request.json`, `success.json` |

Run these read-only checks from the Talos checkout. The first line of output must match the source tree above. The two v1 trees must both be `972c36d882dee84dec060ce4f8ca3f3f613b1f21` for executor protocol `talos.computer.executor/v1`. Stop and reconcile changes with [#1192](https://github.com/wjhuang88/talos/issues/1192) before importing a newer revision.

```sh
git rev-parse HEAD:plugins/computer HEAD:plugins/computer/v1 HEAD:crates/talos-core/tests/fixtures/computer/v1
git ls-tree -r HEAD:plugins/computer
```

Keep Rust 1.99.0 and the [three recorded lockfile digests](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7710813824). The macOS and Windows capture probes use the same xcap 0.9.11 qualification lock. Review the [dependency inventory](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7739319523) under [decision 001](../decisions/001-project-license.md). Confirm the historical MIT notices for `block 0.1.6` and `malloc_buf 0.0.6` before distribution. Preserve the project license alongside the standalone source.

## Native evidence to carry forward

The [host CI step](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/.github/workflows/ci.yml#L155) compiles changed Swift probes on pull requests. Keep that check until a receiving run demonstrates equivalent coverage. For each advertised operation record the source revision, binary digest, platform, session, target identity, permission state and independent result. Use disposable consenting sessions.

| Platform | Standalone results and limits | Required at handoff |
|---|---|---|
| [Linux](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/backlog/active/COMPUTER-001-F-linux-backend.md) | The [support matrix](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/plugins/computer/README.md#linux-qualification-matrix) records Xvfb capture and nested niri focus. The niri capture attempt delivered no frame. | Retain the two-window focus race and GTK AT-SPI controls. Record actual compositor and session versions. Full GNOME Shell, Plasma and COSMIC Wayland sessions remain untested. |
| [macOS](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/backlog/active/COMPUTER-001-E-cua-backend.md) | [Accessibility withdrawal](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7608101396) refused the pending write. [Screen Recording withdrawal](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7580039595) stopped at window revalidation before a second capture. | Record launcher identity, scale and both grants separately. Preserve the [logout control](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7611866321) and distinguish zero new images from a measured capture API refusal. |
| Windows | [UIA](https://github.com/wjhuang88/talos/pull/1264#issuecomment-7592235975) reproduced a completed write with a lost receipt. The [cross-integrity test](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7614530102) stopped before SetValue. [WGC](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7614329210) exercised two overlapping windows. | Record build, DPI, session and process integrity. Preserve the unrelated window's unchanged value. Real logoff and cross-session cleanup remain deferred under [#1267](https://github.com/wjhuang88/talos/issues/1267). |

[Host composition](https://github.com/wjhuang88/talos/blob/3f65498286add0d4b50859c1edcde2fa65a74a46/docs/backlog/active/COMPUTER-001-G-product-composition.md) still needs installed execution through the reviewed carrier. Preserve [the recovery control](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7591964538) when repeating these tests with signed platform artifacts.

## Standalone workspace and CI

The [manifest at the handoff](https://github.com/wjhuang88/talos-plugins/blob/7a2bd277229ae7e69a054e6024a6811cd134199d/.agent-governance/manifest.toml) records wjhuang88 / Codex and #72 for the released assignment. The following acceptance criteria apply to the [import above](#standalone-import-on-2026-12-17).

Start from [Talos 41755820](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/plugins/computer). A clean checkout of this repository must build the helper and answer a fixture request without a Talos checkout, display or desktop grant. The [isolated export](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7768128656) establishes a baseline for comparison.

1. Confirm the source tree with [COMPUTER-001](https://github.com/wjhuang88/talos/issues/1192). Compare every path, mode and blob with the source tree before editing the README. Verify [the host fixtures](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/crates/talos-core/tests/fixtures/computer/v1) and the local v1 tree against `972c36d882dee84dec060ce4f8ca3f3f613b1f21`. Reconcile any drift with the current platform owners. Preserve the lockfiles, toolchain, [project license](../decisions/001-project-license.md), upstream notices and qualification history. Check the [dependency inventory](https://github.com/wjhuang88/talos-plugins/issues/10#issuecomment-7739319523) before distributing binaries. The notices for `block 0.1.6` and `malloc_buf 0.0.6` still need confirmation.
2. Keep `computer/` independent of the language workspace. From that directory run `cargo test --locked --no-default-features` and compare the JSON from `cargo run --locked --quiet < v1/request.json` with `v1/success.json`. Run `cargo test --locked --features x11,atspi --lib` on Linux. Check the `windows-uia` feature and separate UIA probe on Windows. Check the `macos-ax` feature and compile the Swift probes on macOS. Use locked Cargo commands throughout. Keep desktop interaction out of ordinary CI.
3. Document the standalone commands in the root and helper READMEs. Test the host SDK example separately against this build. Record both revisions, helper SHA-256, CI results, fixture focus and stale-reference refusal here. Keep developer probes separate from Talos runtime requirements.
4. Retain the existing Talos producer and checks. On regression revert the receiving change. Release this assignment after review of the independent build and SDK evidence.

Keep #10 open for native device receipts, dependency notices, signed packages, installed recovery and the producer switch. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) retains the carrier and installation. The host keeps its public API, authorization and integrated acceptance. This assignment excludes changes to platform behavior, host code, production signing and releases.
