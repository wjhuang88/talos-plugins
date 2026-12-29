# Language source extraction

Status: Complete

Completion Commit: 5cb96f91d93e603fd84ef476d44d6262049ab121

Receiving issue: [#4](https://github.com/wjhuang88/talos-plugins/issues/4). Host owner: [language composition](https://github.com/wjhuang88/talos/issues/616).

The receiving slice covers the two language guests, shared guest library, packager, standalone workspace, author instructions and producer CI. Use host source revision f46e3d0596c042d8b94bfba804a177fec1b55c1b and the existing explicit WASM ABI. Copy applicable license information and record the provenance of both symbol modules. Build each guest independently with the pinned toolchain, run locked tests and lint, then package the exact bytes. Validate from a fresh clone and retain CI evidence and checksums here.

[Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns host consumption and final removal of the duplicate producers. [Trust and signing](https://github.com/wjhuang88/talos/issues/1447) and [distribution platforms](distribution-followup.md) remain deferred independently of the migration.

## Current language handoff

For a host containing [Talos #1579](https://github.com/wjhuang88/talos/pull/1579), use the
[regular Rust and Python 0.3.2 releases](../releases/languages-0.3.2.md)
under [#205](regular-languages.md). The [index](../releases/index.md)
lists the retained previews separately. This earlier migration and its
controls used the original 0.3.0 files.

[Issue #4](https://github.com/wjhuang88/talos-plugins/issues/4) is complete. [Claim #6](https://github.com/wjhuang88/talos-plugins/pull/6) closes with the producer transfer in [Talos #1451](https://github.com/wjhuang88/talos/pull/1451) at [56b45f39](https://github.com/wjhuang88/talos/commit/56b45f39cbb36f14336d3860eb6c740c4685838a). [Talos #616](https://github.com/wjhuang88/talos/issues/616) still owns grammar parity, built-in retirement and footprint decisions.

The migration used the [original direct installation commands](https://github.com/wjhuang88/talos/blob/56b45f39cbb36f14336d3860eb6c740c4685838a/docs/reference/LANGUAGE-DOWNLOAD.md#add-a-github-release) with a build containing [56b45f39](https://github.com/wjhuang88/talos/commit/56b45f39cbb36f14336d3860eb6c740c4685838a). The published v0.12.0-preview.2 CLI predates these commands. This repository owns the guests, shared code, packaging, attribution, producer CI and GitHub Release attachments. Talos retains the installer, ABI, permissions, WASM isolation, Test Kit and host consumers.

At [90697170](https://github.com/wjhuang88/talos-plugins/tree/90697170abd34de8a2866a201301fe59e409de86) a clean Linux export with no network or host checkout used Rust 1.99.0 and Ubuntu LLVM 21.1.8. The individual Rust and Python suites passed five and six tests respectively. Both single-language builds matched the ordinary 0.3.2 files in [main artifact 17453772767](https://github.com/wjhuang88/talos-plugins/actions/runs/50837095698). The independent archive check and pinned Linux Kit checked each example, development directory and TBND. Python is a development tool here. Users of the direct download need only Talos.

The host [CI](https://github.com/wjhuang88/talos/actions/runs/50849459935) and [five Kit targets](https://github.com/wjhuang88/talos/actions/runs/50849461060) passed. The Linux Kit from that run checked both public 0.3.0 files, both ordinary 0.3.2 files and their two directories offline. On Linux x86_64, 44 CLI sessions covered both installation orders and print, pipe, inline and RPC. Another 13 ran with no external network. A terminal test cancelled, retried, installed both languages and verified both bindings after restart. [Host acceptance](https://github.com/wjhuang88/talos/blob/56b45f39cbb36f14336d3860eb6c740c4685838a/docs/backlog/active/PLUGIN-002-AE-direct-releases.md#candidate-on-2026-12-22) replaced one package at a time, checked five mixed-version states, restored the originals and retained all six host consumer checks. No second public release or publisher setup was required.

[Build and check one language](../../README.md#build-and-check-one-language) without a Talos checkout. For the 2026-12-21 migration use just the versioned [Rust](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-rust-v0.3.0/c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210.talos-language-rust-0.3.0-portable.tbnd) or [Python](https://github.com/wjhuang88/talos-plugins/releases/download/bundle-talos-language-python-v0.3.0/fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645.talos-language-python-0.3.0-portable.tbnd) 0.3.0 TBND. Each direct HTTPS request followed one GitHub redirect and returned HTTP 200. Rust returned 535,922 bytes and Python 430,942 bytes. Both matched the [published archives](../releases/language-0.3.0.md) byte for byte. The filename prefix is part of the existing asset name. This path does not authenticate the publisher.

[PR #145](https://github.com/wjhuang88/talos-plugins/pull/145) merged at [5cb96f91](https://github.com/wjhuang88/talos-plugins/commit/5cb96f91d93e603fd84ef476d44d6262049ab121). All nine jobs passed on the [candidate](https://github.com/wjhuang88/talos-plugins/actions/runs/50769201271) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50770825983). Both builds matched the two plain 0.3.2 inputs below. The host used these ordinary builds for replacement and restored the public 0.3.0 files. At that point 0.3.2 was unpublished. The earlier five-platform installed checks used the original signed CLI. The following historical plans and receipts describe those clients and the producer before transfer.

### Portable 0.3.2 build inputs

[Claim #144](https://github.com/wjhuang88/talos-plugins/pull/144) reached main at [122b9a06](https://github.com/wjhuang88/talos-plugins/commit/122b9a06df7bcc1b48c99e390c058245175f2c0a). The language build stays under #6. For the [two-version previews](github-releases.md#two-version-language-previews), change only the two package versions in the producer. Skip 0.3.1 because it was a synthetic upgrade. Keep 0.3.3 for disposable CI only.

The local locked build from a clean export with Rust 1.99.0 and Ubuntu Clang/LLVM 21.1.8-6ubuntu1 produced these unsigned TBND inputs. The [independent decoder](../../scripts/check_language_set.py) checked both versions against the same WASM, license and notices. Comparing each archive with the public 0.3.0 download found exactly one changed byte in the manifest version and identical compressed data. There is no change in language behavior.

| Guest | Bytes | 0.3.2 TBND SHA-256 |
|---|---:|---|
| Rust | 535922 | `e92bb289b152ca83adb4cc36d50564aacb7f1a882fcd257b0252679dc6050d47` |
| Python | 430942 | `8c92eaaaf6636b1a3062709af1c82d11f43a0ae9bfa1be334837523bf7189933` |

The locked workspace and individual guest suites, strict Clippy, formatting, archive and notice tests, nine offline Kit inputs and both rehearsal layouts passed. The [original module hashes](../releases/language-0.3.0.md) still match. Developer signing is deferred. The opt-in public CI step still checks the original two previews. The actual release, rollback and host switch require separate evidence.

### Four entry points on five targets

[#143](https://github.com/wjhuang88/talos-plugins/pull/143) merged at [80ae63c4](https://github.com/wjhuang88/talos-plugins/commit/80ae63c48f3cfc0f1c9e93113c750583d4e2f669). After rechecking both developer grants and all ten public files, we ran the [public check](../language-ci.md#check-the-public-030-previews) with the [five pinned CLI binaries](../../.github/computer-hosts.json). Only the manual run below used public downloads. Both [0.3.0 previews](../releases/language-0.3.0.md) passed on Linux and macOS x86_64 and arm64 and Windows x64.

In each installation order, print, pipe, inline and RPC checked inactive, explicit, saved and bypassed selections. Five extra print sessions checked that explicit use did not persist, preparation left both inactive, restart resumed saved choices and forgetting each language removed only its own dispatch. The [probe](../../scripts/check_published_languages.py) checked 42 sessions and 76 guest calls per target across both orders. Go remained built in.

All nine jobs passed on the first attempt of each run. The build records below cover the disposable inputs. We checked all 20 files per run against the three downloaded archives, reproduced the eight development files and four TBND files from the reviewed tree, and checked nine inputs per run with the pinned Linux Kit offline.

| Run | Build record SHA-256 |
|---|---|
| [pull_request](https://github.com/wjhuang88/talos-plugins/actions/runs/50756576949) | `a1c28293fda81b896740a925abf650a92819fceefde7fd360fb560a9e558af9e` |
| [push](https://github.com/wjhuang88/talos-plugins/actions/runs/50759403200) | `c5d4e4d5c8a120beea5e17edceaafb2d831268eb3f75cc791a4fdcd7bab804e6` |
| [workflow_dispatch](https://github.com/wjhuang88/talos-plugins/actions/runs/50759973116) | `bb402242c006e89caea2310d5d413e01ce686107872092fade5a0ce58def872b` |

The synthetic upgrades in those records cannot qualify a public rollback. Keep the original host producer until the [two-version check](github-releases.md#two-version-language-previews) and replacement coverage pass. Interactive coverage outside Linux remains separate.

### CLI entry points for installed languages

At [ef1a2b45](https://github.com/wjhuang88/talos-plugins/commit/ef1a2b454adc4f75ae1180ba837c9941e0781192) there are no numbered active, review, planned or blocked iterations. Keep the [other assignments](../BOARD.md) unchanged. Continue [#4](https://github.com/wjhuang88/talos-plugins/issues/4) under [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6) for producer CI. The earlier five native runs checked print mode. Pipe, inline and RPC had separate Linux evidence. Test all four entry points on each existing runner using the [pinned CLI](../../.github/computer-hosts.json). Check both orders with inactive, explicit, saved and one-run bypass choices. Keep [Talos #616](https://github.com/wjhuang88/talos/issues/616) responsible for host behavior.

On Linux x86_64, the [entry point checks](../language-ci.md#check-four-cli-entry-points) used the 20 files and two upload receipts from [50719890055](https://github.com/wjhuang88/talos-plugins/actions/runs/50719890055). The build record SHA-256 was `55c7ffbf45f725ffe1e9719e50d82eab8af980452e9bd03775aa4962829791ee`. A network-isolated run with the pinned v0.12.0-preview.2 CLI and loopback model observed 46 processes and 100 guest calls across both orders. The upgrade and rollback cases use disposable candidates. Separately, after independent grant and release checks, both [public previews](../releases/language-0.3.0.md) passed the four entry points with live GitHub downloads in temporary profiles. The public check remains manual. Neither preview has a public predecessor.

Review the native jobs, uploaded bytes, public checks and [handoff](#current-language-handoff) before recording acceptance. On regression keep the earlier evidence and producer jobs. Do not qualify a failed mode or infer interactive TUI or device coverage. Host replacement, real rollback and release remain separate.

### Public installation on 2026-12-21

[PR #141](https://github.com/wjhuang88/talos-plugins/pull/141) merged at [9da6c8a8](https://github.com/wjhuang88/talos-plugins/commit/9da6c8a86759d86cc54cd3de0e59127d6b12890c). The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50716587319) and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50717681504) checks exercised disposable candidates. Only the [manual run 50718339172](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172) enabled `public_previews`. All nine jobs passed on attempt 1. Each job below ran the additional public step and matched the [CLI pins](../../.github/computer-hosts.json) from Talos `bd9248f79a5dab4fd004543553781aefd23b33de`.

| Target | Job | CLI executable SHA-256 |
|---|---:|---|
| `aarch64-apple-darwin` | [156505994419](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172/job/156505994419) | `4da45b16821a872d7f0997c42fce0e926e18081c74927ad117a5bbb8a505c4d9` |
| `aarch64-unknown-linux-musl` | [156505994428](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172/job/156505994428) | `435cb8b2d7333c4e1d85467a97c3fe4b3d6d1eb7a3f5f4f39dea4839f430b65b` |
| `x86_64-apple-darwin` | [156505994544](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172/job/156505994544) | `8428f90652f27064359a0d11a53afab5797e28d110f067dd3b7c10d6e9bcc035` |
| `x86_64-pc-windows-msvc` | [156505994659](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172/job/156505994659) | `5bc2c7f2124e73eaba8ac07b67f5c9d7d68bc19b89ad398d2036fd6568a94608` |
| `x86_64-unknown-linux-musl` | [156504661189](https://github.com/wjhuang88/talos-plugins/actions/runs/50718339172/job/156504661189) | `cf3f43247927003433ae56a7e833f5a215ca8c90757b13b73321c360759a5a5c` |

On each target the [public check](../../scripts/check_published_languages.py) downloaded and installed the exact [Rust](../releases/language-0.3.0.md#rust) and [Python](../releases/language-0.3.0.md#python) releases in both orders. Each order ran nine fresh `--print` sessions. The explicit choice, saved restart and restart after bypass each dispatched four symbol calls to the two guests. Forgetting one language left two calls to the other. The five remaining sessions dispatched none. Go stayed built in throughout. That gives 28 verified guest calls per target across 18 sessions. The model ran on loopback.

The same workflow built separate CI candidates. The build record SHA-256 was `75bcd0229ed3303dde1180d5bf199e46f7eef71832599f898f72f354498bb03c`. The three downloaded archives matched their GitHub digests and all 20 recorded files passed verification. The [pinned Linux Test Kit](../../.github/testkit-release.json) checked nine inputs offline. The upgrade and rollback used synthetic 0.3.1 packages with disposable roots. Neither public release has a predecessor.

A separate network-isolated Linux x86_64 check used copies of the two installed public packages and the same published CLI with an empty PATH, read-only OS certificates and a loopback model. Both orders covered `--print`, piped input, inline, RPC and the TUI. Each entry point ran once per order with no choice, explicit choices, saved choices, a one-session bypass and both choices forgotten. The 30 control sessions made zero guest calls. The 20 selected sessions made 120 guest calls, including 56 in the TUI across symbol listing, imports, references, symbol lookup and highlighting. The rendered `/plugins` panel showed the bound versions and the explicit or saved source. The installed files stayed unchanged during each session.

Keep [Talos #616](https://github.com/wjhuang88/talos/issues/616) responsible for host routing, permission checks and static grammar retirement. The Linux check establishes dispatch for these samples. Visual parity, interactive checks on other platforms, regional availability and real public rollback remain open. Keep release operations with [#80](github-releases.md).

### Verify public packages with the five published CLIs

At `85bc4c39` there are no active, review, planned or blocked numbered iterations. Keep [#4](https://github.com/wjhuang88/talos-plugins/issues/4) with [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), #26, #31 and #50 closed, #9 and #81 at intake and #10 released. [#80](github-releases.md) released claim #138 in [#140](https://github.com/wjhuang88/talos-plugins/pull/140) and retains release decisions, publication and renewal. This check uses existing public files without requesting new signatures.

Use the [manual check](../language-ci.md#check-the-public-030-previews) to install the two [public packages](../releases/language-0.3.0.md) from GitHub into fresh stores, in both orders, with the published Talos CLI on each runner. Check the CLI pins and installed bytes. Require explicit choices to dispatch to both verified guests alongside built-in Go in a single session. Verify separate saved choices, restarts, one-session bypass and forgetting each language. Record the run, revision, CLI digests and observed calls for all five targets before claiming coverage. Keep installed-host acceptance with [Talos #616](https://github.com/wjhuang88/talos/issues/616). Rollback to a real predecessor and removal of the host producer stay open under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Upgrade and rollback of a saved language

[PR #128](https://github.com/wjhuang88/talos-plugins/pull/128) merged at [78a52b87](https://github.com/wjhuang88/talos-plugins/commit/78a52b871a0cfc58ad39d21fd368278df32f364e). [Both runs](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7863358533) passed all nine checks. Each of the five published CLI targets verified both installation orders, saved choices across restarts, a one-session bypass and forgetting one language. Both sets of 20 files passed the offline download checks.

| Run | Build record SHA-256 |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50460318107) | `c2ceac8cf7c246c25a2849035ced06ce8daea8a8fcf1e1b7748e536a821fb5fb` |
| [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50460874176) | `6807008a06ba1b4a404048a6b46825e4f1783112dd7cd5f001d2dccc8581ad4c` |

At `78a52b87` there are no numbered active, review, planned or blocked iterations. Keep the [existing assignments](../BOARD.md) and continue [#4](https://github.com/wjhuang88/talos-plugins/issues/4) under [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6). The [session check](../language-ci.md#saved-choices-on-five-platforms) now exercises a version change after both languages have been saved. The published Linux x86_64 CLI required a fresh choice after upgrading and again after rolling back either language. The other guest continued to handle requests. Require both orders in all five native jobs. Keep public releases, final host acceptance and producer retirement open under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Windows default store in producer CI

[PR #127](https://github.com/wjhuang88/talos-plugins/pull/127) merged at [32b5a787](https://github.com/wjhuang88/talos-plugins/commit/32b5a7875da6323d170491b6f6ae9c94e77da984). [Both builds](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7863177834) passed nine checks, the five pinned CLI comparisons and the offline download checks. Linux and macOS covered saved restarts. The Windows runner still used a bypass control.

| Run | Build record SHA-256 |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50458883424) | `d99d823b7e4d40ca841bf7edfba5c1562dc6e14e36646e1c3bb42a3dad2bf480` |
| [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50459665329) | `638a96f6267234a9f7cf3cf06332b123e58eedb4b0c2b567027286cb68f6b3e5` |

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), require the [same restart evidence](../language-ci.md#saved-choices-on-five-platforms) from a disposable Windows runner. At `32b5a787` the [inventory](#installed-sessions-on-five-platforms) is unchanged. The local Linux rehearsal covered both orders. The profile tests in `python3 -B scripts/test_language_sessions.py` reject existing state, directory replacement and a mismatched runner. Require native Windows execution with the published CLI before accepting the new check. Retain public package verification and retirement of the original producer under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Saved choices in producer CI

[PR #126](https://github.com/wjhuang88/talos-plugins/pull/126) merged at [56289cc8](https://github.com/wjhuang88/talos-plugins/commit/56289cc8656b19a6697cea1d4baf33d8b990adc4). [Both runs](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7862460172) passed nine checks. The pinned v0.12.0-preview.2 CLI on five platforms used all 20 files from the same build in both installation orders. Windows bypassed saved choices for the control. The Linux Kit and CLI also verified the downloads, upgrade and rollback.

| Run | Build record SHA-256 |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50454267950) | `d6088651b445c2e61351072ffc85c292a6023d6dd8a844aa3b278a58a82102fc` |
| [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50454743580) | `4c42556694b549bcfafb22b4a2cec04e64acce504469d20c1a1935eaeac61033` |

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), run the [saved choice checks](https://github.com/wjhuang88/talos-plugins/blob/32b5a7875da6323d170491b6f6ae9c94e77da984/docs/language-ci.md#saved-choices-in-linux-and-macos-ci) on Linux and macOS. At `56289cc8` the [iteration and claim inventory](#installed-sessions-on-five-platforms) is unchanged. On 2026-12-19 both producer and consumer rehearsals on Linux x86_64 passed preparation, restart, one-run bypass, resumption and forgetting only the first language in each order. Repeat with `python3 -B scripts/test_language_sessions.py` and the [published CLI check](../language-ci.md#test-installed-candidates-in-linux-ci). Windows default discovery, released packages and the old producer's retirement remain open with [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Installed sessions on five platforms

The [Linux producer check](#repeatable-installed-session-in-linux-ci) in [#125](https://github.com/wjhuang88/talos-plugins/pull/125) merged at [0cc6c7a1](https://github.com/wjhuang88/talos-plugins/commit/0cc6c7a14ebbb2e186fc92b1d28b19ff3029b67a). [Both runs](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7862282706) passed all five checks. The published Kit and CLI verified each set of 20 files, including offline rollback and both installation orders.

| Run | Build record SHA-256 |
|---|---|
| [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/50453001805) | `5d9d86ae4a297f67e29c973f90378f6ca85b6e0b0b07a295d1015c302ebd30d4` |
| [main](https://github.com/wjhuang88/talos-plugins/actions/runs/50453461875) | `0a581b4fe7426ae2aa264bbe1a2014b3ea16ba9514af4b74cfd9acfaf37b91f0` |

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and effective [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), extend producer CI to [check the Linux outputs on the other four runners](../language-ci.md#check-the-same-downloads-on-four-more-runners). At `0cc6c7a1` no numbered iteration is active, in review, planned or blocked. Keep #9 and #81 at intake, #10 and #80 released, and #26, #31 and #50 closed.

The local Linux rehearsal passed both roles using the pinned v0.12.0-preview.2 CLI. An old attempt, a mismatched target and a root from a different signing run each stopped the check. Require all four native jobs and the Linux producer on the same attempt. The [host owner](https://github.com/wjhuang88/talos/issues/1189) still needs signed public packages, product entry point checks, a rollback release and an explicit decision on removing the original producer.

### Repeatable installed session in Linux CI

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), the [published CLI check](../language-ci.md#test-installed-candidates-in-linux-ci) repeats the explicit and inactive `--print` cases from the [Linux session exercise](#published-linux-cli-with-candidate-packages-on-2026-12-19) on each full Linux producer run. The producer owns the test inputs and observed results. Talos retains the permission, lifecycle and installed release decisions under [#616](https://github.com/wjhuang88/talos/issues/616) and [#1189](https://github.com/wjhuang88/talos/issues/1189).

On 2026-12-19 a local locked build generated two independent test repositories. The 20-file record had SHA-256 `92bc7036e5a54fc86dc458fa1849b5e26092cad5adfe073c88a0877e98667d26`. Both installation orders passed with the published Linux x86_64 CLI. Four calls per selected session reached the guests. The two inactive sessions had zero guest dispatches. All four sessions returned the expected Go symbol. Use the record from the current run for comparison, since local guest bytes can differ from the CI build. Keep production signatures, publication, released-package host acceptance and producer retirement open.

### Check downloaded language packages

Under #4 and claim #6, use [the download verifier](../language-ci.md#check-one-download-with-the-standalone-kit) with the 40-line record from the selected build. At `eb4fb6de` the verifier accepted the six Rust files from [the Actions run](https://github.com/wjhuang88/talos-plugins/actions/runs/50019071013) but rejected the same files in the flat [GitHub rehearsal](github-releases.md). Comparing Kit reports without the development outputs required a manual check.

On Linux the [candidate Kit](https://github.com/wjhuang88/talos/actions/runs/50074035982) with SHA-256 `a5cd2b7804a7fcc6bd855c39d869b2a08a32510008e6222736ad3c7f49bed182` verified the original and synthetic upgrade in each layout for both languages. Three independent build records gave 12 successful offline checks. All 30 controls failed as expected with the wrong module digest, wrong Kit digest or modified flat timestamp. Each check received one language download, the record, Kit and verifier files. The [published Kit record](#published-kit-record) now covers CI. Keep acceptance with released language packages open.

### Offline qualification of helper protocol candidates

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), check the [new host contract](https://github.com/wjhuang88/talos/pull/1421) using the [explicit candidate option](../language-ci.md#check-a-protocol-candidate-offline). Compare one reviewed Linux pair with its pinned source and executable digest. Cross-check against the original preview pair in both directions. Reject missing, extra or reordered commands. A new candidate must never silently replace the published Kit in either download path. Preserve the original release record and its checksum below. The host owns interpretation of recorded messages and qualification of the five platform binaries.

### Candidate metadata before upload

Under #4 and claim #6, preserve the four public roles from one signing run per language. In copies of [main 636f206e](https://github.com/wjhuang88/talos-plugins/actions/runs/49726720383) and [PR 69a50cca](https://github.com/wjhuang88/talos-plugins/actions/runs/49787895990), swapping the snapshot, timestamp or both with the other language passed the previous upload check in all twelve cases. The [updated check](../language-ci.md#candidate-build-record) rejected each mixed copy both for a single language and before writing a full upload record. Both original downloads passed. Repeat the [archive regression](../../scripts/test_language_archive.py) on the actual guest builds. Keep host signature verification and the published Kit handoff separate.

### Published Kit record

Under [#4](https://github.com/wjhuang88/talos-plugins/issues/4) and [claim #6](https://github.com/wjhuang88/talos-plugins/pull/6), use the original [Linux x86_64 musl qualification record](../../.github/testkit-release.json) from [Talos v0.12.0-preview.2](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2). The annotated tag resolves to `bd9248f79a5dab4fd004543553781aefd23b33de`. The standalone Apache-2.0 Kit supports TBND v1, language manifest 3 and ABI 1 and 2. Its native schema 4 inspection is static. The Linux CI pin applies only to this target.

- Executable SHA-256 `005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f` (16,538,824 bytes).
- Original JSON SHA-256 `0ffdd42c0cc38899287f86c259def2794d9a6e8947e31d3d01527500b1ff344b`.
- [Manual run 50246352073](https://github.com/wjhuang88/talos-plugins/actions/runs/50246352073), attempt 1 at `ca24dda71f5db941dff4cee29b4a630585364f4b` on 2026-12-18, passed all five jobs. The three downloads contained 20 verified files. The downloaded Kit also passed all nine probes offline with these inputs.

| Language | Test repository | 0.3.0 TBND SHA-256 | Synthetic 0.3.1 TBND SHA-256 |
|---|---|---|---|
| Rust | [17204431655](https://github.com/wjhuang88/talos-plugins/actions/runs/50246352073/artifacts/17204431655) | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` | `d3e8b39221c1fa188e564752acfcfd592a0594c10351e30aaaecd492dea39167` |
| Python | [17204406747](https://github.com/wjhuang88/talos-plugins/actions/runs/50246352073/artifacts/17204406747) | `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` | `434183dead130701d085b9e2975703b949248f762a2f1a7367828ec25e695cb8` |

[PR #92](https://github.com/wjhuang88/talos-plugins/pull/92) merged as `655a6e82dbb75314f4d950461f70d92b26844f8f` after independent technical, security and API review and a separate maintainer decision. The first two pinned runs passed all five jobs on attempt 1. Both logs confirmed the executable, record and source commit above before upload.

| Run | Plugin commit | [Build record](../language-ci.md#candidate-build-record) SHA-256 |
|---|---|---|
| [PR 50248288401](https://github.com/wjhuang88/talos-plugins/actions/runs/50248288401) | `f41bcf01a913513adfb70ea8231bbe35114fefe0` | `9ac8fef717dec2aa0749299e6e4fec6154182488616fec423b1dd3d0e20a0ff6` |
| [Main 50249060028](https://github.com/wjhuang88/talos-plugins/actions/runs/50249060028) | `655a6e82dbb75314f4d950461f70d92b26844f8f` | `03e424ef06650c0ce1511c2a633a88b954ab5339c670e5fbc90a567b347d3d76` |

For each of the three runs, all 20 files matched that attempt's recorded sizes and digests. The eight development files and four TBND targets matched across builds. All six disposable root fingerprints were distinct. The published Linux Kit passed all nine checks offline on each set.

The [released Linux x86_64 CLI](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.2) (executable SHA-256 `cf3f43247927003433ae56a7e833f5a215ca8c90757b13b73321c360759a5a5c`) checked each set in a network-isolated environment. Fresh stores accepted both installation orders, independent upgrades to 0.3.1, retries and rollback to 0.3.0. Files for the other language stayed unchanged. Wrong roots, changed signatures and approvals for the other language failed. Packages stayed inactive.

Keep #4 open for signed plugin publication, same-session use of released packages and producer retirement. These checks used disposable signing roots.

#### Before the first published Kit

On 2026-12-17, keep [#6](https://github.com/wjhuang88/talos-plugins/pull/6) for the [release consumer](../language-ci.md#published-kit-record) under #4. [Talos #1382](https://github.com/wjhuang88/talos/pull/1382) added the offline native check to the qualification contract. Require both `native_manifest: 4` and `inspect-native` in the release record. Keep all language inputs on the portable profile and the release pin at `null`.

The Linux x86_64 musl download from [Talos #1384](https://github.com/wjhuang88/talos/actions/runs/49974894120) at `986fa0705bb1e0eb3ede31fc63028ba314099e66` passed the revised consumer. Executable SHA-256 `a3a4b27e291720f0bcdd47dc0d62a4c9ec9c993391b0e0b9cceb0e0d11749faa` and record SHA-256 `bc0f30039590d491141eca9d7c948e90eb87a0c4cbf31f65bc387125228cff08` identify this candidate only. The [previous record](https://github.com/wjhuang88/talos/actions/runs/49843254742) failed the new schema check. Eleven offline scenarios used simulated tag and download responses, the actual Kit and [these language inputs](https://github.com/wjhuang88/talos-plugins/actions/runs/49943123585). The three successful validation paths ran all nine probes apiece. No release or native device qualification is claimed.

Claim [#6](https://github.com/wjhuang88/talos-plugins/pull/6) covers repeatable consumer CI under #4. The [reviewed pin](../../.github/testkit-release.json) is pending. Talos v0.11.7 has no Kit assets. Follow the [release handoff](../language-ci.md#published-kit-record) with the first eligible Linux record, then capture the first full PR and main runs. Keep the candidate checks separate from published compatibility.

A Linux rehearsal used a [candidate Kit](https://github.com/wjhuang88/talos/actions/runs/49700819543) and [the two guest downloads](https://github.com/wjhuang88/talos-plugins/actions/runs/49690339755). With simulated tag and download responses, the push, PR and manual paths each checked nine inputs using the executable. Changing the tag commit, record bytes or executable stopped the run. The actual v0.11.7 JSON request returned HTTP 404. These checks leave the first release pin open.

Under #4 and claim #6, check the [release pair](../language-ci.md#published-kit-record) before running a published Linux Kit in the manual workflow. Run `python3 -B scripts/test_testkit_release.py` without a release or network access. For the first published run, record the Talos tag and commit, executable and JSON digests, consumer run and attempt, and the signed candidate files. Require the JSON source to match the commit behind the annotated Talos release tag before execution. [Talos #1350](https://github.com/wjhuang88/talos/actions/runs/49526256622) and [Talos #1328](https://github.com/wjhuang88/talos/actions/runs/49566448526) produced identical Linux executables from different commits. The executable pin alone cannot distinguish their records. Leave the published pin and real consumer run open until those assets exist.

### Candidate checks on 2026-12-14

- [Producer #47](https://github.com/wjhuang88/talos-plugins/pull/47) merged `ec30155deb1e416139c033af79995b2e0d133b60` at `c70e361f53ab98d0b0f27bf7a831b0a06076dc79`. The [handoff](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7687425435) links the review and maintainer decision. [Main run 49210510124](https://github.com/wjhuang88/talos-plugins/actions/runs/49210510124), attempt 1, passed four jobs. The three downloads matched all twenty listed files. The eight development files and four signed targets matched the PR downloads byte for byte. Verify each build's disposable roots independently.
- [Talos #1310](https://github.com/wjhuang88/talos/pull/1310) merged `9ff47f8fb903eb6ada770b15fd11ff7591d6699e` at `d48d7c44132285d8b56117e7c8a03ef9f29f8bf9`. The [host record](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7687659203) distinguishes 195 explicit TUI requests from the separate signed installation and rollback checks. [Other CLI controls](https://github.com/wjhuang88/talos/issues/616#issuecomment-7687637305) on that candidate used built-ins.
- The [candidate Kit](https://github.com/wjhuang88/talos/pull/1310#issuecomment-7686698262) came from Linux x86_64 musl artifact [16713469206](https://github.com/wjhuang88/talos/actions/runs/49203646747/artifacts/16713469206). Its executable reported `0.11.7` with SHA-256 `8cdef9013dffb833e6c3c5ed54c825dacfd4006bc293915fd5a3b871dcd9f5d1`. The published v0.11.7 predates this Kit. The push workflow skipped the published Kit step.

| CI input for 0.3.0 | WASM SHA-256 | Portable TBND bytes | TBND SHA-256 |
|---|---|---:|---|
| Rust | `9fc56d315df56ca4a26eddce40ed24ad97cfc559ef656d70070c95ba26531fd5` | 535922 | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` |
| Python | `ecb167f943fb30997eff752d97341225f11021fab396c96bdcd51f9f1a1932ef` | 430942 | `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` |

In a clean plugin checkout with the candidate executable and downloaded files, each isolated language passed three Kit inputs and five with its signed targets. The combined checks passed five and nine respectively. The decoder rejected both a root from the other language and a root from the same language's archive regression test for each download. Use the [upload record and signing step](../language-ci.md#signed-test-repository) to select the correct fingerprint. The CI target compiler and archiver were 21.1.8. Keep the local 23.1.7 results below separate.

### Reproducing the CI files on 2026-12-15

Four clean Linux x86_64 builds of [1d6771d5](https://github.com/wjhuang88/talos-plugins/commit/1d6771d5c9341f9c7c9b2ff3854747a28256f875) used Rust and Cargo 1.99.0, the committed lockfile and the [producer commands](../language-ci.md#compare-rebuilt-files). With Ubuntu Clang 21.1.8 (6ubuntu1), all eight development files and four TBND targets matched [run 49505566794, attempt 1](https://github.com/wjhuang88/talos-plugins/actions/runs/49505566794) byte for byte. With Arch Linux Clang 23.1.7, only the two `talos-plugin.toml` files matched CI. Both builds with this compiler matched the separate local build on all twelve files. Switching `llvm-ar` between 21.1.8 and 23.1.7 preserved all twelve files for each compiler. These observations cover this revision and these toolchains.

The [CI inventory](../language-ci.md#candidate-build-record) had SHA-256 `f607e4f80111701147c8c26d1d9b327fd9dad16a6e310d751e7c8904c42d9c7f`. The eight metadata files differed across the six runs with separate disposable keys. The Linux candidate [Test Kit](https://github.com/wjhuang88/talos/actions/runs/49526256622) and a [source build of Talos](https://github.com/wjhuang88/talos/pull/1350) checked the CI and independent local files using separate inputs. Each set passed both installation orders, individual upgrades and rollback in isolated stores. Across 14 print sessions per set, all 238 pairs of tool results matched after normalizing project paths and directory order. Published compatibility and the final producer switch remain open.

### One signed download on 2026-12-16

The [standalone procedure](../language-ci.md#check-one-download-with-the-standalone-kit) worked on Linux x86_64 for Rust and Python separately from [main 09cd49af](https://github.com/wjhuang88/talos-plugins/actions/runs/49550392319) and [candidate a9b62d7f](https://github.com/wjhuang88/talos-plugins/actions/runs/49582946016), both attempt 1. Each offline environment received only one six-file download, the independent record and verification tools. The [Linux musl Kit candidate](https://github.com/wjhuang88/talos/actions/runs/49566448526) at `09a04daf` had SHA-256 `5cf465d7c71ef9b6b7e4724610aacc5607dc9b00e29ff9b3209695eb9e350c23`. All three Kit commands matched both report lines for 0.3.0 and 0.3.1 and rejected copies with one changed byte. The [published v0.11.7](https://github.com/wjhuang88/talos/releases/tag/v0.11.7) predates the Kit.

In four separate offline stores, [Talos 3f654982](https://github.com/wjhuang88/talos/commit/3f65498286add0d4b50859c1edcde2fa65a74a46) verified each download with its own disposable root, installed both versions in sequence and restored the original using only source metadata and retained local files. Separate CLI invocations confirmed the selected version and the absence of the other language. Wrong roots, incomplete downloads, stale approvals and rollback without a previous selection failed. Each selection remained inactive. Keep released Kit qualification, signed publication and released host acceptance open.

### Installed language sessions on 2026-12-14

[Talos #1320](https://github.com/wjhuang88/talos/pull/1320) merged `3b8367d694c6cf4d32753a65eb699f0f76ca2767` at `a7e654679054986ecb16bab7eeb6fd1f04b9a059`. [Producer run 49216046638](https://github.com/wjhuang88/talos-plugins/actions/runs/49216046638) on `6cd4ceacecb9c5f7c9e2cf00346620f21fe7c3ec` used the four original and upgrade TBND digests in the [independent rebuild](#independent-rebuild-and-version-checks-on-2026-12-14). Verify the roots from this attempt separately. A later signature over identical files can use a different chain.

The [host evidence](https://github.com/wjhuang88/talos/issues/616#issuecomment-7701983053) covers installed packages in two argument orders without the source mirrors or development directories. On Linux, the host recorded 192 guest operations across 20 print, pipe, inline and RPC runs, plus 145 tool calls across five TUI configurations. It observed both highlight routes and no guest dispatch for 56 denied tool requests. An upgraded Rust selection left the old session bound to 0.3.0. A stale choice could not replace it. After rollback a fresh session worked. Clearing a removal decision left the retired Rust handle unusable while Python continued to serve individual files.

The [downloaded candidate Kit](https://github.com/wjhuang88/talos/pull/1320#issuecomment-7701772137) came from Linux x86_64 musl [artifact 16756575353](https://github.com/wjhuang88/talos/actions/runs/49295007679/artifacts/16756575353) with executable SHA-256 `5cf465d7c71ef9b6b7e4724610aacc5607dc9b00e29ff9b3209695eb9e350c23`. It verified each language alone and both together. All three commands also passed separately on all four signed targets. The published v0.11.7 predates this candidate. Keep the release pin open.

### Saved choices on 2026-12-18

[Host #1402](https://github.com/wjhuang88/talos/pull/1402) at [08d64ff0](https://github.com/wjhuang88/talos/commit/08d64ff0bf2eccaf629e10ed114affa4a3266038) adds an optional choice for future CLI and TUI sessions. The [host rehearsal](https://github.com/wjhuang88/talos/blob/08d64ff0bf2eccaf629e10ed114affa4a3266038/docs/iterations/I392-saved-languages.md#local-rehearsal-on-2026-12-18) used both 0.3.0 packages and synthetic 0.3.1 upgrades from [the #88 build](https://github.com/wjhuang88/talos-plugins/actions/runs/50106186000) at `f8794147`. All 20 files matched the [producer record](../language-ci.md#candidate-build-record) with SHA-256 `3c788bd05566808653986c95701189bbdcca7db323629a41d52bad74f2a83f47`.

Print, pipe, inline and RPC each dispatched twice to each guest. Go used the built-in provider. Bypassing saved choices produced zero guest calls. The [TUI and restart checks](https://github.com/wjhuang88/talos/blob/91600147010e5b5fcff2e5c3bfb490c99c088a5b/docs/iterations/I392-saved-languages.md#acceptance-on-2026-12-18) belong to the host. Repeat the [saved choice check](../language-ci.md#check-saved-choices-across-restarts) in a fresh private profile. Keep #4 open for published artifacts and final cutover.

### Embedded host handoff on 2026-12-18

[Producer run 50141232770](https://github.com/wjhuang88/talos-plugins/actions/runs/50141232770) at [`b1f19fa2`](https://github.com/wjhuang88/talos-plugins/commit/b1f19fa2c4a0b4db81fb86a081a0ebbbb2daf747) supplied 20 files. The build record for attempt 1 has SHA-256 `f6b19fb6c551cf0bdb28c46c78e44a72a9081c42d3d5a68ea7848b99e66a3877`. Use each language's own disposable root from this attempt.

[Talos #1406](https://github.com/wjhuang88/talos/pull/1406) merged at [`ebd0f6bb`](https://github.com/wjhuang88/talos/commit/ebd0f6bbdb9b8871ab26652dbafaf5e02cba7bcc). The [host acceptance record](https://github.com/wjhuang88/talos/blob/664dc8fe079a1280051eb475da945a03808e806d/docs/iterations/I393-sdk-languages.md#acceptance-on-2026-12-18) covers an offline Linux consumer with the verified files. Interrupting a Rust query during initialization withheld its result. The same runtime then completed Python and Rust queries. Shutdown released both versions. A running worker can finish after cancellation.

Use the [embedded checks](../language-ci.md#check-an-embedded-session) when qualifying a host. This SDK evidence covers a candidate build. Keep #4 open for the released Kit pin, signed release and installed-host acceptance. The final change of producer and removal of duplicate builds belong to [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Host build without the producer on 2026-12-18

[Run 50196077731](https://github.com/wjhuang88/talos-plugins/actions/runs/50196077731), attempt 1 at [`22fef0fe`](https://github.com/wjhuang88/talos-plugins/commit/22fef0fe299e8bca14ee4033d44ec134cc96c033), supplied 20 files. The [build record](../language-ci.md#candidate-build-record) had SHA-256 `edd8c36c88940a8f9e81be3f7fca3fa4b2e3f93612a7157f4be81753412122e6`. The eight development files and four signed targets matched [run 50141232770](https://github.com/wjhuang88/talos-plugins/actions/runs/50141232770). All eight metadata files changed. Check the two disposable root fingerprints against the signing step of the same attempt.

| Language | 0.3.0 TBND SHA-256 | 0.3.1 TBND SHA-256 |
|---|---|---|
| Rust | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` | `d3e8b39221c1fa188e564752acfcfd592a0594c10351e30aaaecd492dea39167` |
| Python | `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` | `434183dead130701d085b9e2975703b949248f762a2f1a7367828ec25e695cb8` |

The [Linux musl Kit candidate](https://github.com/wjhuang88/talos/actions/runs/50144399868) ran `validate`, `test` and `verify` on the plain-text, Rust and Python development directories. All nine checks passed. After a one-byte change to each module, all nine checks rejected the three modified copies. The [host check](../language-ci.md#verify-a-host-without-guest-sources) used a Linux x86_64 CLI built with Rust 1.99.0 from [Talos `a7204df0`](https://github.com/wjhuang88/talos/commit/a7204df04c737e2465a613ab6a220945afb0be24) without its `plugins/` tree. The local executable had SHA-256 `f748f465c6e50c87db8c9ed3e670740681f8a86810db4d7248b51b0cd35e56bd`.

Each offline installation saw only its own six files. Both rejected a swapped root. After separate approvals, print, pipe, inline and RPC each dispatched to both guests in one session. Go stayed built in. With no saved decisions or with `--no-saved-languages`, no guest handled a request. Upgrading Rust and rolling it back left Python working and required a new Rust decision. These are candidate results. Keep #4 open for released artifacts, rollback and producer cutover.

### Published Linux CLI with candidate packages on 2026-12-19

The [Linux x86_64 CLI archive](https://github.com/wjhuang88/talos/releases/download/v0.12.0-preview.2/talos-x86_64-linux.tar.gz) matched GitHub and the [published checksum](https://github.com/wjhuang88/talos/releases/download/v0.12.0-preview.2/checksum.sha256) at SHA-256 `821d3d4e8ce4ff1be06c0c2893b031bfddaa80479e6d1127368e65e62ea0efcc`. The extracted executable had SHA-256 `cf3f43247927003433ae56a7e833f5a215ca8c90757b13b73321c360759a5a5c`. The [plugin build](https://github.com/wjhuang88/talos-plugins/actions/runs/50341758515) at [bcc03261](https://github.com/wjhuang88/talos-plugins/commit/bcc0326133971c2f126c2158b9a3a1a568796708) supplied 20 files. All matched the build record with SHA-256 `fd236183fdcda6bc43a635b424760bbf8ffbba5c7f2ef440f5509f2cbad138df`. Both 0.3.0 archives matched the [digests above](#published-kit-record). Use the disposable roots from this specific run.

Repeat the [saved choice check](../language-ci.md#check-saved-choices-across-restarts) in a fresh private profile for each installation order. With an empty PATH, a loopback model and external networking disabled, print, pipe, inline and RPC each routed two `list_symbols` requests per guest in a single session. The same checks passed after saving both choices and restarting. Across both orders the trace showed 32 Rust and 32 Python calls. Go stayed built in. An inactive installation and `--no-saved-languages` each produced zero guest calls. The model requests, command output and logs contained none of the checked approval digests or private store paths.

This pairs a published host with test signatures. Repeat with both public plugin downloads and record their release tags, digests and rollback evidence before retiring the old producer.

### Resume from this repository

Start with `python3 scripts/governance.py` and the [single-language commands](../../README.md#build-and-check-one-language). For a public 0.3.0 preview, use the [five-file procedure](../releases/language-0.3.0.md). For a signed Actions candidate, save the complete file list from the [matching attempt](../language-ci.md#candidate-build-record) and [check the six downloaded files offline](../language-ci.md#check-a-download-offline). Use the twenty-file check for all three downloads. Verify the chosen signing root separately. With the matching development inputs, run `scripts/check_language_set.py` with Python 3.14 and the selected language's `--language`, `--signed` and `--root-sha256` arguments as shown in the [signed test procedure](../language-ci.md#signed-test-repository). Use a fresh private store. To check both languages together, verify each root separately and run the [five-argument Kit command](../../README.md#generate-a-signed-test-repository) on the matching development and signed downloads. When the downloads or metadata expire, record a fresh build and new fingerprints. Never reuse the old approval or store.

Full Linux builds use the [published Kit record](#published-kit-record). Follow the [qualification procedure](../language-ci.md#published-kit-record) for upgrades. For both languages, [withdraw the sole affected version before publishing a repair](../proposals/language-releases.md#recovery-before-a-previous-release-exists). Keep [renewals and stable releases](github-releases.md#release-handoff), [regional delivery including mainland China](distribution-followup.md) and [final host acceptance](https://github.com/wjhuang88/talos/issues/616) open. [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns the final switch and retirement of the old producer and CI.

## Handoff after Talos #1308

This earlier check covered read-only discovery before the explicit TUI change in Talos #1310.

| Checkpoint on 2026-12-14 | Evidence |
|---|---|
| Producer | [Main run 49189135959](https://github.com/wjhuang88/talos-plugins/actions/runs/49189135959) at `d8b67a68eafc2ad91cd2af7e2a330ae377ccf100`. The [integration record](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7684268419) links #41 through #45, their decisions and the build used to check twenty files across three downloads. |
| Consumer | [Talos #1308](https://github.com/wjhuang88/talos/pull/1308) merged `d7aadbd97948bb712fc2bbe265c160455b9ba23d` into [main](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7684907347) at `bd79e39e08c9915116fc7cc78b4519f791abf0a4`. The earlier `88decc6a` results below apply only to the superseded candidate. |
| Test Kit | [Five-platform run 49190487630](https://github.com/wjhuang88/talos/actions/runs/49190487630) built the reviewed host commit `d7aadbd9`. [Download verification](https://github.com/wjhuang88/talos/pull/1308#issuecomment-7684651575) recorded Linux x86_64 musl artifact `16708171311`, executable version `0.11.7`, SHA-256 `f2ba862018d102aa630f75d0263863da405c431215ee325a14afe5e863fd1249`. The published v0.11.7 release predates this Kit. |

The two independent checks and all nine Kit inputs passed. All four original and synthetic upgrade TBND files also passed validate, test and verify. With the host producer directory absent, the host exercised explicit guest behavior, permission denial and loopback installation in both orders, upgrade and offline rollback. Signed installation left the packages inactive. The [terminal comparison](https://github.com/wjhuang88/talos/issues/616#issuecomment-7684711925) showed both explicit directories in the diagnostics, but reversing them changed which language worked.

## Single-language author checks on 2026-12-14

The build script at [#46](https://github.com/wjhuang88/talos-plugins/pull/46) ignored a trailing language selection and produced both packages. The Kit wrapper required both even when the author had built just one. The [single-language procedure](../../README.md#build-and-check-one-language) adds a final `--language rust` or `--language python` to each script. Omitting it preserves the two-language checks. [PR #47](https://github.com/wjhuang88/talos-plugins/pull/47) delivered the change under #4 and #6.

From a standalone checkout based on `12cc4f02fb1d030ab55cbd0784c43e1edb8ac141`, each language used an empty Cargo target directory, Rust 1.99.0, Clang and LLVM archiver 23.1.7 and the locked dependencies. Each build produced only the requested guest. Both development manifests, the module and the TBND matched the same language in the default local build byte for byte.

| Local 0.3.0 | TBND bytes | TBND SHA-256 |
|---|---:|---|
| Rust | 535948 | `61563d1c72179a275d9f6d4fe7bf8cc6dfb86e27686fe6ae95d1c8cf685c8870` |
| Python | 428168 | `4bc715ca4bb83c5ffbbc1db7538ec02376be1c13940dc1bef0327182df08c04f` |

The [Talos #1310 Linux x86_64 musl candidate](https://github.com/wjhuang88/talos/pull/1310#issuecomment-7686698262) reported 0.11.7 with SHA-256 `8cdef9013dffb833e6c3c5ed54c825dacfd4006bc293915fd5a3b871dcd9f5d1`. The Kit checked three development inputs and five inputs including the two signed targets for each language. The default verification still covered nine inputs. With separate disposable roots, the [host candidate](https://github.com/wjhuang88/talos/tree/9ff47f8fb903eb6ada770b15fd11ff7591d6699e) passed loopback HTTPS in both installation orders. Offline installation, synthetic upgrade to 0.3.1 and rollback to 0.3.0 left the other language's file hashes and modification times unchanged. Both selections remained inactive.

The [current handoff](#current-language-handoff) records the merged CI files and remaining production checks.

## Imported source

The root Cargo workspace, lockfile, languages and package trees originate in plugins/ at the source revision above. The pinned toolchain comes from the host root. The two shared source files originally at crates/talos-text/src/symbol.rs and symbol_queries.rs now compile from languages/guest/src/ in the standalone guest. The host retains its built-in source analyzer. Source is Apache-2.0 under the repository license; locked third-party dependencies retain their licenses. Build both development bundles with scripts/build-language-guests.sh as documented in README.

## Test one language at a time

On 2026-12-14 at `a731e7d9`, all 11 workspace tests passed. Testing the shared guest with Python alone failed two Rust-specific fixtures. [The individual checks](../../README.md#build-the-language-guests) exercise one grammar per Cargo invocation, including highlighting, four source queries, rejection of the other language and the parse depth limit. Keep the workspace check for the combined feature set. The [archive checks](../../scripts/test_language_archive.py) inspect the two WASM dependency trees separately before combining the notice inventory. These native tests exercise the guest response code. The standalone Kit and host still need to exercise the actual packaged modules.

## macOS producer coverage

[Claim #6](https://github.com/wjhuang88/talos-plugins/pull/6) covers the [macOS producer job](../language-ci.md#macos-producer). Check the job at the same commit as the Linux downloads. Run the [author commands](../../README.md#build-the-language-guests) with Homebrew LLVM to repeat the build. Retain the run, compiler versions and provider and TBND digests with the candidate evidence. Linux supplies the three downloads. The host retains its installed-session, tool, TUI and permission checks through [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

At `dbe33b02`, a linked `TMPDIR` reproduced an unexpected Kit input error on Linux. The test resolved the recorded paths but kept the temporary directory alias in the expected paths. Resolve the test root before creating fixtures and repeat this case in macOS CI. Keep the link checks on the packages themselves.

## Receiving build evidence

[Source PR #7](https://github.com/wjhuang88/talos-plugins/pull/7) merged as `84c1b84b4d51aa83e40d53d12b1bacfb2d4b5f6c`. A fresh HTTPS clone of this revision in an isolated directory passed governance, format, offline locked workspace tests, strict Clippy and the README packaging command. Offline checks used the machine's populated Cargo registry. The working tree remained clean after producing both bundles.

| Actual provider bytes (SHA-256) | Rust | Python |
|---|---|---|
| Clean local build | `1a5d00c155bec896a887cef85857c09ad44dd4c28228db1aed30cadb01ba9567` | `074cc07a500adc0cc52a8ae21e2a850da2f8ee9683740f5085b13327adc8d392` |
| [PR CI artifact](https://github.com/wjhuang88/talos-plugins/actions/runs/48927767088) | `a41dd2d712ef3d256d6abbda9aa190bcc16947d3f8ef22ad7fa9a8dc3f705757` | `7b2714dd0828d39f692180f591fdcd74b98115ed4883e3c2d8c6d65d0ac5f94e` |

Talos host examples verify_language_guests and verify_installed_languages consumed the downloaded CI bytes and passed per-language admission, installation and activation. For the next handoff, use a released Test Kit to check the packaged bytes and verify both providers in the same installed product session. Record release URLs and immutable digests before retiring the old host producer. The receiving issue stays open for those gates.

## Packaging and delivery handoff

[PR #23](https://github.com/wjhuang88/talos-plugins/pull/23) merged at `6bc08e85a7ec6a161f3efee0ad92aa44ba66062f`. Its [PR run](https://github.com/wjhuang88/talos-plugins/actions/runs/48953063782) and [main run](https://github.com/wjhuang88/talos-plugins/actions/runs/48953532976) passed the aggregate Language delivery check. Confirm required-check enforcement separately before retiring the host job. Source and producer CI are available here. The host still needs its existing producer for installed acceptance.

Keep [#4](https://github.com/wjhuang88/talos-plugins/issues/4) open. Qualify the [individual packages](#per-language-packages) with the released Kit, record the signed index and [regional delivery evidence](../releases/distribution-options.md#mainland-china-access), then link the installed session and rollback results from Talos.

### Two copies of one language repository on 2026-12-15

Two builds produced identical archives for Rust and Python at 0.3.0 and synthetic 0.3.1. All four metadata files per language differed. Use the [same approved inventory at both sites](../releases/README.md#compare-two-language-repositories). The two runs used independent disposable roots.

| Producer run | SHA-256 of the 40 lines in the [build record](../language-ci.md#candidate-build-record), LF terminated |
|---|---|
| [49477609321](https://github.com/wjhuang88/talos-plugins/actions/runs/49477609321) | `29935d417797143dcf8e5491e6fcc808b55594c5e7eaa79dc8eb3bca7056319d` |
| [49505566794](https://github.com/wjhuang88/talos-plugins/actions/runs/49505566794) | `f607e4f80111701147c8c26d1d9b327fd9dad16a6e310d751e7c8904c42d9c7f` |

On Linux x86_64 with Python 3.14 and networking disabled, the [candidate checker from #52](https://github.com/wjhuang88/talos-plugins/blob/dd4876fba3e9a6da2f176ed4b9239a0c4dd9cfe6/scripts/verify_language_downloads.py) matched both 20-file downloads against their own records. For each language, check two copies from the second run with `--language` and its record. In a scratch copy, omit each of the six files in turn, then change one byte in each, restoring it between trials. Substitute each metadata file from the other run in turn. Finally check each complete signed directory from both runs against the other run's record. All 36 mismatches were rejected.

The [Talos candidate](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7733558904) separately verified both versions on both copies for each language with `bundle verify`. It rejected four foreign pins, four damaged targets and two expired local fixtures. A separate third-party fixture with two numbered roots showed why local rollback alone cannot qualify a mirror. The host could reuse a retained previous archive even after that archive was removed from the copy. An empty store could no longer verify that version there. These offline checks leave published host, actual HTTPS sites and [mainland access](../releases/distribution-options.md#mainland-china-access) open.

## Trace a candidate build

Keep the source revision, compiler versions and uploaded file inventory together in the [producer job](../language-ci.md#candidate-build-record). For each new CI candidate check the two compiled modules and both archives against the recorded lengths and digests, then verify each downloaded signed directory independently. The host retains the installation and session evidence. Preserve the existing task and claim until all cutover checks pass.

## Portable archive candidate

The following ZIP checks are historical evidence. Use the [TBND task](tbnd.md) and [current commands](../../README.md#build-the-language-guests) for new artifacts.

The producer follows [ADR-116 at Talos 07c2e2a3](https://github.com/wjhuang88/talos/blob/07c2e2a32387510406b81b10d9ecf5b3603357fb/docs/decisions/116-portable-language-archives.md). The original workflow ran without a Talos checkout. Keep both directory packages. For the archive, the Rust packager alone uses zip 9.9.0 with its Rust Deflate backend. No ZIP implementation is linked into the guests. Fixed entry order, time, permissions and compression reproduce the ZIP from identical inputs with the locked packager. Toolchain and build paths can affect the input WASM digests.

With the local provider bytes recorded above, the 0.1.0 ZIP measured 1,141,276 bytes with SHA-256 `fc3f90106a501a994862040ef1b78a8018479cf5fabfe10c92edc5d3e7e72d82`. A local Talos I365 development binary verified both ABI 2 modules from that archive. Record a separate digest for CI and qualify those exact bytes with a published Kit. An unsigned development build grants no installation authority.

[Third-party notices](../../THIRD-PARTY-NOTICES.txt) include the guest dependency inventory, both bundled grammars and Unicode notices. The Rust parser license text was retrieved from the [original tree-sitter repository](https://github.com/tree-sitter/tree-sitter-rust/blob/261b20226c04ef601adbdf185a800512a5f66291/LICENSE) at the revision named in the crate. Its text also matched the [Codeberg repository](https://codeberg.org/grammar-orchard/tree-sitter-rust-orchard) at 3297489d. The original revision could not be retrieved from that fork. Recheck the upstream revision and terms at each dependency change.

## Candidate executable verification

The [archive producer](https://github.com/wjhuang88/talos-plugins/pull/25) merged as `e92b146db27d7ddabef0b2c9282c55c22ab72a74`. Its [CI run](https://github.com/wjhuang88/talos-plugins/actions/runs/48958370923) on `59b8c16328be0a15b3f39c6ae6512495243fee75` produced a 1,143,975-byte ZIP with SHA-256 `c76447371d0166b6811cbcc16e226381622621bf833679dd32f2cca45c91f620`. Both module digests match the PR CI row above.

All five [Talos Kit candidates](https://github.com/wjhuang88/talos/actions/runs/48976819496) on `4031b34a73bec44f3acb048cb03b8e5642eda3e1` passed the host qualification record check. The Linux x86_64 musl binary reported 0.11.7 and SHA-256 `8895c0f761d28f3f8c715a4fff45f0be41e40236af5c92516be60685c064667a`. Running `bash scripts/verify-language-bundles.sh KIT 0.11.7 SHA256 BUNDLE_ROOT` with the downloaded files verified the example, both directories and the ZIP. In an empty home, all three commands accepted the original and reversed component order. Each rejected separate changes to Rust, Python, the license and the third-party notices. The existing Talos v0.11.7 release predates these binaries. Keep the released Kit pin open. [Signed publication candidates](signed-candidates.md) have a separate owner.

[Producer identity checks](https://github.com/wjhuang88/talos-plugins/pull/22) at `6e0e01cf10631083de3a80a246bfa4408b7832ee` reject a Rust package duplicated into the Python directory. Both providers from [the main build](https://github.com/wjhuang88/talos-plugins/actions/runs/48945354501) matched the CI hashes above, passed the candidate Kit and passed the two per-language host examples. The [host evidence](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7648071763) records the remaining release and composition gates.

The Linux x86_64 musl Test Kit from [host CI run 48940300434](https://github.com/wjhuang88/talos/actions/runs/48940300434) at host revision 914a08399b56d4ddbc58d5214797138b189dc8be reported 0.11.7. Its SHA-256 was b845ee19e83d847fbdeada59297e6caba7d816f89908b4de60020693a812ab0d. The receiving script verified both CI bundles listed above. Independent checks with a clean temporary home rejected modified copies of each provider. This is candidate evidence. Pin the published release version and digest when available.

## Per-language packages

The maintainer requested one independently downloadable package per programming language on 2026-12-13. [Decision 004](../decisions/004-language-packages.md) changes the distribution unit of the previous rehearsal. Keep this producer work with the effective [#6](https://github.com/wjhuang88/talos-plugins/pull/6) assignment under [#4](https://github.com/wjhuang88/talos-plugins/issues/4). Start only after the reviewed decision is on main and #31 is closed in its owner. No numbered receiving iteration is active. Preserve the completed signing and format tasks. Browser #9 and Computer #10 remain unclaimed.

1. Build the two real WASM files once from a clean checkout. Update the packager and signing command, locked tests, independent file decoder, public output checks, CI artifact boundaries, README, Kit wrapper and [CI guide](../language-ci.md). Keep both development directories. Use no host checkout.
2. Reproduce each portable file from identical input. Require one exact provider, the license and notices. Verify both candidates and upgrades under separate roots. Reject an extra provider, switched or duplicate module, altered asset, false language, cross-ID metadata, changed signature, replaced initial pin or incomplete public inventory. Keep private keys outside all output.
3. Inspect CI downloads separately. A cold install of Rust must use no Python bytes or metadata and vice versa. Qualify each downloaded file against the same pinned host Kit and CLI. In a private store test both installation orders, upgrade, retry and rollback for one ID while checking every file digest under the other. Reject reused approvals. Record revisions, lengths, digests, independent review, maintainer decision and both workflow runs here.
4. Follow [AGENTS.md](../../AGENTS.md), the workspace checks and the README build procedure. Stop if a package or consumer check fails. Leave both stores intact. Keep #4 open for a published Kit pin, actual same-session requests, independent releases, mainland delivery and final producer retirement. The host owns automatic installation and permission decisions under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

### Test Kit coverage of signed candidates

The review of [#55](https://github.com/wjhuang88/talos-plugins/pull/55#issuecomment-7714563458) found that the wrapper buffered all output and waited indefinitely for each invocation. The wrapper now reads at most one byte beyond the expected report and applies the [host packager's 30-second limit](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/scripts/package_plugin_testkit.py) to output and process exit together. The archive tests cover valid output, trailing data and a Kit stalled before or after closing its output.

Under #4 and claim #6, the wrapper at `dbe33b02` accepted a test double that exited successfully with no report or the wrong identity and digest. The [author check](../../README.md#check-the-packaged-language-guests) now compares each report with the independently checked inputs. Run `python3 -B scripts/test_language_archive.py target/bundles` after building both languages. It exercises the Kit pins, the exact input set and rejection at the first bad report. Repeat the three and five inputs for each language and the five and nine inputs together with a pinned Kit. Retain the released Kit and host signature checks as separate acceptance steps.

Keep the [#6 assignment](https://github.com/wjhuang88/talos-plugins/pull/6) for the consumer checks in step 3. The original four-argument wrapper verified only the five development inputs. The [five-argument command](../../README.md#generate-a-signed-test-repository) checks both signed directories and sends all four hash-prefixed files to the same pinned Kit. The archive regression records the exact paths and checks failure propagation with a test double. On Linux x86_64 the [host candidate](https://github.com/wjhuang88/talos/actions/runs/49136587781) at `88decc6aa9bd0706721d22c2312616f21d1b1610` supplied the musl Kit with SHA-256 `f2ba862018d102aa630f75d0263863da405c431215ee325a14afe5e863fd1249`. All nine inputs passed on both a clean producer build and the [downloaded main artifacts](https://github.com/wjhuang88/talos-plugins/actions/runs/49123847880). The development-only invocation still passed all five inputs. The [manual workflow](../language-ci.md#receiving-checks) still requires a published Kit. Keep the host signature checks, published pin and source retirement open.

### Build path qualification on 2026-12-13

A fresh independent checkout of [#37](https://github.com/wjhuang88/talos-plugins/pull/37) at `3ea1bc614da455b9dce06159c68f9f0a60c232d5` with an empty user directory and Cargo cache passed the eleven locked workspace tests, strict Clippy, nine governance fixtures, guest build, archive and disposable signing checks. The [Talos #1302 candidate Kit](https://github.com/wjhuang88/talos/actions/runs/49097922398) at `b820ca4d216f5adb719b04efc52399b5d061fee8` verified the example, both directories and both files. The Linux x86_64 musl executable had SHA-256 `dd47e4bbbe18b64d3f3cf4e37dba34622b7203f40b661de3668a2d7fd9fe5f64`. No Talos source was required. A published pin is still pending.

The guest modules included absolute Cargo registry paths. The new archive regression rejected the original outputs. Use Rust 1.99.0 [path remapping](https://doc.rust-lang.org/rustc/command-line-arguments.html#option-remap-path-prefix) only for the WASM build. Preserve the precedence of global [Cargo flags](https://doc.rust-lang.org/cargo/reference/config.html#buildrustflags). With the same compiler, lockfile and Linux tools, compare two fresh output directories and separate Cargo homes, including one with spaces. Repeat with `RUSTFLAGS` and `CARGO_ENCODED_RUSTFLAGS`. The local remapped files and uncompressed modules matched in each equivalent build. Changing the optimization level changed the bytes. Keep previous and new test roots separate. This change does not replace an existing published release.

| Local remapped TBND | Bytes | SHA-256 |
|---|---:|---|
| Rust 0.3.0 | 535948 | `61563d1c72179a275d9f6d4fe7bf8cc6dfb86e27686fe6ae95d1c8cf685c8870` |
| Python 0.3.0 | 428168 | `4bc715ca4bb83c5ffbbc1db7538ec02376be1c13940dc1bef0327182df08c04f` |

Independent review reproduced a lost optimization flag with `CARGO_BUILD_RUSTFLAGS`. A `[build] rustflags` array reproduced it too. After correction both yielded the same Rust and Python bytes as an explicit `RUSTFLAGS=-Copt-level=z`, different from the defaults. A small locked Cargo probe in `scripts/test_language_archive.py` now exercises five flag sources. A target-specific config that bypassed the mapping left a local registry path in the WASM. The packager rejected that input before creating a package. Follow the [author instructions](../../README.md#build-the-language-guests) for supported flag settings.

Eleven locked tests, strict Clippy, independent decoding, archive regression checks and disposable signing passed. The same candidate Kit verified both remapped packages. The [Talos #1302 test](https://github.com/wjhuang88/talos/blob/b820ca4d216f5adb719b04efc52399b5d061fee8/crates/talos-cli/src/bundle/transport/tests.rs) used the two isolated test repositories over loopback HTTPS. Both installation orders, warm retry, independent upgrade to 0.3.1 and offline rollback passed. Neither language ran during installation. Keep this build change in Review for exact-commit CI, independent review and a separate merge decision. Retain #4 and the existing host, release and cutover gates.

### Individual candidate verification on 2026-12-13

[Decision 004](../decisions/004-language-packages.md) took effect in [#36](https://github.com/wjhuang88/talos-plugins/pull/36) at `1aa43a7d27a93c0cda95167a78d462e5c795a56c`. The [TBND task](tbnd.md) closed on its existing implementation. Keep the [#6](https://github.com/wjhuang88/talos-plugins/pull/6) assignment and #4 open. This local candidate entered Review. See [the merged producer](#merged-producer-and-independent-downloads-on-2026-12-13) for the subsequent decision. Each language now has a separate BUNDLE_VERSION, one ABI 2 guest, license and notices, distinct four-role signing keys and its own signed CI download. The [author commands](../../README.md#build-the-language-guests) and [handoff](../language-ci.md#signed-test-repository) specify the inputs.

The local Linux build used Rust 1.99.0, Python 3.14 and the locked workspace. Formatting, workspace tests, strict all-target Clippy, governance fixtures, archive reproduction, wrong-language and swapped-input rejection, notice checks and disposable signing passed. The [Linux x86_64 musl Kit](https://github.com/wjhuang88/talos/actions/runs/49083280693) at `284bf5ff92099dbfba80667780fc30c88bd6c010` had SHA-256 `dd47e4bbbe18b64d3f3cf4e37dba34622b7203f40b661de3668a2d7fd9fe5f64`. It verified both directories, both files and both synthetic upgrades. The local CLI used the unchanged production code from [Talos #1299](https://github.com/wjhuang88/talos/pull/1299). With only one ID's metadata and selected file available per operation, both installation orders passed in separate private stores. Upgrading each ID, repeating the upgrade and explicitly rolling back preserved all files under the other ID. The host rejected wrong roots, changed signatures and cross-ID approvals. Preview read only metadata before a target was available. These are offline checks with disposable roots.

| Local 0.3.0 | TBND bytes | File plus four metadata bodies | TBND SHA-256 |
|---|---:|---:|---|
| Rust | 536445 | 539786 | `ab34847c4ece1d8faccbe96520740390c7061ab314d435478c2abe601cf3c3ad` |
| Python | 428759 | 432108 | `e8ba46a4bc5afe94cfd79b600529cd8bd4724ebe359eafbc60db9788e48746e5` |

Compare CI and local archives only when guest bytes match. Require separate CI downloads, host checks of those bytes, independent review, maintainer decision and both workflow receipts. Keep the released Kit, public release, regional qualification, host online acceptance, activation, routing and source retirement with their respective owners.

### Merged producer and independent downloads on 2026-12-13

[PR #37](https://github.com/wjhuang88/talos-plugins/pull/37) merged at `3ea1bc614da455b9dce06159c68f9f0a60c232d5`. [Independent security and API review](https://github.com/wjhuang88/talos-plugins/pull/37#issuecomment-7669345924) approved `51c4718c566088019eda95e46f208431d604e312` against `1aa43a7d27a93c0cda95167a78d462e5c795a56c`. The maintainer separately authorized that commit after rechecking the base, checks and feedback. [PR CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49089511962) and [main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49090372411) each passed all four jobs.

For each run, download the two signed repositories separately. Match all twelve public files to the export step and use that run's independently recorded test pins in fresh private stores. The roots differed between builds. The four TBND digests matched across builds. The last size column counts the target and one copy of each of the four signed roles, excluding HTTP and TLS overhead.

| Language | Version | TBND bytes | Bytes with roles | SHA-256 of TBND |
|---|---|---:|---:|---|
| Rust | 0.3.0 | 536569 | 539910 | `43bf5f7f015f5cabfe704c3061ac66756dce83fdf9d1f8dd09f4c8684890500f` |
| Python | 0.3.0 | 430130 | 433479 | `87d00e9adbd6fca44e45460f05899cf073b73f27775b4b31886af85a6ea3d68c` |
| Rust | 0.3.1, synthetic | 536569 | 539910 | `13b3d4664c0542989ca90c16849b2b39539efdee897d4056057f05ab60145dab` |
| Python | 0.3.1, synthetic | 430130 | 433479 | `345ca3a707896a37e42776f433c92e3de200af69566b42cd4856e0202ba96180` |

The pinned [Talos #1301 Kit](https://github.com/wjhuang88/talos/actions/runs/49083280693) above verified both development directories and the original and upgrade files. The [Talos #1299](https://github.com/wjhuang88/talos/pull/1299) offline implementation checked each CI download in both installation orders. All 16 operations per run preserved every file digest under the other ID. Preview without payload, incorrect pins, changed signatures and cross-language approval were checked separately.

Keep #4 and its #6 assignment open. Before cutover, test different version numbers for the two IDs, pin the released Kit, qualify signed releases and mainland delivery, and link the installed same-session result from [Talos #616](https://github.com/wjhuang88/talos/issues/616). [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) owns download policy, discovery and final source retirement. Temporary CI roots confer no production trust.

### Independent rebuild and version checks on 2026-12-14

[Build path fix #39](https://github.com/wjhuang88/talos-plugins/pull/39) merged as `befed7a30e59d5ee1e106d2c47f3d7010dac3a94` after [independent review](https://github.com/wjhuang88/talos-plugins/pull/39#issuecomment-7671264097) and a [separate maintainer decision](https://github.com/wjhuang88/talos-plugins/pull/39#issuecomment-7674324943). [PR CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49103193130) and [main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/49123325408) passed. [#40](https://github.com/wjhuang88/talos-plugins/pull/40) added the [release proposal](../proposals/language-releases.md) after [review](https://github.com/wjhuang88/talos-plugins/pull/40#issuecomment-7671700916) and [maintainer approval](https://github.com/wjhuang88/talos-plugins/pull/40#issuecomment-7674328361). Its [main run](https://github.com/wjhuang88/talos-plugins/actions/runs/49123847880) passed at `a731e7d9e449de6754e2ccb2b37e2281b62e153e`. Neither change authorized a release.

A clean HTTPS clone at that main revision used an empty home and Cargo cache, Rust 1.99.0, Clang 21.1.8 and Python 3.14. After `cargo fetch --locked`, set `CARGO_NET_OFFLINE=true` and run the [build checks](../../README.md#build-the-language-guests). Nine governance tests, eleven locked Rust tests, formatting, strict Clippy, archive reproduction, rejection and notice checks passed. Both modules and both original packages matched the [#39 CI files](https://github.com/wjhuang88/talos-plugins/pull/39#issuecomment-7671364688) byte for byte. Keep the [compiler comparison](https://github.com/wjhuang88/talos-plugins/pull/39#issuecomment-7671464072) with the build record.

The [Talos #1308 candidate](https://github.com/wjhuang88/talos/pull/1308) at `88decc6aa9bd0706721d22c2312616f21d1b1610` passed [native CI](https://github.com/wjhuang88/talos/actions/runs/49136587746) and [five Kit builds](https://github.com/wjhuang88/talos/actions/runs/49136587781). The Linux x86_64 musl Kit reported 0.11.7 with SHA-256 `f2ba862018d102aa630f75d0263863da405c431215ee325a14afe5e863fd1249`. Use the [matching qualification record](https://github.com/wjhuang88/talos/pull/1308#issuecomment-7676490380) for this rehearsal only. The published v0.11.7 release predates the Kit. With only the Kit on PATH, the copied plain-text example passed validate, test and verify. All three commands rejected a modified module. The Kit checked the development directories and four CI archives. The [host checks](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7676341364) covered loopback HTTPS, both installation orders and offline rollback with the disposable CI roots. The rebuilt directories separately passed explicit host installation, lifecycle, TUI highlighting, symbol tools and permission denial.

The #39 PR build used versions 0.3.0 and 0.3.1 for both IDs. Each Python archive measured 430942 bytes. The SHA-256 values were `fb58f4a4f41b1cdb7b45379abe00cfcd1ad79979577e21f7a0a074a67d9ef645` and `434183dead130701d085b9e2975703b949248f762a2f1a7367828ec25e695cb8` respectively. Rust matched the two rows below.

### Different versions in one store

Use a disposable clone of this repository at `a731e7d9e449de6754e2ccb2b37e2281b62e153e`. Set only `languages/python/BUNDLE_VERSION` to `0.4.7` before building. Leave Rust at `0.3.0`. Run the [archive checks](../../README.md#build-the-language-guests), [disposable signing commands](../../README.md#generate-a-signed-test-repository) and `scripts/verify-language-bundles.sh` with the candidate above. For each ID, take its test root fingerprint from the corresponding signing command output and compare it with the SHA-256 of its exported `metadata/1.root.json`. Never reuse another run's store or pins.

| Test package | Version | Bytes | SHA-256 |
|---|---|---:|---|
| Rust | 0.3.0 | 535922 | `c1c3d33fd89709ded2a67e18caf2bff66b175f92565afb18e58c6dac91e28210` |
| Rust | 0.3.1 | 535922 | `d3e8b39221c1fa188e564752acfcfd592a0594c10351e30aaaecd492dea39167` |
| Python | 0.4.7 | 430942 | `5ed99a2a2ceeb94ba8731b65cb23db45264605d2a29294e470279623c78e9f7a` |
| Python | 0.4.8 | 430942 | `f3dd8833eb53c95d95d62ec8460728bc7381cfc729874edebd4c03d51d559a36` |

The Rust files stayed byte-identical to #39. All four files passed all three Kit commands. In two clean homes use the [host offline procedure](https://github.com/wjhuang88/talos/blob/88decc6aa9bd0706721d22c2312616f21d1b1610/docs/reference/OFFLINE-BUNDLES.md) with the matching ID and root, starting with a different language in each home. Install both originals, upgrade both, repeat both upgrades and roll each back. After every operation use `talos bundle list` in a new process. All 16 operations preserved the other ID's file hashes and modification times. All 14 attempts to reuse the other ID's previous approval failed. The final stores had identical file contents. These different versions were local offline test inputs. The HTTPS check above used the original CI versions.

Keep #4 and claim #6 open. The first install has no previous selection to restore. Both rollback attempts in the [first-install check](https://github.com/wjhuang88/talos/issues/1189#issuecomment-7676818288) failed without changing the store. The first-release recovery decision, published Kit pin, signed release, regional checks, installed same-session routing in [Talos #616](https://github.com/wjhuang88/talos/issues/616) and source retirement in [Talos #1189](https://github.com/wjhuang88/talos/issues/1189) remain open.
