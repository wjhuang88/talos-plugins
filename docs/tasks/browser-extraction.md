# Browser receiving inventory

Status: Complete

Completion Commit: 5be6af5e235949418ea185c3d0fba86751eaca17

[Receiving #9](https://github.com/wjhuang88/talos-plugins/issues/9) tracks the official interactive executor. At [Talos 68438323](https://github.com/wjhuang88/talos/tree/684383238176d6879dea38f87c019bf8aba11663/plugins), the plugin tree contains the language guests, package tool and Computer workspace. No incubated Browser workspace was present. The BrowserExecutor implementations found under crates were examples and tests. [WEB-007](https://github.com/wjhuang88/talos/issues/452) owns the host contract and installed integration. This repository owns selection and implementation of the official backend.

## Mainline handoff

Use the [local walkthrough](../../browser/README.md#try-the-isolated-browser-session)
to approve one click on the third frame. This delivery covers the five
[fixture operations](../decisions/026-browser-session.md) on Linux x86_64.
It has no general browsing, account access, default model tool or
public download. The broader [WEB-007 work](https://github.com/wjhuang88/talos/issues/452)
stays with Talos.

| Source | Installed result |
|---|---|
| [Plugin #195](https://github.com/wjhuang88/talos-plugins/pull/195) at `5be6af5e235949418ea185c3d0fba86751eaca17` | A clean build and [mainline CI](https://github.com/wjhuang88/talos-plugins/actions/runs/51979185602) matched the four [B5 packages and helpers](#b5-package-acceptance-on-2026-12-26). Use only the normal package for the walkthrough. |
| [Talos #1526](https://github.com/wjhuang88/talos/pull/1526) at `51195ea103af256e6b84666fc7c092d7ce2449b5` | The [I420 record](https://github.com/wjhuang88/talos/blob/51195ea103af256e6b84666fc7c092d7ce2449b5/docs/iterations/I420-browser-session.md#deadline-and-cleanup-verification), [independent reviews](https://github.com/wjhuang88/talos/pull/1526#issuecomment-8099711456) and [host report](https://github.com/wjhuang88/talos/issues/452#issuecomment-8101295580) document the Browser changes. We tested the merged tree, including [Talos #1473](https://github.com/wjhuang88/talos/pull/1473). |

**Plugin verification.** The plugin team runs
[`scripts/build_browser.py --inspect`](../../browser/README.md#repeat-the-pinned-and-live-checks)
locally with the pinned CLI and Test Kit. We check valid and invalid
packages and use `--chromium` to exercise the backend in real Chrome.
[Browser CI](../../.github/workflows/browser.yml) rebuilds the packages
and checks the pipes offline.

**Talos verification.** Talos maintains and releases the Test Kit and
verifies host integration. Its [five-target checks](https://github.com/wjhuang88/talos/actions/runs/51986512116)
test the standalone Kit. The [host report](https://github.com/wjhuang88/talos/issues/452#issuecomment-8101295580)
cites the [plugin evidence](#deadline-and-cleanup-checks-on-2026-12-27)
for the same Browser packages.

On 2026-12-27 we ran the [B6 procedure](#reproduce-the-installed-run) with
the two merged revisions above and the [updated terminal driver](https://github.com/wjhuang88/talos/blob/51195ea103af256e6b84666fc7c092d7ce2449b5/scripts/accept_browser_host.py).
The normal bundle SHA-256 was
`3acdfc651254bed054868e5444893be3ca4b8c434533ccd2e1ea27d38dc637a7`.
These digests identify the local installations built from the Talos merge.

| File | SHA-256 |
|---|---|
| GNU CLI | `8f6d9cabbd2ceaf08b7d526d02efba32db616f6ec3125fde5881ca638a624807` |
| musl CLI | `d1714a266bc3797a2289c30fdd48a9904ae9cf7f380b5223742b891b41210f0a` |
| GNU Test Kit | `dde98360fbde765602ca6e911bbbdaedde22704b790e19faa9f6cd441acfb1c3` |
| musl Test Kit | `777a92c856be58b42519b503275c9214921b8c8a0681f02397b2e71168fecb40` |
| Talos terminal driver | `9cd0ffa3ff526c1c5d8218049a619c3f559637e9fbab2fc7239270c70609f76b` |

Both CLIs passed the nine plugin scenarios and the Talos terminal
checks with real 120-second waits. A decline left all counters at zero.
Approving one click per frame in reverse order produced `0/0/1`,
`0/1/1` and `1/1/1`. Frame replacement, changed origin, disconnection,
an uncertain response, withdrawal and restoration matched the
[recorded outcomes](#results-on-the-revised-host). Both CLIs refused late
input. After a 121-second delay the GNU caller observed no request
write and confirmed cleanup before explicit shutdown. All 95 Browser
executor tests and five CLI entry tests passed.

The four installed tools and the two pinned B5 inspectors passed
48 positive and 144 negative checks. For each of the four packages,
each tool accepted the original and recompressed files. It rejected
the wrong target, changes to the license, notices or helper, trailing
data and truncation. All six tools returned identical reports for each
original package. Static inspection leaves publisher identity unverified.

The terminal drivers answered the test challenges automatically.
Keep the [missing prompt observation](#deadline-and-cleanup-checks-on-2026-12-27)
and [forced-exit cleanup instructions](../../browser/README.md#try-the-isolated-browser-session)
with these results. Repeat the checks after a host, helper or browser change.

## Installed fixture assignment

Under [#9](https://github.com/wjhuang88/talos-plugins/issues/9),
[claim #186](https://github.com/wjhuang88/talos-plugins/pull/186) assigned wjhuang88 / Codex
[I002](../iterations/I002-browser-session.md). It followed the
[implementation in #185](https://github.com/wjhuang88/talos-plugins/pull/185)
at `c656a9992b1a5d156dfc631e6476e76e82580fcb` and superseded the completed local assignment #184.
[Browser checks](https://github.com/wjhuang88/talos-plugins/actions/runs/51891991610)
and [repository checks](https://github.com/wjhuang88/talos-plugins/actions/runs/51891991593)
passed on the reviewed I001 tree.

B4 verified two origins. B5 used [decision 026](../decisions/026-browser-session.md),
an independent locked helper and the shared TBND encoder. B6 verified
the installed consumer under [Talos #452](https://github.com/wjhuang88/talos/issues/452).
Talos owns admission, permissions and supervision.

## B6 installed acceptance

[Try the session](../../browser/README.md#try-the-isolated-browser-session)
or [run both automated checks](../../browser/README.md#verify-an-installed-host).
This result covers an explicitly selected `talos-browser` 0.1.0 local
package on Linux x86_64. It uses schema 4, Browser 2.0.0, ABI 1 and
the [version 1.0 carrier](../decisions/026-browser-session.md). It
covers five v2 operations on three fixed documents across two origins.
General browsing, personal accounts, model registration, other targets
and public distribution remain outside this assignment.

### Reproduce the installed run

1. Check out [plugin #195](https://github.com/wjhuang88/talos-plugins/pull/195)
   at `5be6af5e235949418ea185c3d0fba86751eaca17`. Follow the
   [four-package build](../../browser/README.md#repeat-the-pinned-and-live-checks).
   Both clean builds matched every [B5 package and helper](#b5-package-acceptance-on-2026-12-26).
   [Browser CI](https://github.com/wjhuang88/talos-plugins/actions/runs/51979185602)
   reproduced the same eight digests offline. The producer's
   `installed_host: false` describes that build step. The sessions below
   supply the separate installed evidence.
2. Use a clean checkout of [Talos #1526](https://github.com/wjhuang88/talos/pull/1526)
   at `51195ea103af256e6b84666fc7c092d7ce2449b5`. Repeat the
   [CLI installation commands](#independent-cli-installation) with this
   checkout for each target. Use the resulting CLI digest, the four
   verified files and that checkout's `scripts/accept_browser_host.py`.
3. Run [both terminal drivers](../../browser/README.md#verify-an-installed-host)
   on the [same unprivileged Arch Linux x86_64 system](#i001-local-acceptance-on-2026-12-26).
   The tests used Chrome 159.0.8154.112 at `/opt/google/chrome/chrome`,
   bubblewrap 0.13.1 and private terminals. The drivers answered the
   one-time challenges automatically for the test cases. These tests
   used no personal accounts or external websites. Talos staged each
   helper for one session.

To reproduce the earlier [deadline checks](#deadline-and-cleanup-checks-on-2026-12-27),
use [plugin #192](https://github.com/wjhuang88/talos-plugins/pull/192)
at `8918df43e484b3a1f9187bd2421e4f68e19ea300` and Talos at
`03766930e50794390fd42015d494ce637a9952ac`. That [Browser CI run](https://github.com/wjhuang88/talos-plugins/actions/runs/51969773769)
matched the same eight digests.

### Independent CLI installation

Use Rust 1.99.0, a clean Talos checkout of the revision being tested,
a populated locked cache and a new absolute private directory `OUT`.
Run once with `TARGET=x86_64-unknown-linux-gnu` and again with
`TARGET=x86_64-unknown-linux-musl`. Install the latter Rust target and
musl-gcc before building. Run from the Talos repository root.

```sh
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_INCREMENTAL=0 CARGO_BUILD_JOBS=4
export CC_x86_64_unknown_linux_musl=musl-gcc
cargo install --offline --debug --locked --path crates/talos-cli --target "$TARGET" \
  --target-dir "$OUT/objects" --root "$OUT/installed" --bin talos
CLI="$OUT/installed/bin/talos"
CLI_SHA256=$(sha256sum "$CLI" | cut -d' ' -f1)
printf '%s  %s\n' "$CLI_SHA256" "$CLI"
```

For each matching Test Kit, use the same checkout, `TARGET` and `OUT` as
its CLI. The [mainline run](#mainline-handoff) used both targets.

```sh
CARGO_BUILD_JOBS=3 cargo install --offline --debug --locked --path crates/talos-plugin-testkit \
  --target "$TARGET" --target-dir "$OUT/objects" --root "$OUT/installed" \
  --bin talos-plugin-testkit
sha256sum "$OUT/installed/bin/talos-plugin-testkit"
```

Use the verified digest of your own local installation for the test.
Build paths and profiles can affect these CLI and Kit bytes. Cargo
warned that the existing Talos lockfile includes the yanked
`async-executor` 1.14.0. The pinned host built offline. The standalone
Browser lockfile does not include that dependency.

To compare the two installed inspectors, set `BUNDLE` to the absolute
path of a freshly built package. Repeat for all four files. The
package target stays the same on both hosts. Check that the reports
match each other and the [B5 digests](#b5-package-acceptance-on-2026-12-26).

```sh
(
  set -eu
  target=x86_64-unknown-linux-musl
  "$OUT/installed/bin/talos-plugin-testkit" inspect-native --target "$target" "$BUNDLE"
  "$CLI" bundle inspect-native --target "$target" "$BUNDLE"
)
```

The [producer checks](../../scripts/build_browser.py) also run the
recompression and rejection cases with the pinned tools. We repeated
those cases locally with the additional installed tools.

### Deadline and cleanup checks on 2026-12-27

The [second host review](https://github.com/wjhuang88/talos/pull/1526#issuecomment-8097360045)
found two gaps in the [earlier installation](#revised-host). The
terminal timeout tests left prompts unanswered. A paused CLI could
still accept queued input after the deadline. The earlier Rust check
observed the request pipe and then shut down the host. When
we checked cleanup **before** shutdown on `0ec1b09d7`, a call delayed
for 121 seconds returned `AdmissionExpired` without a write, but automatic
cleanup was still incomplete five seconds later. Explicit shutdown
completed it.

We repeated the [installed scenarios](#results-on-the-revised-host)
on three CLIs at [Talos `03766930e`](https://github.com/wjhuang88/talos/commit/03766930e50794390fd42015d494ce637a9952ac).
The [#191 driver](https://github.com/wjhuang88/talos-plugins/blob/422e3e48d95651f0abab91f56bbb434b309bad69/browser/qualification/installed.py)
and all four B5 packages were unchanged. The first three rows below
identify the plugin team's clean installations. We also verified private
copies of the Talos team's standard build against its reported digests.

| Tested file | SHA-256 |
|---|---|
| Independent GNU CLI | `58f535af8bd7a0af13264f6978089b0b0e08bbc8cd2908fbf2bc5f0904d82cc6` |
| Independent musl CLI | `1cbf905af6b25bc082acb27d011b181b90ebc88431e0ba2c13bd10d1e471ab8d` |
| Independent GNU Test Kit | `57974b49d77b1f1493134c6543ea25e98c5f8aee7781b8b71e70742b60a0b0f6` |
| Talos GNU CLI | `03c9ac730d9a0967e62a5c050f9db911adbcdb7033484b53de51c44f9ae5373b` |
| Talos Test Kit | `c778c3f45da378bc5138ef22392942a8fe2e58e095f9ba6c91af4d133d37bd59` |
| [Talos terminal driver](https://github.com/wjhuang88/talos/blob/03766930e50794390fd42015d494ce637a9952ac/scripts/accept_browser_host.py) | `054bf96b2d0c8fcd2dc8450c856f269f2f0084c010a270aff31d9dd093a0811c` |

All three completed the nine plugin scenarios and the host driver with
`--check-timeouts`. The counters moved from `0/0/0` to `0/0/1`, `0/1/1`
and `1/1/1`. Refused clicks left the counters unchanged. Replacement,
changed origin and replay produced no new effects. Response loss and
interruption after possible dispatch ended the session with an unknown
outcome. The host never retried an uncertain click. The ten additional cases,
19 numeric inputs and two forced exits per installation reproduced the
[earlier outcomes and cleanup limits](#results-on-the-revised-host).
The five executables above and both B5 inspectors passed 56 positive
and 168 negative checks on the four packages. Reports on the original
files agreed byte for byte.

- **Terminal deadlines.** The [CLI](https://github.com/wjhuang88/talos/blob/03766930e50794390fd42015d494ce637a9952ac/crates/talos-cli/src/browser/session.rs)
  now checks elapsed time after reading. The Talos driver queued input
  during suspension and resumed after the 120-second limit. In a separate
  run we waited 121 seconds before queuing the valid setup code, `quit`
  at the idle prompt and the operation code in three suspended terminals.
  Each CLI rejected all three inputs. Inotify saw an open and a read in
  the timely setup control and neither in the expired case. The expired
  tab list returned `AdmissionExpired` with `notExecuted`. Inheriting an
  extra descriptor for `/dev/null` prevented startup. With clean descriptors
  a zero-operation session stopped normally.
- **Operation timeout.** The [local session](https://github.com/wjhuang88/talos/blob/03766930e50794390fd42015d494ce637a9952ac/crates/talos-tools/src/browser_executor/local.rs)
  now ends even when the operation deadline and the invocation ticket
  both expire before dispatch. The GNU Rust caller used the same real
  helper and forced a yield before delegation. Resuming immediately
  produced a request write. Dropping, cancelling or waiting 121 seconds
  produced none. After expiry, the helper and staging directory were gone
  before explicit shutdown and a new call was refused. The [host regression](https://github.com/wjhuang88/talos/blob/03766930e50794390fd42015d494ce637a9952ac/crates/talos-tools/src/browser_executor/local/peer/tests.rs)
  uses a test child and an advanced clock. It passed with the other
  Browser executor tests (95 total). All five CLI entry tests also passed.

**One failed setup check.** On our first run with the Talos GNU copy,
the host driver's `interrupted` test sent the setup code but did not
observe the first `browser >` prompt. The [read check](https://github.com/wjhuang88/talos/blob/03766930e50794390fd42015d494ce637a9952ac/scripts/accept_browser_host.py#L111-L125)
reports the same error for end of input, a read error or a full buffer.
That session had submitted no browser command. The cause, child exit
status and cleanup for that attempt remain unconfirmed.

We checked the digests and ran 100 fresh zero-operation setup and
shutdown checks. All passed, as did a full rerun on the unchanged
installation. A further 300 zero-operation checks and a run of the
[documented commands](../../browser/README.md#verify-an-installed-host)
also passed. These checks used new sessions and never resumed the
failed attempt.

The [Talos I420 record](https://github.com/wjhuang88/talos/blob/3a48fe46f65515398981211675b2ed532cdc60d6/docs/iterations/I420-browser-session.md#deadline-and-cleanup-verification)
and [WEB-007 report](https://github.com/wjhuang88/talos/issues/452#issuecomment-8098280994)
cover the same CLI builds. The host team also reran its standard GNU
installation with the [updated terminal driver](https://github.com/wjhuang88/talos/blob/1b597db2ae2a41f4e26ceab39b0cec22e93fe844/scripts/accept_browser_host.py)
at SHA-256 `9cd0ffa3ff526c1c5d8218049a619c3f559637e9fbab2fc7239270c70609f76b`.
The updated driver distinguishes the three failures and reports the
CLI status when available. The host team confirmed another full pass.
Only test diagnostics and documentation changed between `03766930e`
and the host candidate `3a48fe46f65515398981211675b2ed532cdc60d6`.

### Revised host

This section and the following results describe the earlier candidate.
[Plugin #192](https://github.com/wjhuang88/talos-plugins/pull/192) tested
`422e3e48d95651f0abab91f56bbb434b309bad69` from [#191](https://github.com/wjhuang88/talos-plugins/pull/191).
Its [Browser job](https://github.com/wjhuang88/talos-plugins/actions/runs/51949641846)
reproduced all eight digests. Use the [current instructions](#reproduce-the-installed-run)
for a new session.

[Talos I420](https://github.com/wjhuang88/talos/blob/0b4dbfff00b33e3cfd99f257a040c284bb51f519/docs/iterations/I420-browser-session.md#revised-installed-candidate)
records the host team's independent build and checks. The [WEB-007 handoff](https://github.com/wjhuang88/talos/issues/452#issuecomment-8096533176)
links the same four packages and the extended plugin driver. From
`0ec1b09d7` to `0b4dbfff0` only documentation changed. The plugin team
verified the host team's GNU build and installed two more CLIs from
the same source. Both targets used one static musl helper on this machine.

| Local executable or script | SHA-256 |
|---|---|
| Independent GNU CLI | `73c7650b769fe2f6ceac3399f7fcf3a515218afe4d1a201a004e5b4d8a7a8304` |
| Independent musl CLI | `8929ef79d2308812536d146c0906cbc400b1b35af2d9bc638c2bf83e06f7412e` |
| Independent GNU Test Kit | `0f1c5fae70f0634e102d20c3e69900a26bb89e2164c59de91ab7e49f3ef7c0da` |
| Host team's GNU CLI | `3ae1a1abf9c771a67392094b19795b632d96bf8b12b5bf871769f402bbfa4089` |
| Host team's Test Kit | `c778c3f45da378bc5138ef22392942a8fe2e58e095f9ba6c91af4d133d37bd59` |
| Host terminal driver | `8f44cbc34ed324fccd00e0ade2606a83985e0ab370154e5ec248f6381fb08834` |

The build with `--inspect` uses the two pinned B5 inspectors. In an additional
local comparison we supplied the five executables above alongside those
two to [the same inspection routine](../../scripts/build_browser.py).
Each tool ran the [two positive and six negative checks](#b5-package-acceptance-on-2026-12-26)
on each package. All 56 positive and 168 negative cases passed. The reports
for each original matched byte for byte, including the license and notices.
These local packages are unsigned. Publisher identity remains unverified.

### Results on the revised host

All three CLI installations passed the [nine plugin scenarios](../../browser/qualification/installed.py)
and the host driver with `--check-timeouts`. The plugin checked the
running images and approval targets in addition to terminal responses.

| Case | Independent observation |
|---|---|
| Decline, removal, restore | Declining setup ended the session before selection. [Selection](https://github.com/wjhuang88/talos/blob/0ec1b09d7822952020fe3f46109e904df66c7959/crates/talos-tools/src/browser_executor/local.rs#L181-L214) reads and checks the file before launch. Withdrawing the copy prevented selection. Restoring the original bytes at the same path required new setup and per-call consent. |
| No dispatch | A declined tab list started no browser. All 16 disabled operations, stale references, wrong frames and replay failed without a prompt or helper pipe activity. A declined click left all counters at zero. |
| Approved effects | Clicks on the third, second and first frame changed counters from `0/0/0` to `0/0/1`, `0/1/1` and `1/1/1`. The host admitted 32 requests and refused request 33. |
| Document or connection loss | Replacement and changed origin each left all counters at zero. Those cases and a disconnected Chrome returned `ContextUnavailable` with `notExecuted`. Losing the helper during approval produced `PermissionDenied` with `notExecuted`. |
| Uncertain outcome | The lost-reply helper verified exactly one third-frame increment and zero guard hits. Interrupting the CLI after request consumption with Chrome paused produced no helper reply. Both sessions ended with `IndeterminateExecution` and `unknown` without retry. |
| Limits and shutdown | Talos refused to start the helper when it inherited an ignored `SIGCHLD`. Both the idle and approval limits expired after 120 seconds without dispatch. Controlled termination removed the staging directory. The sampled processes exited and the private profile filesystem unmounted. |

A separate ten-case terminal run per CLI repeated some of those checks
and added a real 30-second request timeout. Each CLI also received 19
raw numeric examples. Five exact representations of 2 reached approval
and were declined. Ten invalid versions and four fractional delays
failed before approval. None of these inputs reached the helper.
The [operator examples](../../browser/README.md#try-the-isolated-browser-session)
returned `Counter: 0` on decline and `Counter: 1` after approval in a
fresh session. The shell digest check rejected a modified copy. After
independent review, the automated instructions require a successful
first driver and another CLI digest check before starting the second.
Shell controls with sh, Bash and Zsh confirmed that either a failed
first driver or changed CLI prevented the second driver from running.

The GNU checkout passed 94 Browser executor tests with `browser-helper`
enabled and five Browser and Computer CLI entry tests, including the
ordinary `--mock -p browser` prompt. A separate Rust caller exercised
one-use grants, revocation, cross-session refusal, the last available
request and expiry. It also forced a Tokio yield before delegation
using the real helper. Inotify observed a request write on resumption
in the control case and none before shutdown after dropping the call,
cancelling it or resuming it after the invocation ticket expired.
These were supplemental local checks. The two committed terminal drivers
are the repeatable installed tests. To repeat the host regressions from
the matching Talos checkout with the GNU build settings above, run

```sh
cargo test --locked --offline -p talos-tools --features browser-helper \
  --target x86_64-unknown-linux-gnu --lib browser_executor::
cargo test --locked --offline -p talos-cli --target x86_64-unknown-linux-gnu \
  --test browser_entry --test computer_entry
```

**Recovery after a killed CLI.** For each installation the plugin team
killed its own CLI while idle and while awaiting click approval. No click
crossed the pipe. The sampled subtree exited and the profile filesystem
reported `IN_UNMOUNT`. In each case an empty private directory remained
under `/tmp`. The test recorded its owner, mode, device and inode before
termination, then verified identity and emptiness before removing that
directory alone. Process sampling covers observed descendants. Pipe events
show direction and activity. The readbacks and [fault helper checks](../../browser/src/qualification.rs)
establish effects. See the [withdrawal and restoration procedure](../../browser/README.md#try-the-isolated-browser-session).

## B6 first installed run on 2026-12-26

The plugin team tested the [I420 candidate](https://github.com/wjhuang88/talos/pull/1526)
from [Talos 4c64e865](https://github.com/wjhuang88/talos/commit/4c64e865319ad130322d2b19d2503f45991f95db).
The [host team's record](https://github.com/wjhuang88/talos/blob/e09a9e49059eb622d07a89ec1cfd6ae48aaaa7f2/docs/iterations/I420-browser-session.md#installed-evidence)
covers their independently built copies of the [B5 inputs](#b5-package-acceptance-on-2026-12-26).
The [first review](https://github.com/wjhuang88/talos/pull/1526#issuecomment-8093001859) identified issues
with numeric precision, cancellation, process cleanup and CLI compatibility.
These results apply to the first revision only.

[Plugin #189](https://github.com/wjhuang88/talos-plugins/pull/189) reached main at
`2461b371487bbd197dd4d46bd6dd82241173c2a0`.
[Browser CI](https://github.com/wjhuang88/talos-plugins/actions/runs/51912708514)
reproduced the B5 archive and helper digests. For B6 the first
[installed driver](../../browser/qualification/installed.py) at
`6649ef3e8ec117efc0bd5c5a6ca8e00751f5a9dc` and the extended checks at
`3e997c30912ecb45d3fd5ae74d794e92053c7a94` each built all four packages
twice from clean source. All four matched the original local packages
from `a6564cfe1b9aa87a63021e5eb7950aa9cee9db9a` byte for byte.
The platform and [Chrome 159 installation](#i001-local-acceptance-on-2026-12-26)
were unchanged. The static musl helper ran on both GNU and musl CLI builds
on this one Linux x86_64 machine.

| Local executable | SHA-256 |
|---|---|
| Host team's CLI | `7e99b8c5f2936df2a051b04420028895e18eb99ae7b23d8ee2c6bf21e4a350fd` |
| Host team's Test Kit | `ed86fcc0a07e69a46afa768f916b09028bf1d088124cc8bd16463796a49a73a9` |
| Independent GNU CLI | `108141dfa6d7dc645bb24a464cdffd3ad160e97fff04b3024138383067182862` |
| Independent musl CLI | `b92cec6725cc707919d67a3daf599e6c1f88bbd9469508cd47914954b366b483` |

All four reported the same static inspection bytes as the two pinned B5
inspectors for each archive.

The first run used the [independent installation procedure](#independent-cli-installation).
The three installations passed the nine plugin scenarios and the host
script with both 120-second timeouts. These were automated confirmations
on a private terminal with test-owned pages. No personal browser, live
site, model session, persistent installation or publisher verification
was involved.

| Scenario | Observed result |
|---|---|
| Setup declined, package withdrawn | Decline exited successfully. Removing the copy made selection fail before the ready prompt. Both had zero reaped-child page faults. [Host selection](https://github.com/wjhuang88/talos/blob/4c64e865319ad130322d2b19d2503f45991f95db/crates/talos-tools/src/browser_executor/local.rs#L163-L185) verifies the package before launch. |
| Normal selection, restoration | Reusing the path, original bytes and temporary home required fresh setup and approval. Refusing the first tab list left no browser. Wrong frame, stale snapshot, replay and declined calls caused no pipe activity. The extended driver checked all 16 unsupported operations. |
| Clicks on separate frames | The counters in root, same-origin and other-origin order moved from `0/0/0` to `0/0/1`, `0/1/1` and `1/1/1`. Each approved click consumed its own snapshot. |
| Frame replacement, changed origin, disconnected Chrome | The click returned `ContextUnavailable` with `notExecuted`. Both replacement variants verified zero effects before returning. |
| Lost CDP reply | The [test helper](../../browser/src/qualification.rs) checked one increment in the third frame and zero guard hits. It sent a failure to Talos and Talos read it. |
| Terminal interruption | The test paused its own Chrome, waited for click payload consumption and sent Ctrl+C. No response crossed the helper's output pipe. This and the lost reply both ended the session with `IndeterminateExecution` and `unknown`. No retry. |

The driver checked the running images, temporary environment, exact
approval scope and terminal diagnostics. Inotify on the two private
pipes detects activity and direction without consuming content. It
does not count messages. The counter checks establish effects. Child
page faults corroborate the launch path but do not identify every
short-lived process. From the first tab response the driver checked
the observed browser subtree, isolated namespaces and private profile.
The sampled processes exited, the profile filesystem reported
`IN_UNMOUNT`, and the verified staging directory disappeared.

Additional local checks on the three CLIs covered previous challenge
codes, calls from a previous session, approval interruption, modified
files, the 32-request limit and an actual 30-second in-flight timeout.
A separate external Rust caller checked target binding, an abandoned
grant against a new invocation of the same request, the final available
slot, cross-session rejection, cancellation and expiry of a 120-second grant.

Independent technical, safety and API reviews led to earlier checks of
reference stability, exact refusal and diagnostic matching, CLI descriptor
binding and separate pipe evidence. One live unit test observed an
unknown outcome when a click followed termination of the bubblewrap
supervisor. It had not established that Chrome was gone. The regression
now waits for the observed subtree to exit and checks the full refusal.
It passed 48 times across six workers. The clean suite then passed 16
offline tests on each GNU and musl build and 21 live musl tests in
three runs. The production helper and package format did not change.

## Helper lifecycle checks on 2026-12-26

[B5 in #188](https://github.com/wjhuang88/talos-plugins/pull/188) reached
main at `a6564cfe1b9aa87a63021e5eb7950aa9cee9db9a`.
[Browser CI](https://github.com/wjhuang88/talos-plugins/actions/runs/51904742923)
reproduced all four [archive and helper pairs](#b5-package-acceptance-on-2026-12-26).
Two clean checkouts of `7b2ea60d772fee1ab8b9f547070fd93c255deef0` repeated
the [build](../../browser/README.md#repeat-the-pinned-and-live-checks)
and [test commands](#i001-local-acceptance-on-2026-12-26) on the same
Arch Linux machine with Chrome 159.0.8154.112. All four archives matched
the main build byte for byte. Both static inspectors passed their positive
and negative cases. The GNU and musl offline suites each passed 16 tests.
The 21 live musl tests passed three times.

The [lifecycle driver](../../browser/qualification/lifecycle.py) ran the
normal helper in eight fresh sessions. Each observed separate PID, network
and mount namespaces, a private profile, no listening TCP socket and no
host pipe inherited by the browser. Each checked the exit of the observed
processes and received the kernel unmount event for the profile filesystem.

| Case | Observation |
|---|---|
| Normal stop | Click acknowledged, stopped returned, both output pipes closed and the helper exited successfully. |
| Browser disconnect before click | The helper returned `ContextUnavailable` with `notExecuted` and terminated. |
| Forced helper exit | The private browser subtree disappeared and its filesystem unmounted. |
| Cancellation, a second request, loss of either pipe | The driver paused the test browser and waited for the helper to consume the click. Each interruption ended a 30-second request in under five seconds. |
| Expiry without an interruption | No reply. The test observed the helper exit between 500 and 1,000 ms from sending a 500 ms request. |

Independent technical and safety review led to separate interruption
and expiry checks, direct pidfd timing, bounded pipe closure and a
filesystem check independent of PID disappearance. A local negative
control held the private mount open after browser exit and the check
failed as intended. Timing controls rejected 480 and 1,200 ms delays
and accepted 500 and 560 ms. The driver samples descendants and measures
when exit becomes observable. Scheduling can affect that measurement.
API review confirmed that an explicit `--chromium` selects these tests.
They do not change the helper protocol or start a browser in CI.

Separately, the CLI and Test Kit built from
[Talos 6e26c921](https://github.com/wjhuang88/talos/commit/6e26c9214370f602351a81ccf82480dbf876e22e)
ran `check-protocol --capability browser` on offline frames. Both
accepted a recording with two explicit refusals and rejected a missing
reply, a late reply after cancellation, trailing data and a recording
with zero requests. A live helper may stop immediately after the handshake
under [decision 026](../decisions/026-browser-session.md). These are
local driver and recording checks. [B6](../backlog/active/browser.md#b6-verify-an-installed-operation)
required a separate [installed Talos session](#b6-installed-acceptance).

## B5 package acceptance on 2026-12-26

[B4 in #187](https://github.com/wjhuang88/talos-plugins/pull/187) reached
main at `40fc0d83f960f4aec722470ac01e12767263361a`.
[Browser CI](https://github.com/wjhuang88/talos-plugins/actions/runs/51900227008)
and the [workspace checks](https://github.com/wjhuang88/talos-plugins/actions/runs/51900226993)
passed there. The B5 producer is
`9017f940722e9fc42850afd9257c2321b26b4210`. Use the
[build instructions](../../browser/README.md#build-a-local-native-package)
with Rust 1.99.0, Python 3.14 and the
[same system and browser](#i001-local-acceptance-on-2026-12-26).
The standalone lockfile is unchanged. This native candidate covers only
`x86_64-unknown-linux-musl`, one of the five
[Talos targets](../../.github/computer-hosts.json). The reviewed
[agreement](../decisions/026-browser-session.md) and
[Talos host work](https://github.com/wjhuang88/talos/pull/1523)
use that static helper on both GNU and musl x86_64 Linux.

From a clean clone with the locked caches, the producer ran the following command.

```sh
python3 -B scripts/build_browser.py "$OUTPUT" --inspect "$INSPECTORS" \
  --with-qualification --chromium /opt/google/chrome/chrome
```

Each helper and schema 4 archive matched a second build in an empty
directory. The independent decoder checked all three files against the
inputs. All archives have the same name in different directories. Only
the first row is the normal candidate.

| Build | TBND bytes | TBND SHA-256 | Helper bytes | Helper SHA-256 |
|---|---:|---|---:|---|
| normal | 317781 | `3acdfc651254bed054868e5444893be3ca4b8c434533ccd2e1ea27d38dc637a7` | 627472 | `85014aa7bf5c7eae84216b988db9db9c46d1f7a631b86dd7ee7fa263e5d07a23` |
| replace | 326306 | `1134d3722cb051a222eea987f418d253aefb1e610c0f6e81a2bfea3e3334ef45` | 643856 | `0ca765daa6f7045c6ca1aeb5aad8e1615de4b4c3587ae5c998533dfd67ccf5f6` |
| origin | 326279 | `a2e9316f97806619d70453d43574fd9924cc02793f4a8be58f93f7af9dac8937` | 643856 | `784e05286e8cbc86ff3cdf5589213834e9dffcc36e1432bf4091e9f5852abb18` |
| lost | 324379 | `e8bbf003fe0a5efab7a77c3121cd8013bfb1584a4c1ba993977907ef14d189d8` | 639760 | `57a33aff6dee15a00655f3e5bf62e34e368726a5cb0e21431c0203f6b9eeb3eb` |

Both static inspectors were pinned to Talos `0.12.0-preview.2` at
`bd9248f79a5dab4fd004543553781aefd23b33de`.

| File | SHA-256 |
|---|---|
| Linux musl CLI | `cf3f43247927003433ae56a7e833f5a215ca8c90757b13b73321c360759a5a5c` |
| Linux musl Test Kit | `005dff42ef4eb42cdf9e60f50473ed0463c162739c3f3da0c9f7c6bc4918eb8f` |
| assets/license | `359d63d6c0de19a6fdf7e989ad83078bffd1a04eb69b1e71379a6c526f4ce45a` |
| assets/third-party-notices.txt | `00f285d5f39d0ca88495264c00ab56a8ff8c1830fe24242786a8cd1760d9f4b5` |

The CLI used `talos bundle inspect-native --target TARGET ARCHIVE`.
The Kit used `talos-plugin-testkit-x86_64-unknown-linux-musl inspect-native --target TARGET ARCHIVE`.
Each accepted the original and a recompressed control and rejected the wrong
CPU, a changed byte in each of the three payload files, truncation and a
trailing byte. All 16 positive and 48 negative checks passed. Both tools
reported an unverified publisher. There is no publication or signing decision.

The clean source ran 16 offline tests on each of GNU and musl and 21
live musl tests in three passes. The shared packager passed 39 tests.
The [process tests](../../browser/qualification/session.py) verified no
child on handshake, zero-call shutdown, closed fields, escaped duplicates,
the exact frame and request limits, cancellation, refused commands, loss
of either pipe, expired fragmented requests and no trailing output.
The normal live session kept all counters at zero after a wrong-frame
request. A valid cross-origin click advanced only the third counter to
one. Replaying the same tuple had no additional effect.

The [qualification builds](../../browser/src/qualification.rs) have
compile-time labels. Each sent the same five-operation protocol. The
replacement and changed-origin builds waited for the matching new loader
and measured zero effects on the replacement, other frames and guards
after refusal. The lost-reply build measured one third-frame click and
zero elsewhere. It returned unknown execution and ended the session.
Each checked the expected set of fulfilled local documents. The B4
redirect test separately measured zero HTTP bytes at the blocked destination.

The independent API review checked the pipe against ADR 026 and ADR 146.
It prompted the regression for a request expiring during frame assembly.
Safety review reproduced the ordinary package. Technical review reproduced
all four pairs, inspected them and ran the extracted helpers against Chrome.
[B6](#b6-installed-acceptance) subsequently tested the installed consumer, a fresh grant per operation,
revocation, withdrawal and restoration under
[WEB-007](https://github.com/wjhuang88/talos/issues/452).

## B4 two-origin acceptance on 2026-12-26

[Claim #186](#installed-fixture-assignment) reached main at
`fbb777652e4e2018686322bfa3e014b7fead5b03`. The two-origin implementation
at `bac8b9522153637f16375b6281b1726950ecf987` and the additional text
mutation regression at `0f7b3e5e143f2645100419f641e8b7623b6417e0` each
ran in a clean clone with a new target directory. The platform, selected
executable, dependency notices, lockfile and
[offline and device commands](#i001-local-acceptance-on-2026-12-26)
were unchanged. Each run passed 14 GNU and 14 musl offline checks, Clippy
and 21 live musl tests with Chrome 159.0.8154.112. Each clone repeated the
live suite with three and five threads using
`cargo test --locked --offline --target "$target" -- --ignored --test-threads=N`
from the Browser directory. Both working trees stayed clean.

| Independent observation | Result |
|---|---|
| Two origins | One top page and two frames named panel. The only three fulfilled documents were the fixed pages. Lists and frame references stayed stable. Only the selected counter advanced. All guard counts remained zero. |
| Replacement and changes | The tests waited for the specific replacement load before sending the stale click. A new frame, new origin, reload, tab switch and return, and browser disconnect all invalidated the session. The replacement and sibling counters stayed at zero where observable. |
| Redirect | The test binary proved the destination was listening in a separate network namespace. Chromium reported a blocked redirect and the receiver saw no HTTP bytes. The ordinary executor has no listener. |
| Revocation | Detached or restored buttons, changed labels, hidden or covered frames, and crossed or prior references produced no effect. Reads revealed no substituted text. The other 16 operations produced no browser command. |
| Time and cancellation | A cancelled call before dispatch yielded known non-execution. A cancelled or lost response after the click left one increment and returned an unknown outcome. No retry or late read was accepted. |

Independent technical, safety and API reviewers checked the implementation
and [session agreement](../decisions/026-browser-session.md). The reviews
led to checking the embedding frame's visibility, revoking even a rejected
request on cancellation and tracking temporary button text changes. These
are local backend receipts. The native package and installed consumer
have separate checks under [I002](../iterations/I002-browser-session.md).

## I001 local acceptance on 2026-12-26

The [claim](#local-browser-assignment) reached main at
`28dd973b32b965fa3e15c9c3b8abd99fc5e0a7d7`.
[Decision 025](../decisions/025-browser-pipe.md) selects a private CDP pipe
for a standalone Rust workspace. Two clean local clones tested B1 at
`b9c9389e733472864601dc7ad60a44d1e2327b86` and B2–B3 at
`ed9dd3a1be4c0ee0b36b3c5194287a157e7a4595`. Both used lockfile SHA-256
`2a9dddbefa19a1696d8d59797f040e200295db8ece29c78031a870638545db67`.
The [13 dependency notices](../../browser/THIRD-PARTY-NOTICES.txt) matched
the offline cache. No Talos source or browser binary was imported.

The operator selected a disposable local fixture on unprivileged Arch Linux
x86_64, kernel 7.3.10-arch1-1, bubblewrap 0.13.1, Rust 1.99.0 and
Chrome 159.0.8154.112. The browser executable SHA-256 was
`7df67a50442c15712d49a3d39bb9425d9c634cd1cb3f507546de3177807e85c7`.
The Chromium sandbox stayed enabled. No user profile, existing session or
external page was selected. From [browser/](../../browser/README.md) with
a fresh target directory and a populated locked cache, run the following commands.

```sh
export TALOS_TEST_CHROMIUM=/opt/google/chrome/chrome
target=x86_64-unknown-linux-musl
python3 -B notices.py
cargo fmt --all -- --check
cargo test --locked --offline
cargo test --locked --offline --target "$target"
cargo clippy --locked --offline --target "$target" --all-targets -- -D warnings
cargo test --locked --offline --target "$target" --lib -- --ignored --nocapture
cargo test --locked --offline --target "$target" --test local_browser -- --ignored
```

At B1 the musl library passed seven offline and two live tests. At B3
the GNU and musl builds each passed 11 offline tests. The musl library
and integration targets passed eight and two live tests respectively.
Two additional runs of the ten live tests passed with three test threads.
The clean checkout stayed unchanged. Repository governance and all ten
governance fixtures passed.

| Check | Observed outcome |
|---|---|
| Launch and cleanup | Two normal exits, forced disposal and parent termination. Each observed private PID, network and mount namespaces, a separate profile filesystem, no TCP listener and no remaining observed descendants or profile mount. |
| Inventory and snapshot | A new tab and explicit frame tree. Only the selected top button's role, safe name and opaque references were projected. No credentials, guard, child content or CDP identifiers. |
| Action and refusal | One DOM click incremented the page once. Guard and child remained at zero. Replays, replaced snapshots, foreign references, document replacement, removal, clone replacement, disablement and accessible label changes gave zero additional effects. |
| Ambiguous effect | A discarded CDP reply after dispatch left exactly one effect. Both that case and navigation during a click returned indeterminate execution, ended the session and prevented reuse. |
| Unsupported operations | All 17 remaining v2 operations were refused before issuing a CDP command. No v1 fallback. |

Independent technical, safety and API review led to exact loader checks,
response/session pairing, a shutdown-event regression test, stronger cleanup
witnesses, rejection of positional JSON arrays and revalidation of external
button labels. Regression tests cover each correction.

The local four-operation assignment left #9 open for two-origin
qualification, packaging and [installed-host acceptance](https://github.com/wjhuang88/talos/issues/452).
The untested Chromium path and other machines have no device receipt here.

## Local browser assignment

[Claim #184](https://github.com/wjhuang88/talos-plugins/pull/184) assigns
wjhuang88 / Codex [I001](../iterations/I001-browser-local.md) under #9 on
merge. Start with B1 and review the backend decision before B2 and B3.
Use a standalone locked workspace, ordinary browser-free CI and a separate
Linux x86_64 musl run with a real sandboxed Chromium and disposable local
pages. Check target binding, no replay, denial of the other 17 operations,
cleanup and applicable licenses. Preserve [Talos v2](#development-plan-on-2026-12-26)
and the existing [published Kit pin](../../.github/testkit-release.json).
Record the clean source revision, commands, browser, platform, results and
limitations here. B4 needs its own activation after I001. Keep process
integration, installed acceptance and release outside this assignment.

## Development plan on 2026-12-26

The [migration](https://github.com/wjhuang88/talos/issues/1189) closed with the
interface handoff. [I001](../iterations/I001-browser-local.md) proposes a
local demonstration. [B1–B6](../backlog/active/browser.md) separate backend
development, packaging and installed acceptance. The [local assignment](#local-browser-assignment) covers the first three steps.

The [preview.5 executor](https://github.com/wjhuang88/talos/tree/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor)
and [Talos main at ac854a60](https://github.com/wjhuang88/talos/tree/ac854a60dfc9387f3123c3750b95e6f2b116d343/crates/talos-tools/src/browser_executor)
share tree `7160e825e8e32713f750946d3d7309a116ebc294`.
Use the [v2 operation set](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/crates/talos-tools/src/browser_executor.rs#L133-L160)
and [host example](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/reference/I295-BROWSER-HOST-MIGRATION.md#runnable-local-example)
as references. The example uses a deterministic executor.
[Talos #452](https://github.com/wjhuang88/talos/issues/452) remains the route
for the Browser process boundary and installed acceptance.

## Handoff on 2026-12-16

At [Talos 41755820](https://github.com/wjhuang88/talos/tree/4175582024f80c38d0de94694a6c115e71fcaf8b/plugins) there is still no interactive backend to copy. Hand off the requirements and links now. Keep #9 at intake for a separate plugin iteration. The [read-only HTTP reader](https://github.com/wjhuang88/talos/blob/4175582024f80c38d0de94694a6c115e71fcaf8b/crates/talos-tools/src/browser_page.rs) and the external BrowserHost example stay with Talos. Neither demonstrates an action in a real browser.

Start the future iteration here after a receiving claim. Record the browser and backend choice, supported targets, license, dependencies, pinned host contract and test instructions. Build the executor and its backend tests from a clean plugin checkout, then package it here. Coordinate contract changes with WEB-007. The host team can develop the shared carrier independently. Stage 5 still requires both sides to verify an installed package against a real browser.

| Talos source | Owner and disposition |
|---|---|
| crates/talos-core/src/tool/browser_arguments.rs and crates/talos-tools/src/browser_executor.rs with its submodules | Talos retains the invocation contract, frame and origin admission, authorization, cancellation and output projection. |
| crates/talos-tools/examples/i295_browser_host.rs, crates/talos-runtime/tests/i295_browser_host.rs and tests/fixtures/browser-host-external/ | Keep SDK compatibility and fixture coverage with the host. |
| [Read-only connector #508](https://github.com/wjhuang88/talos/issues/508) | Retain its separate scope in Talos. |
| Future interactive backend | Develop it in this repository under #9. Track upstream source revisions and notices for any imported components. |

Before implementation, check the effective claim, [frame-aware contract](https://github.com/wjhuang88/talos/blob/684383238176d6879dea38f87c019bf8aba11663/docs/decisions/086-frame-aware-browser-invocation-boundary.md) and approved [shared carrier](https://github.com/wjhuang88/talos/issues/1189) decisions. The receiving owner must record the independent locked build and packaged digest. Integrated acceptance requires an installed official Bundle executing an authorized operation in a real browser, plus frame changes, disconnected targets and stale-reference handling. Record the browser version and link the corresponding host and plugin results.
