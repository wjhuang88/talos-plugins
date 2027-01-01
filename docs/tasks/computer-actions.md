# Native window observation and actions

Status: In progress

[Plugin #210](https://github.com/wjhuang88/talos-plugins/issues/210) ·
[Windows #1583](https://github.com/wjhuang88/talos/issues/1583) ·
[Unix #1629](https://github.com/wjhuang88/talos/issues/1629) ·
[Visual selection #1650](https://github.com/wjhuang88/talos/issues/1650) ·
[Claim #211](https://github.com/wjhuang88/talos-plugins/pull/211) ·
wjhuang88 / Codex

## Assignment

[I006](../iterations/I006-computer-actions.md) implements the native side of
COMPUTER-008 under [decision 029](../decisions/029-computer-actions.md).
Keep [#10](computer-extraction.md) for 0.1.0 maintenance. The new assignment
covers the native adapters, capability declarations, isolated fixtures,
conformance, packaging and qualification of new operations. Talos owns
the public protocol, supported versions, approvals, model disclosure,
execution loop, recovery and acceptance of the installed TUI and SDK.

The [native Windows run](#windows-x64-isolated-result-at-96-dpi) and
[installed TUI and SDK](#installed-windows-clients) qualify the original
0.2.0 preview source in isolated applications. See the
[Windows distribution record](../releases/computer-0.2.0-windows.md),
[remaining device checks](#next-windows-operator-checks) and
[five-target matrix](#c8-platform-preflight). All published 0.1.0 files
remain unchanged.

## One visual interface

For new trials go directly to the [five visual candidates](#five-visual-candidates-for-talos)
and the [device handoff in Chinese](../computer-visual-handoff.md).

Use the [current contract](../../computer/actions/compatibility.md) for
I006 / C8. [Talos COMPUTER-010](https://github.com/wjhuang88/talos/issues/1650)
owns the [SDK and TUI selection](https://github.com/wjhuang88/talos/pull/1652)
on Windows, macOS, X11 and Wayland. The approved process entry remains
`--actions PID`, `talos-computer` 0.2.0, schema 4, protocol 1,
`computer` 1.0.0 ABI 1 and `talos.computer.executor/v1`. Every selected
visual route must return exactly the same twelve ordered operations
in the first [visual.json](../../computer/actions/visual.json) result. Compare the
complete array before opening. Deny partial offers, including the
previous nine-operation experiment. Retain `--session` and the separate
image-free action package for their own clients. Never downgrade in
flight. None of these new builds is a public release.

| Native target | Clean local build at the repository root | Application and permission boundary |
| --- | --- | --- |
| `x86_64-pc-windows-msvc` | `python -B scripts/test_computer_fixture.py x86_64-pc-windows-msvc --actions --output target/win-full` | [Windows](../../computer/actions/README.md#windows-images-and-directed-input) UIA and WGC, same unlocked desktop and integrity, qualified canvas and Edit |
| `aarch64-apple-darwin`, `x86_64-apple-darwin` | `python3 -B scripts/test_computer_fixture.py "$target" --visual --output target/mac-full` | [macOS 15+](../../computer/qualification/macos/README.md#complete-local-actions) AX, Screen Recording and event-post access separately, empty helper environment. Intel remains secondary |
| `x86_64-unknown-linux-musl`, `aarch64-unknown-linux-musl` | `python3 -B scripts/test_computer_fixture.py "$target" --visual --output target/linux-full` | [GTK 4](../../computer/qualification/linux/actions/README.md#complete-local-actions) AT-SPI, same local login, explicit X11 or [dedicated Sway](../../computer/integrations/sway/README.md) |

Set `target` to the exact native triple and use a new output directory
per row. Each Linux CPU has **one** `linux-visual` file. X11 uses
XComposite. The Wayland path verifies the two compositor peers and
captures a specific native toplevel. Stock Sway cannot identify all
covering surfaces. Sway 1.12 with the separate `talos_scene_v2` check is
required. The helper has no authority to install or configure it.
GTK and AppKit keys require the qualified application's explicit
cooperation. Keep all images local and temporary. Validate independent
effects and a protected neighbor. See the [platform and design comparison](../../computer/actions/compatibility.md#comparison-and-provenance).

### Complete visual sequence and semantic effects

Use [the operator guide](../computer-visual-handoff.md#本轮逐项核对)
and clean qualification source `38e75def613b761a19a6395be946b5798fce7c8c`.
The [original five candidates](#five-visual-candidates-for-talos) stay
in place. Build locally from the qualification source for any execution.
Use its test applications, including the vertical scrollbar and the
independent count checks, instead of the older fixtures in the handoff.
There is no production change, new host acceptance or distribution.

[visual.json](../../computer/actions/visual.json) matches the sample
in Talos `79afac93` byte for byte (SHA-256
`ad1b3b7630bbdfa42fd7902f683af85b089aa188b778efe8e9d223feb510b88e`).
The [client](../../scripts/qualify_computer_actions.py) checks the
explicit selection before opening. A Windows legacy action exchange
may return seven or twelve names. A Unix legacy action exchange requires
exactly seven. The older session retains six. Only mask 15 of the 16
[ordered suffixes](../../computer/actions/vectors/README.md#read-the-result-matrix)
admits visual work. Neither a passive declaration nor a synthetic result
establishes a working device.

The `sample` case follows the twelve requests in order. Use each of the
four distinct observations for at most one action in the approved fixture.
Check the application's state and guard synchronously
after every effect. Stop on a missing or incorrect result even if the
helper or event line indicated success. In other cases with the same
full declaration check the three operations absent from the sample.
Require the correct semantic inventory, one intended semantic activation
and one whole edit replacement. See [the effect checks](../../computer/actions/compatibility.md#evidence-for-every-operation).
Keep installed-client application and window selection, local capture,
model disclosure, approval for each action, revocation and reconciliation
with Talos. Stop when any prerequisite is missing. No implicit fallback.

| Route | Evidence and its scope | Pending or blocked |
| --- | --- | --- |
| X11 | Private Xvfb on x86_64 and ARM64, 27 cases per CPU. The extended `all` and `sample` cases both passed at 1× and 2× | Physical Xorg. No credentials or changes to access control |
| Wayland | Same helper per CPU, isolated Sway 1.12 with `talos_scene_v2` and wlroots 0.20.3. Both CPUs passed 30 scene cases including nine barriers and 25 extended cases at 1× | Dedicated physical login. Stock Wayland lacks the required proof |
| Windows x64 | [Native hosted desktop](https://github.com/wjhuang88/talos-plugins/actions/runs/53124676432/job/164507553848), 96 DPI. All 13 semantic and 26 visual cases passed | Physical 200% scaling and a second monitor |
| macOS | [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/53124616991/job/164507357627) and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/53124616991/job/164507357630) compiled and checked the new AppKit application without a desktop. [Earlier obstruction](#appkit-visibility-after-launch) blocked positive capture | Require an unobstructed local console, 18 + 14 cases. AX, recording and posting access are distinct. Intel remains secondary |

#### Isolated application results on 2027-01-01 UTC

[PR #248](https://github.com/wjhuang88/talos-plugins/pull/248#issuecomment-8278759292)
merged at `4df48fdc87d8b32d91e558ece7181534fdee5433`. The qualification
source above differs only in documentation. All interactive jobs used
fresh local builds of this merge and only the approved disposable test
applications. They kept the pixels local. The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/53122835394)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/53124616991)
builds each reproduced the five original TBNDs byte for byte. Both
batches passed independent offline inspection with Test Kit
0.12.0-preview.2, ten accepts including restorations and forty expected
refusals per batch. The three interactive jobs also reproduced the
corresponding package and helper digests. No downloaded helper ran.

The [Windows job](../../.github/workflows/qualify-computer-actions.yml)
used `visual=true` on 10.0.26100. It followed the original order without a preliminary
semantic invocation in `sample`. The application received one −120 wheel
step, one mouse press and release, one Right pair and one insertion.
It checked the changed detail state and `L中文✓R` with the caret at 4.
The separate semantic `success` case observed the controls, invoked one
button, observed again and replaced the edit with `目标✓` once. The
lost scroll receipt left just one scroll. All guard counts were zero.
The WinForms semantic and visual fixture SHA-256 values were
`4af92ebaad16aca1ec8d0a3254e6f3af41d699b6418a83bfd920beb726a9348b`
and `e6563a510a686d1876f57c7fd82db7d93823627340a2a3613119eb3c29bf8c7e`.

The [x86_64](https://github.com/wjhuang88/talos-plugins/actions/runs/53124681130/job/164507569133)
and [ARM64](https://github.com/wjhuang88/talos-plugins/actions/runs/53124681130/job/164507569459)
Linux jobs selected [`linux-full`](../../.github/workflows/qualify-computer-visual.yml)
with local button and action approval. Both matched the ordered case results of the local Arch
Linux x86_64 run with GTK 4.24.2. Each Wayland `sample` verified one
native `xdg_shell` window, its PID, handle and scene, four capture
requests and the GTK application's own surface and event checks.
Xwayland was disabled. These results cover the dedicated compositor
and the registered input receiver only.

The [private Linux commands](../../computer/qualification/linux/actions/README.md#complete-local-actions)
used a simulated login service, new isolated applications and real AT-SPI
delivery. Both routes passed the semantic checks and the new sample.
The vertical scrollbar moved once from 5 to 6, the target clicked once,
the registered controller received one Right pair, and insertion produced
`L中文✓R` at caret 4. All protected counts were zero. The separate
[extended case](../../computer/qualification/linux/actions/full.py)
verified an independent semantic activation, a pixel activation and the
literal replacement `目标✓`. Local Arch GTK executable SHA-256
`a7e5187966a8262eae29b377982308a6ce0edb302adee2b14c2ef8f98c949223`.
The independently reproduced x86_64 package and helper match the table
below. Test Kit 0.12.0-preview.2 verified all five original archives
offline, with ten accepts including restoration and forty expected
refusals. The local rebuild separately passed two accepts and eight
refusals. No downloaded helper was executed.

The first GTK test stopped at request 5 with `stale_target`. The
[GTK hit test](https://github.com/GNOME/gtk/blob/4.24.2/gtk/a11y/gtkatspicomponent.c#L52-L76)
can resolve a different internal child at the center of the thumb.
An independent isolated AT-SPI query identified the retained range
at (190, 120) on the track. The corrected fixture uses that logical
point at each scale. The original hit test and mask remain in force.
No replay in the failed session. Previous physical results retain
their original scope under [decision 024](../decisions/024-computer-source-acceptance.md).
No new physical, model or installed-host result is claimed.

### Offline offer and delivery checks

The [consumer vectors](../../computer/actions/vectors/README.md)
compare a proposal based on Talos `4f9bc9c5` with the selectors at
[`79afac93`](https://github.com/wjhuang88/talos/pull/1652).
The proposal's semantic offer and 16 possible visual extensions are
test inputs only. Keep all five [visual candidates](#five-visual-candidates-for-talos)
and [their strict contract](../../computer/actions/compatibility.md).
The older button and semantic receipts stay tied to their original
packages. Neither host revision negotiates a partial visual profile.

Run the [offline checks](../../computer/actions/vectors/README.md)
before device work. They pair the four recorded batches with their
target and digest, exercise malformed offers and separate consent
from capability, model support and current eligibility. The session
tests cover all four gestures under 15 observation conditions, including
revocation at delivery, uncertainty and spent references. Two synthetic
PNGs check framing and masking. These checks add no native device,
installed-host or model evidence. No selector or release changes.

### X11 refusal checks

The [host baseline](https://github.com/wjhuang88/talos-plugins/blob/1dc92d0fd8a5e34cc343ed7c8532c16b831036e2/computer/actions/profiles.json)
with 16 visual suffixes and three sample transcripts was for comparison
only. The current button sample requires all twelve names. Keep the
old selectors and the strict ADR-178 selector separate. Use the
[offline X11 inputs](../../computer/actions/vectors/README.md#x11-refusals)
and [six refusal groups](../computer-visual-handoff.md#x11-拒绝场景)
for both Linux CPUs. No credentials or access-control changes are
permitted. Never switch routes automatically.

The isolated selector comparison on Linux x86_64 used Talos
`79afac93662eea5413a3612829c40658953a4439` and synthetic variable
lookups. The original `Desktop::read` admitted three local display
forms and rejected 26. Comparing the three selections against all
29 launch inputs gave three matches and 84 refusals. The legacy
capability check and six action selectors agreed on all 18 offers
and rejected the 26 invalid suffixes, including one unknown enum name
rejected at decoding. This checks extracted functions only. Keep
installed TUI and SDK behavior, real login changes and independent
device counts with their own evidence.

### Local full-profile verification

At [735de732](https://github.com/wjhuang88/talos-plugins/commit/735de732c6afc00615058db3714d36c316b15ffc)
on Arch Linux x86_64, Rust 1.99.0, Python 3.14, GTK 4.24.2,
the Linux visual build above from a new clean clone reproduced both the
helper and TBND. The [pinned Kit](../../.github/testkit-release.json)
0.12.0-preview.2 accepted the exact package with `inspect-native`.
The claim is static inspection with unverified publisher.

| Object | Bytes | SHA-256 |
| --- | ---: | --- |
| `x86_64-unknown-linux-musl` TBND | 1931366 | `29b6c76989e0ab9e5bd795eeaa137952c7ff165e9f7621ac1eaf9b17cd9a4501` |
| `plugins/talos-computer/helper` | 6850552 | `93160a074482642bdab4a857cf26dad1c4cff279780a7e788e51fdb3ee91dcdd` |

The 26 sample requests and the complete capability list round-tripped
via the [Talos core types](https://github.com/wjhuang88/talos/blob/1e7aa00662f6527100ad77dafa01bd1da7d97f43/crates/talos-core/src/computer.rs).
Locked package tests and four Linux musl feature selections passed.
Clippy checked the Linux visual build, both MSVC profiles and the three
Apple Silicon profiles. The five Computer Python test files and CI
routing tests passed with the Windows-only file-sharing test skipped
locally. `python3 -B scripts/check_computer_notices.py --strict` matched
59 native and nine optional visual dependency records across all five
targets. The Wayland client and protocols are locked in the
[Computer workspace](../../computer/Cargo.lock) with
[their inventory](../../package/COMPUTER-LINUX-VISUAL-INVENTORY.tsv).
The private compositor, GTK and AppKit sample integrations are outside
the packages.

Use [verify.sh](../../computer/qualification/linux/actions/verify.sh) with
the [documented setup](../../computer/qualification/linux/actions/README.md#complete-local-actions).
All display checks below used private unprivileged Bubblewrap namespaces,
synthetic apps, an actual accessibility bus and a simulated login1.
Only the local fixture and helper had authority for these operations.

| Arguments | Independent observations |
| --- | --- |
| `x11 --approve-local-buttons` and `x11 --approve-local-actions` | 35 button and 25 extended cases, including 1× and 2×. No guard effects |
| `wayland --approve-local-actions sway` with the local scene extension | 30 button and withdrawal cases and 24 extended cases at 1×. Nine barrier diagnostics are part of those 30. No late image, unintended click or guard effect |
| `wayland --check-stock-sway sway` | Plain Sway refused the image, zero click and guard effects |
| `wayland --check-visual-refusal` on niri and with `sway` appended | Each refused four image requests and one stale write with no X11 connection or effect |
| `wayland --approve-local-buttons sway` | Ten independent source checks. Only the selected source was read, no helper launched |
| `x11` and `wayland` | Each separate `linux-actions` compatibility run completed the original suite and 41 additional cases. Local helper SHA-256 `df56bf65aa1625dbe329e6b726887781b178880bce2c1c0fb91baec17ea854ab` |

Independent reviews identified the following corrections. Keep the
counterexamples in the regression suites.

* Require a delivered image and single-use binding, check cancellation
  again after native queries, and reject a changed Windows hit even
  after the last edit selection check. A sent message alone cannot prove
  a handled wheel, edit or key. Require a target-specific change.
* Recheck Mac disclosure after window queries and require both halves
  of the same tagged key on the retained responder. Keep the original
  [18 button cases](../computer-macos-handoff.md) separate from the 13
  new AppKit cases. Preserve the [containing-layer refusal](#appkit-visibility-after-launch)
  before any pixel acquisition.
* A non-focusing overlay was absent from the Sway tree. Check the
  display and capture scenes and invalidate even transient popups.
  A blocking IPC query can delay login signals. Query before the final
  asynchronous login check and finish with a nonblocking event check.
  A native compositor lock can precede the first surface. The test
  exercises all three barriers with each form of revocation.
* GTK's visible character count can omit a hidden suffix and pictures.
  The original caret-only check and then the count-only scan both
  accepted bad replacements. The fixed cases reject the write and
  preserve both pictures and protected text. Limit use to known
  non-private plain editors. Refuse a malformed session or window
  reference before the fixture can issue any native operation.

For native x86_64 and ARM64 coverage of the complete Linux application,
use the [manual Linux matrix](../../computer/qualification/linux/actions/README.md#manual-linux-matrix).
The same source-built helper serves X11 and nested Sway. On x86_64, an
isolated, network-free Podman comparison with the local helper from
[ec7acd3a](https://github.com/wjhuang88/talos-plugins/commit/ec7acd3a30c4c7ad03f9be52678803d184e5a3c0)
and Ubuntu GTK 4.24.1 reproduced the 25 X11 and 30 + 24 Sway checks.
The nine capture fences all reported zero late images. Both suites used
a private test login service.

### Visual actions across Linux login changes

On 2026-12-31 UTC a clean build at
[`96824668`](https://github.com/wjhuang88/talos-plugins/commit/96824668f98d4b6c97d59828852d31c53f686ab1)
reproduced the x86_64 helper and package above, byte for byte with
[main at ec7acd3a](https://github.com/wjhuang88/talos-plugins/pull/240#issuecomment-8259542091).
The [guest procedure](../../computer/qualification/linux/actions/seat.md)
and [four additional cases](../../computer/qualification/linux/actions/seat.md#complete-visual-actions)
used nine separate diskless QEMU 11.2.0 KVM boots. The only targets
were new GTK fixtures. There was no network outside the guest, host
desktop, forwarded input, shared directory or persistent disk.

| Local test input | SHA-256 |
| --- | --- |
| Initial GTK application | `05ef9c45bd63a7c7d0f1fe9dd36cbe765c3f603cb561f3e45a109c02e45ed561` |
| Extended GTK application | `881cba5bcf502a4f94670a705b3c7c1eaca7a255d75617293051dd30c3aa9065` |
| X RECORD counter | `3d1ca3736d746bfc228a84c3bdba299bf833db19dcae0f0785c58ba8f8a4a396` |
| Sway with the private visibility check | `eb6276b57f1d2ff110c4a732638e7d6cd8184c0d983668b66923b4567981c92a` |

Linux 7.3.11-arch1-2, PAM and systemd 263 registered the local
graphical user on seat0 and tty1 with the guest's real logind. GTK
4.24.2 and AT-SPI 2.62.2 used Xvfb 26.1.0 or a native Wayland toplevel
on nested Sway 1.12 with `talos_scene_v2`, Pixman and Xwayland disabled.
The helper had only the approved session bus and route variables.
The controller switched VTs in a fixed order and checked login exits.
The driver checked the active VT and the corresponding logind state.

| Check | X11 | Wayland |
| --- | ---: | ---: |
| Withdrawal refusals in the [five original cases](#diskless-linux-login-and-lock-checks) | 20 | 10 |
| Extended application cases with independent readback | 6 | 6 |
| Withdrawal refusals in the four additional cases | 25 | 25 |
| Logins terminated with an unused reference | 2 | 2 |

On each backend the six cases together exercised semantic activation, pixel
activation, scroll, all eight registered key pairs, replacement and
insertion. The other cases covered an unregistered editor, ignored or
diverted delivery and a discarded receipt. There were no guard or
duplicate effects. No uncertain action was retried. The refusal of a
confirmed insertion's consumed reference under a new request ID and the
unregistered key check are separate from the withdrawal counts.

Each of five extended withdrawal groups held independent observe, click,
scroll, insert and key requests. These covered setting the lock hint,
setting then clearing it, switching VTs, returning before use, and a
live locker. All 80 withdrawal probes across the nine boots returned
`stale_target` with zero effects within the ten-second test bounds.
The lockers (i3lock 2.16 and Swaylock 1.8.6) reported ready and GTK
lost activation while `LockedHint` still read `no`. The driver never
targeted the locker or attempted to unlock it. Each locked guest was
discarded.

Review caught a blind spot in the first X11 measurement.
[X RECORD](https://www.x.org/releases/current/doc/recordproto/record.html)
only includes new connections with `FutureClients`. Exclude the early
measurements. In each final extended X11 withdrawal group the observer ran before
the first helper connection through application readback and the last
helper exit. It saw exactly four GetImage requests, all accounted for
by the four preparatory observations. No Wayland read count is inferred.

For each termination, the controller held both pidfds while the pipes
were open. Within ten seconds of ending only that test login, both
processes exited, the session and its cgroup disappeared and logind
remained active. Physical logins, ARM64 system transitions, other
lockers, installed-client supervision, macOS permissions and Windows
device checks remain separate. No distribution or external model
transfer took place. The following milestones retain their original
scope and source revisions.

### Five visual candidates for Talos

Use [the operator guide](../computer-visual-handoff.md) for the next
physical test. Preserve the 0.1.0 and Windows preview results and the
[I445 semantic receipt](https://github.com/wjhuang88/talos/issues/1629#issuecomment-8242400505).
The visual packages below are local, unsigned and unpublished.

The [#240 producer](https://github.com/wjhuang88/talos-plugins/pull/240#issuecomment-8259542091)
at `ec7acd3a30c4c7ad03f9be52678803d184e5a3c0` used the
[native build commands](#one-visual-interface) with Rust 1.99.0 and
Python 3.14. The [reviewed build](https://github.com/wjhuang88/talos-plugins/actions/runs/52987888576)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021)
produced identical TBNDs and helpers per target. Use the whole TBND
SHA-256 for selection. The version and file name alone are ambiguous.

| Native target and main job | TBND bytes | TBND SHA-256 | Helper bytes | Helper SHA-256 |
| --- | ---: | --- | ---: | --- |
| [`x86_64-unknown-linux-musl`](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021/job/164101356637) | 1931366 | `29b6c76989e0ab9e5bd795eeaa137952c7ff165e9f7621ac1eaf9b17cd9a4501` | 6850552 | `93160a074482642bdab4a857cf26dad1c4cff279780a7e788e51fdb3ee91dcdd` |
| [`aarch64-unknown-linux-musl`](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021/job/164101356496) | 1911268 | `f92e64f574a486302f6a856dab8de4b0ed5710f5652b95004da3daa06ddbf11a` | 6777568 | `af9dd99fc4aecc5f4e405847201e39df9a674b3e192d504e581537bc8bdd9f34` |
| [`x86_64-pc-windows-msvc`](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021/job/164101356658) | 341587 | `cb227a805ea49db43a8a0afba6f4965e00fd8bdf80055d311e0c33becc3d57ca` | 840704 | `063532ef48451a834941d879f9e92c94c03034a9088777a691c76283defacaa4` |
| [`aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021/job/164101356064) | 437491 | `af117a3260d547307bb3ce1131eb3fc8037bfa60ca16ba9480fbd3247e4c1fa5` | 1221024 | `e2a14836b3d654ad46df0fe8f8d8c4d9da1ff197e460f9f27715a57d74fa3535` |
| [`x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52999352021/job/164101356640) | 452490 | `e57d98a933fc37ee19141f373ff83ef92bcc8ad9b7721201b8cabce6ade7a72a` | 1229664 | `9c593e508c0aed95bb3c31f1dfdcc3d9f1c369daf23acd9fc5f2d95d57a7e024` |

The read-only directory `bundles/computer-0.2.0/ec7acd3a30c4/` on the
shared machine contains 45 files. Check `SHA256SUMS` itself against
`79fd1df873aa2c1bf614688b20c1e5dc2710afa8763e6569cccbb83ef7d52743`
before checking its 44 entries. The SHA-256 of `manifest.json` is
`ac504b106e31d0c9dd85eb962069a434ad5bcd893f966a4295209752b671a2fa`.
See `BUILD.md` for environment and launch commands, `EVIDENCE.md` and
`inspection/` for the original checks, and `apps/` for the source of
the synthetic targets. The two example PNGs are generated data.
Only the x86_64 Linux file in `source-local/` was built on this machine.
The other four under `ci-static-only/` are for offline inspection.
Never execute downloaded helpers. Build from source on each device.

For each of the two batches the [pinned Test Kit](../../.github/testkit-release.json)
0.12.0-preview.2, Kit 0.12.0-preview.5 and Talos 0.12.0-preview.5
agreed in offline `inspect-native` checks. There were 30 accepts and
120 rejections per batch across the three readers. Checks included all
other targets, truncation, appended data, mutation, removal and restoration.
Inspection leaves publisher trust unverified.

The [Talos #1652 merge](https://github.com/wjhuang88/talos/issues/1650#issuecomment-8269236990)
at `79afac93662eea5413a3612829c40658953a4439` includes the
[TUI](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/docs/reference/COMPUTER.md#full-visual-tasks)
and [SDK](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/docs/reference/RUNTIME-SDK-CONTRACT.md#L417)
selectors. Its [visual sample](https://github.com/wjhuang88/talos/blob/79afac93662eea5413a3612829c40658953a4439/crates/talos-tools/src/computer_host/local/actions/visual.json)
matches [the producer sample](../../computer/actions/visual.json) byte for
byte. The Talos owner independently checked the 45 files, 64 sample
frames, 26 request and result pairs and five references to two generated
PNGs. All four routes required the full array. All 26 invalid suffixes
were refused. The 57 host and native boundary tests, 13 CLI tests and
two entry tests passed.

On 2027-01-01 UTC the Talos owner used a temporary x86_64 Linux
installation at that merge. The producer independently hashed the
installed CLI 0.12.0-preview.5 and obtained SHA-256
`52725b50f8b0d658a738c8108c9925b6f942702e4145d8bb21fb44e7ea3d1725`.
The SDK accepted the local x86_64 file for X11 and Wayland, filtered
model support and shut down. With a private home and no display or
bus, the installed TUI reached each route's setup prompt, checked the
target and digest, declined with Escape and confirmed status off.
Neither check launched the helper. The other four packages received
digest checks only from the host owner. Approved installed-client
effects remain with Talos.

| Isolation and build | Evidence | Outstanding |
| --- | --- | --- |
| [Windows x64 at ec7acd3a](https://github.com/wjhuang88/talos-plugins/actions/runs/52999540137/job/164101999792) | Native hosted 10.0.26100, 96 DPI. All 13 semantic and 25 visual cases passed, including ignored input and a lost receipt. Zero neighbor effects | Higher DPI and a physical second monitor |
| [Linux x86_64 and ARM64 at ec7acd3a](https://github.com/wjhuang88/talos-plugins/actions/runs/52999545189) | Each passed 35 X11 button cases. Four image requests and a stale write were refused on stock Wayland | The tests used a private login service |
| [Both CPUs at a65b9f1e](https://github.com/wjhuang88/talos-plugins/pull/242#issuecomment-8261240492) | Each reproduced the exact Linux package and passed 25 extended X11 cases and 30 + 24 dedicated Sway cases. The nine capture barriers count within the 30 | Simulated login1. Stock Wayland still has no approved visual source |
| [Linux x86_64 guest logins](#visual-actions-across-linux-login-changes) | 80 withdrawal refusals and four terminated logins with real logind in nine separate boots | Physical login changes and ARM64 transitions |
| Both native macOS jobs in the table above | Built the full fixture and checked startup without a desktop. [Earlier hosted checks](#appkit-visibility-after-launch) stopped after 3 of 18 cases, before positive capture | Keep the overlap refusal. Use the [current local sequence](#complete-visual-sequence-and-semantic-effects). Intel is secondary |

The [previous device harness](https://github.com/wjhuang88/talos-plugins/pull/244#issuecomment-8269243661)
was pinned to `ee0c8d2a9c1e87ac1c752dd13c49468785e885e4`, merged in
[`141536d4`](https://github.com/wjhuang88/talos-plugins/commit/141536d4797a8584d173351f02ad40896b5ff5fa).
The helper sources, integrations, features, locked dependencies, notices
and package code match ec7acd3a. The harness now includes
[local login checks](../../computer/qualification/linux/actions/desktop.py)
and a [receipt reader](../../computer/qualification/visual_receipt.py).
An added GTK status command serves the guest withdrawal checks only.
All five [main builds at 141536d4](https://github.com/wjhuang88/talos-plugins/actions/runs/53063541898)
reproduced the exact TBNDs and inspection reports from both original
batches. The static checks on this third batch verified the native
headers, lock and notice hashes and the same 30 accepts and 120
rejections across the three readers. No downloaded helper ran.

At [56d8d35d](https://github.com/wjhuang88/talos-plugins/commit/56d8d35dd5e7c12356e24875820b3127cf8c356e)
two more network-free x86_64 guest logins ran the login gate and suite
with locally built files prepared outside the guests. Xvfb with bspwm
0.9.12 and the dedicated Sway each refused a second claim, checked 23
cases and 30 image results at 1× and recorded no guard effect. The
sequences match the corresponding hosted cases. A new clean build at
ee0c8d2a reproduced the x86_64 package, helper and extended GTK application
above. The three readers accepted six and rejected 24 cases in total.
The complete operator command on a physical login, real permission
withdrawal and user takeover remain separate. No model received images.

## Delivery sequence

1. **C5 Windows controls.** Select an enabled named button in a window
   with other controls. Invoke it once without requesting pixels. Confirm
   the target changed using an independent counter and a fresh observation.
   Check stale, ambiguous, protected, denied and cancelled cases. Preserve
   whole-value replacement and keep other controls out of its target set.
2. **C6 Window images.** Bind a short-lived observation to the selected
   window, process, pixel extent, scale and focus. Check 100%, 150% and
   200% DPI, cross-monitor movement, occlusion and withdrawal. Verify two
   overlapping windows with distinct markers. Check no capture on denial,
   no unapproved disclosure and no retained image in logs or history.
3. **C7 Targeted input.** Click and scroll on a fresh observation and
   test Unicode insertion and individual keys separately from replacement.
   Exercise a custom surface. Require zero guard events on focus theft,
   new dialogs, lock, process exit, movement, resizing and stale input.
   Stop or withdrawal prevents subsequent dispatch. Reconcile a lost
   receipt independently and demonstrate no replay.
4. **C8 Platform handoff.** Verify macOS AX and Screen Recording
   independently. On Linux distinguish X11 from Wayland. Test separate
   source and input availability, including a window with no pointer
   grant. Keep Intel Mac secondary. Require per-operation evidence before
   declaring support. Coordinate versioned TBNDs and rollback with Talos.

## Acceptance

On an isolated Windows x64 desktop, select the to-do view, scroll to
sample B, open details and verify its status. Check each effect in the
test application. Record the independent event count, protected window,
stale references, cancellation, helper exit and recovery. Use the same
candidate for standard controls and the approved custom surface. Repeat
through ordinary TUI chat and the minimal Rust SDK host with #1583.

Start at [2fcaa842](https://github.com/wjhuang88/talos-plugins/commit/2fcaa842d4c17713c524940a43d56660a333b068)
and [Talos 2bf91603](https://github.com/wjhuang88/talos/commit/2bf91603d5ff8f3c4fee39d5c01389b8097a7b55).
Use locked Rust 1.99.0 builds and the [published preview.5 CLI and Kit](computer-extraction.md#talos-v0120-preview5-on-2026-12-25)
for package inspection. Record producer SHA, native environment, permissions,
host revision, tool versions, archive and helper digests, CI, independent
review and the limits of each run. Follow [decision 024](../decisions/024-computer-source-acceptance.md)
for carrying results forward. Keep build, simulated tests, real devices,
installed-host acceptance and publication separate.

At intake the [five existing previews](../releases/index.md#contents) have
no delivery evidence for these new actions. The operator must be able to
return to the matching 0.1.0 package after resolving any pending effect.
Keep this issue open while any required platform or host evidence is missing.

## C5 local producer

The [explicit Windows profile](../../computer/actions/README.md) and
[synthetic payloads](../../computer/actions/semantic.json) implement the
[proposed split](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8184572036).
The [extended semantic shape](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8184557636)
keeps the v1 operation and adds typed elements only in the action profile.
The [host intake](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8184173826)
confirms that old hosts require 0.1.0. C5 used local 0.2.0 builds with
separate checks for the legacy and extended entry points. Keep native tests,
installed-host acceptance and distribution decisions separate.

### C5 isolated Windows result

[PR #212](https://github.com/wjhuang88/talos-plugins/pull/212) merged at
`1bcaeac9809c2c1ee27aaa8d33df72c4a7a667ab` after three independent
reviews and [22 passing checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52517686251).
On 2026-12-29 the [isolated manual job](https://github.com/wjhuang88/talos-plugins/actions/runs/52523717299/job/162499342057)
used GitHub's Windows Server 2025 image 20261213.340.1, x64 MSVC,
10.0.26100, session 2 at 96 DPI and Rust 1.99.0. The manual job allowed
only its locally built WinForms target under the same unlocked user,
with no capture or global input. Fixture SHA-256 was
`a1e4ea92932fbd9217ad8220a3e5e308a7c5d755cb4bb041c22bdb53a2962e92`.
All 13 cases passed. One invocation and one Unicode replacement were
observed. The independent lost-reply case counted one invocation.
Denial, stale and wrong targets caused no changes. All guard counts
were zero. This was a private pipe caller, before installed-host review.

The [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/52523625844/job/162499021390),
PR and local job reproduced a 723,456-byte helper
`8a58e5ab8b885c2a24072c333644e1117987cad19eb2007a3e261c09738dcbb3`
and a 293,868-byte Windows actions TBND
`b84dc1fe457b7b1fb4803a60983880c58902792ea9af372d568b7d7528c2a714`.
Both passive entries and the preview.5 CLI and Kit static reports
matched. Preserve [the host receipt](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8186087488)
and [the producer receipt](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8186088250).
This semantic-only result does not qualify new visual actions.

During the [first main package check](https://github.com/wjhuang88/talos-plugins/actions/runs/52523625844/job/162518818340)
the Windows CLI installed the inactive 0.1.0 and 0.1.1 test packages
and restored the original 0.1.0 digest. Removing the temporary CLI
then failed with sharing violation 32. All 11 jobs passed on the
[unchanged full rerun](https://github.com/wjhuang88/talos-plugins/actions/runs/52523625844/attempts/2)
including [the Windows consumer](https://github.com/wjhuang88/talos-plugins/actions/runs/52523625844/job/162525734027).
The session TBND matched in both attempts. Bound a cleanup retry to
that temporary executable, after process exit and only for error 32.
Never retry installation, rollback or an application action.

## C6 and C7 Windows handoff

Use the [action profile and desktop procedure](../../computer/actions/README.md#windows-images-and-directed-input)
with [the visual test vectors](../../computer/actions/visual.json).
[Talos I436](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8185481805)
owns [the host boundary](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8185513061).
An observation carries a separate in-memory PNG. The consumer must
review disclosure and the exact action independently. The helper
never infers a desktop grant, transfers focus or retries a gesture.

The build reuses the already locked Windows 0.62.2 crate for WinRT,
D3D11, WGC and in-memory WIC encoding. Compare the complete runtime
dependency and license graph for both Windows profiles before using
the same notices. The local DLLs, .NET compiler, WinForms target and
test driver are outside the bundle. The Test Kit checks the archive
and standard frame envelope. Its v1 checks alone cannot qualify an
image attachment or a device effect.

Keep separate receipts for the 0.2.0 build, isolated native desktop,
physical DPI and multi-monitor cases, and ordinary TUI and SDK
installation. Carry forward only the evidence allowed by decision 024.
Leave public 0.1.0 files intact.

### First Windows visual run

[PR #213](https://github.com/wjhuang88/talos-plugins/pull/213) merged at
`c86850dbb36a21cec01090e5175845ede911ed6e` after technical, security
and API review and [22 passing checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52525282807).
The [main build](https://github.com/wjhuang88/talos-plugins/actions/runs/52531713866/job/162526583016)
matched the [reviewed build](https://github.com/wjhuang88/talos-plugins/actions/runs/52525282807/job/162504821427)
byte for byte. Windows x64 MSVC, Rust 1.99.0, 839,168-byte helper
`b3e3ec0dd4814d4585effb6bf72423f801131eb533ef136cd2130752b2d0f2e7`,
339,039-byte 0.2.0 TBND
`29b8ecabae47d92f618dbbb7df785fd942daaadbc7b285f3f23346d3b7873d83`.
Both passive sessions, CLI and Kit inspection and all 11 Computer
jobs passed. The installed CLI checks covered inactive fixtures only.

On 2026-12-29 the [isolated manual job](https://github.com/wjhuang88/talos-plugins/actions/runs/52531785559/job/162526838528)
rebuilt both digests on GitHub Windows Server 2025, image 20261213.340.1,
10.0.26100, session 2 at 96 DPI. The test authorized local capture of
the new synthetic form only. All 13 semantic cases passed with zero
guard or unrelated events. Semantic fixture SHA-256
`5973329f79b4fe53be1c5079921aa28f30783bc5c2f86278c7cf17922ccdd378`,
visual fixture
`d50cd572e72adfe77d013d2544d501966c21d89f51248dce64f1daebe6700c24`.
The visual case selected the button and reobserved its new label.
The first image request failed at the response length check.
The driver could not distinguish an early pipe close from an invalid
length. No image was verified and no scroll or later input was sent.
Keep [the producer report](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8187418926)
and [the host notice](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8187417736).
The later runs below record the bounded failure checks and recovery.

The [no-window regression](https://github.com/wjhuang88/talos-plugins/actions/runs/52533399587/job/162532500620)
at `7f9c3fab8589335f7d1a36e3b2475fe9ea5832f9` was designed to exercise the same WinRT
initialization sequence, an empty graphics pool and a generated solid
color buffer. The other 37 library tests passed. The process terminated
with `STATUS_ACCESS_VIOLATION` (0xc0000005). This check uses no window
or image source. It narrows the problem without establishing a fault
address or the exit code of the first interactive run.

The Windows 0.62.2 static method projections can retain activation
factories across the end of the capability probe's apartment. Acquire
the system factories within each initialized runtime and release them
before leaving it. Repeat the no-window sequence three times in one
process and check the live path separately. Keep the seven semantic
operations available when the platform cannot support capture.

### Windows activation lifetime and package checks

[PR #214](https://github.com/wjhuang88/talos-plugins/pull/214) merged as
`fcc94271fce2e13b09e8ea736cdc1f10b26874fe`. Its tree matches reviewed
`7282b4d26935d8c45ebf84b78ee5b25fa261f1a4`. The independent technical,
security and API reviews checked the scoped WinRT calls against the
locked 0.62.2 ABI. The [22 PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584)
passed. The [Windows x64 job](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162535696985)
passed all 38 action library tests including the three-cycle regression.
Its passive release check reported visual support. The [Windows consumer](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162539386364)
passed all five file and host tests, including the real temporary sharing
violation, and the inactive install, upgrade and rollback.

The MSVC builds used Rust 1.99.0, `windows-actions` and `/Brepro`.
The resulting 833,024-byte executable has SHA-256
`1396520cb4a4f5ae6ee667421e089ca0a29f82f0134f52438a885cacead0b384`.
The 337,706-byte local 0.2.0 TBND has SHA-256
`804773f544883f2356ebb6a6a0f479887b6177900c1f9265a8e83b07e35eff63`.
Use [the local build commands](../../computer/actions/README.md#build-and-check-without-accessing-a-desktop)
and the digest of that build. Keep the previous candidate out of use.

On Linux x86_64, preview.5 CLI and Test Kit independently inspected
the Windows candidate and the [original public 0.1.0](../releases/computer-0.1.0-windows.md#qualified-package).
Anonymous reads of its three assets matched the immutable release and
the retained files. Independent decoding checked each component,
license and notices. Both tools refused four other targets, a short
header, truncation, trailing data, a wrong component digest and a
changed entry for each version. Both rejected a missing file between
private selections of 0.1.0, 0.2.0, 0.1.0 and 0.2.0 with separate
whole-file pins. This was a static withdrawal and restoration check.
No downloaded executable was run.

The [main Windows job](https://github.com/wjhuang88/talos-plugins/actions/runs/52537668711/job/162547007657)
reproduced both hashes. The TBND matched the PR file byte for byte.
All [11 Computer jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52537668711)
passed including the [Windows consumer](https://github.com/wjhuang88/talos-plugins/actions/runs/52537668711/job/162552024672).
On #213 the [first Intel language consumer](https://github.com/wjhuang88/talos-plugins/actions/runs/52531713104/job/162533842425)
timed out listing artifacts for download. The
[failed-job rerun](https://github.com/wjhuang88/talos-plugins/actions/runs/52531713104/job/162538236257)
rejected the previous attempt's producer. All nine jobs passed on the
[unchanged full rerun](https://github.com/wjhuang88/talos-plugins/actions/runs/52531713104/attempts/3)
with each consumer bound to that attempt.

### First successful Windows task sequence

On 2026-12-29 the [isolated source run](https://github.com/wjhuang88/talos-plugins/actions/runs/52537719928/job/162547198054)
at `fcc94271fce2e13b09e8ea736cdc1f10b26874fe` reproduced the above
Windows executable and package. It used an unlocked GitHub-hosted
Windows Server 2025 VM, 10.0.26100, image 20261213.340.1, session 2,
96 DPI. Only the fixture's synthetic window was approved for local
capture. No image left the private caller. The semantic and visual
fixture SHA-256 values were
`03cc9e2dc2a7bd59a51e80555f1ef4f03eb45d2d56c79df066a6199af9a2a221`
and `4e7e5b866b44c81dc54768591f0cf6ac43372bc1fda6cdd436985fe63925754a`.

All 13 semantic cases passed. The visual sequence selected 待办,
reobserved 已选择, scrolled to Sample B, opened its details, verified
已完成, sent Right and inserted 中文✓ between L and R. Four client images
passed the color, dimensions and Edit masking checks. The application's
seven counters were each one. A separate stop after one image produced
no effects. No other or guard input was observed in the passing cases.

The job then failed preparing the shield for the first occlusion case,
before requesting that image or click. The aggregate fixture error did
not identify the failing condition. See the
[host handoff](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8188599592) and
[producer receipt](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8188600692).
The next run verified the shield independently.

### Windows x64 isolated result at 96 DPI

[PR #215](https://github.com/wjhuang88/talos-plugins/pull/215) merged as
`bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf` after independent technical,
security and API re-review of `9e4a8adab1d077f1a51ff058c7158f6d2714cc4c`
and [22 successful checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52542102515).
The trees match. Since #214, changes were confined to the test application,
driver, tests and this record. The shield moves without requesting
activation. In the occlusion case the app checks focus, the covered
rectangle, foreground and stacking order before capture, after image
validation and at completion. The disabled overlay case also verifies
the hit before disabling the shield.

The [manual main run](https://github.com/wjhuang88/talos-plugins/actions/runs/52545358866/job/162573563307)
on 2026-12-29 rebuilt the helper from clean source on GitHub-hosted
Windows Server 2025, image 20261213.340.1, OS 10.0.26100, x64 MSVC,
Rust 1.99.0, Python 3.14, unlocked session 2 at 96 DPI. The operator
authorized this private caller to act on its new WinForms target and
locally capture only the synthetic visual form. No model received pixels.
The table records SHA-256 for the two candidate files and the two
separately compiled test applications.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| 0.2.0 actions TBND | 337,706 | `804773f544883f2356ebb6a6a0f479887b6177900c1f9265a8e83b07e35eff63` |
| Native helper | 833,024 | `1396520cb4a4f5ae6ee667421e089ca0a29f82f0134f52438a885cacead0b384` |
| [Semantic fixture](../../computer/qualification/windows/uia/actions-app.cs), compiled | Unrecorded | `bc17c21aa76e32e88642edfbad0a06fe0e9bdbdb8413a4930a83e6a506992a73` |
| [Visual fixture](../../computer/qualification/windows/uia/visual-app.cs), compiled | Unrecorded | `8d86e99fd6e0327e1fa91a5660f0393e9e0490748f6490db0a1fc6c4c72763f8` |

All 13 semantic and 23 visual cases passed. The [driver](../../scripts/qualify_computer_actions.py)
read 26 complete 400 × 260 client PNGs at scale 1000. The
[independent decoder](../../computer/qualification/windows/uia/readback.py)
checked the target colors, masked Edit sample and absence of magenta.
All 36 cases reported zero unrelated and guard events.

| Check | Independent observation |
| --- | --- |
| No capture | One invocation and one whole-value replacement in the positive case. Stopping without dispatch and stale or ambiguous controls made no change. |
| Visual task | Selected 待办, read 已选择, scrolled once at (81, 140), opened Sample B at the same point on a new observation and read 已完成. Blue, yellow and green samples matched. Right and insertion of 中文✓ into LR completed once. All seven counters were one. |
| Occlusion | The covered sample remained blue. With a pre-existing cover, a newly placed cover or a disabled overlay the click returned `stale_target` and caused no input. |
| Refusal and stop | Stale or out-of-range references, a standard button as a pixel target, movement, resize, child changes, focus loss, a dialog, selection, changed canvas, exit and expiry caused no input. The password case returned no image. Stopping after one image produced no effects. |
| Lost reply | One invocation in the semantic case. One selection and a single wheel event in the visual case. The caller terminated the worker without resending. |

The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/52542102515/job/162563027923)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405/job/162573358648)
TBND files matched each other and #214 byte for byte. The helper and
TBND hashes matched the desktop build. All
[11 Computer jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405)
passed. The [pinned preview.2 Kit](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405/job/162576923504)
checked the action package statically. The [Windows consumer](https://github.com/wjhuang88/talos-plugins/actions/runs/52545306405/job/162577399292)
installed, upgraded and rolled back inactive test packages. The separate
preview.5 CLI and Kit checks repeated the nine rejection cases per
version, withdrawal and restoration above against this main artifact.
See [the producer receipt](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8189533353)
and [the installed-host handoff](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8189532091).

### Installed Windows clients

[Talos #1608](https://github.com/wjhuang88/talos/pull/1608) merged
`f70cf124e18247aae369eec963c55bba7fe02444`.
[I436](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/iterations/I436-computer-actions.md#d-installed-clients)
records the installed binaries, independent application counters and
cleanup. [Talos closed #1583](https://github.com/wjhuang88/talos/issues/1583#issuecomment-8213741587)
and [corrected the DPI breakdown](https://github.com/wjhuang88/talos-plugins/issues/210#issuecomment-8213742998).
Use that breakdown for both runs on 2026-12-30.

Both clients used a local Rust 1.99.0 MSVC build of
[`bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf`](https://github.com/wjhuang88/talos-plugins/pull/215)
with `windows-actions`. The sandbox TBND SHA-256 was
`1917eb3f82a06c60deaf775339925b3a73e7e4d900f7825267bfc54fea987f1f`
and its helper SHA-256 was
`ebc0c1c214075d1c72dd683c30ac92c3aaf8aa0ae66eba3080124f327c3f57ce`.
Each environment reproduced its own build. The two hashes differ from
the [native run above](#windows-x64-isolated-result-at-96-dpi). The cause
is unresolved. Under [decision 024](../decisions/024-computer-source-acceptance.md)
the installed tests qualify source behavior. They do not establish
installed execution of the distribution bytes.

The Windows Sandbox 10.0.26100 AMD64 runs used a non-administrator
account at medium integrity with network, clipboard and device redirection
disabled. The clients and two synthetic WinForms applications shared the
session. A loopback model supplied scripted requests. The first run
passed 14 TUI and 19 SDK cases. The [two additional cases](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/iterations/I436-computer-actions.md#additional-verification)
bring the total to **15 TUI and 20 SDK**. The visual application ran
31 cases at 144 DPI. The edit application ran four at 96 DPI,
including 0.1.0 compatibility checks.

* Both clients invoked a button without images and made separate
  decisions for capture and disclosure. In the visual task each selected
  待办, scrolled once, clicked Sample B and read 已完成. The longer task
  added Right and 中文✓. Unrelated and guard counters stayed at zero.
* Refusal, expiry, focus loss and interruption prevented further input.
  SDK takeover stopped a pending scroll. After a delivered invocation
  made the label ambiguous, each client reported an unverified result
  with one invocation, no image, no retry and a clear journal.
* Delaying the SDK scroll reply by 2,400 ms left one wheel event, no
  click and a pending marker. Declining recovery kept the marker.
  Independent readback and helper exit preceded confirmed recovery.
  The clients checked application state, helper exit and staging cleanup
  for each case.

### Windows x64 distribution

[Immutable prerelease 503642017](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.2.0-windows)
retains producer `bda5389b`. Its TBND and helper match the
[96 DPI native build](#windows-x64-isolated-result-at-96-dpi).
The [installed clients](#installed-windows-clients) used a separate build.
[PR #217](https://github.com/wjhuang88/talos-plugins/pull/217) and the
[publication job](https://github.com/wjhuang88/talos-plugins/actions/runs/52720058295/job/163163306215)
record the approval, review and one-time dispatch. See
[public readback and attestation](../releases/computer-0.2.0-windows.md#public-verification),
[selection and rollback](../releases/computer-0.2.0-windows.md#isolated-execution-and-rollback)
and [discovery](../releases/index.md#contents). The original Windows
package remains available. This release adds no actions on other targets.

### Next Windows operator checks

Use a disposable, unlocked Windows x64 account with only the synthetic
application. Start from a separate clean checkout of `bda5389b4fc6ffa1c76cbfdfa97edad3b6ebedcf`.
Use Rust 1.99.0 MSVC, a Windows SDK and Python 3.14. Keep the target,
helper and caller at the same integrity level. Use the
[interactive procedure](../../computer/actions/README.md#isolated-interactive-check)
with a fresh output directory for each real display configuration.
Build locally and retain each actual whole-file digest. Never execute
a downloaded CI helper.

* At 200%, require 192 DPI from the visual fixture and `scale_milli`
  2000 on each image. Run
  `python -B scripts/qualify_computer_actions.py --isolated-windows-desktop --visual --output target/visual-192`.
  The installed 150% results cover their own cases. For additional
  private driver coverage at 150%, check 144 DPI and 1500 separately.
  Add `--second-monitor` on a dual-display setup. Require a confirmed
  screen change, a stale refusal and zero effects. Do not count a
  simulated scale or a skipped display as a device pass.
* For additional installed tests use the same source-built 0.2.0 action
  profile in each client under [Talos I436](https://github.com/wjhuang88/talos/blob/84a58e8ec137f357dcddcb5f2e97bb9327cb7ab4/docs/iterations/I436-computer-actions.md).
  The fixture process and its independent counters must remain separate
  from the model. Use a fresh instance for each scenario. For the chat
  task ending at 已完成, send `finish` to the fixture's private input and
  expect `FINAL 1 1 1 1 0 0 0 0 0 True`.
  The longer direct test also exercises Right and insertion. A local
  approval keystroke on the same desktop can invalidate an observation.
  Use independent review or decline the action. Do not disable that check.
* Record the source and host revisions, target, build and fixture hashes,
  device and permission scope, DPI, counters, refusal category, recovery
  and shutdown. Never attach screenshots, raw pipes, grants or logins.
  Apply [decision 024](../decisions/024-computer-source-acceptance.md)
  before repeating any prior run. Reconcile uncertain input before
  selecting [the original Windows preview](../releases/computer-0.1.0-windows.md#qualified-package)
  on the compatible legacy entry point. Its TBND SHA-256 is
  `8e4e70a3cbd279be2ebe33dd53963efa774252eb28024703b976b382cf0de85d`.

Keep lock, logout, session changes, device revocation, physical user
takeover, external models and provider retention open. The isolated
tests cover only their recorded applications, approvals and displays.

## C8 platform preflight

This is the [#210](https://github.com/wjhuang88/talos-plugins/issues/210)
producer matrix for [Windows #1583](https://github.com/wjhuang88/talos/issues/1583)
and [Unix #1629](https://github.com/wjhuang88/talos/issues/1629).
A probe runs outside the bundle. No new operation is available in any
[public 0.1.0 preview](../releases/index.md#contents). The legacy session
can enumerate eligible windows, observe editable controls and replace an
entire value. See [#10](computer-extraction.md) for its device limits.

| Host target | Semantic invocation | Window image | Directed input |
| --- | --- | --- | --- |
| x86_64-pc-windows-msvc | 13 UIA cases on the new candidate | Earlier preview only, 96 and 144 DPI | Earlier [installed results](#installed-windows-clients) cover click, scroll, Right, insertion, stop, refusal and recovery. |
| aarch64-apple-darwin | 13 AX cases in the hosted AppKit child | Earlier standalone 2× capture. [Button preflight blocked](#appkit-visibility-after-launch). | Semantic invocation only. Pixel click unverified. |
| x86_64-apple-darwin | 13 AX cases in the hosted AppKit child, secondary | [Button preflight blocked](#appkit-visibility-after-launch). No physical check. | Semantic invocation only. Pixel click unverified. |
| x86_64-unknown-linux-musl | 49 X11 and 49 Wayland cases locally and on a hosted worker | [Private X11 button interiors at 1× and 2×](#isolated-x11-button-results) | X11 button via AT-SPI in the separate build |
| aarch64-unknown-linux-musl | 49 X11 and 49 Wayland cases on a hosted worker | [Private X11 button interiors at 1× and 2×](#isolated-x11-button-results) | X11 button via AT-SPI in the separate build |

The [five native receipts](#native-semantic-receipts-on-2026-12-31)
cover disposable applications. See [Talos I445](#unix-host-candidate-on-2026-12-31)
for separate installed-client results on Linux x86_64. The
[diskless Linux checks](#diskless-linux-login-and-lock-checks) add
logind transitions and terminal locks on x86_64. Physical device
acceptance remains open. See the [four local button candidates](#unix-button-handoff-for-talos)
for the two experimental profiles and their distinct package hashes.
Keep all [seven-operation Unix packages](#unpublished-native-packages-for-talos)
and the [Wayland image refusal](#wayland-identity-and-image-refusal)
for the current host.

Do not infer authorization for a value, key, screenshot or model request
from a capability. Without an action profile, keep these new operations
unavailable. Run the [macOS checks](../../computer/qualification/macos/README.md#independent-passive-permission-checks)
under the intended identity. A preflight for a separate executable
does not establish AX invocation or permission for the installed helper.

### Linux semantic producer

[Source 30d2734d](https://github.com/wjhuang88/talos-plugins/commit/30d2734d42b42b16e38427b9fab2e83af6bfc35d)
adds a local 0.2.0 producer for both musl targets with the existing
schema 4, one helper, computer 1.0.0 ABI 1 and protocol 1.0. The
[qualification instructions](../../computer/qualification/linux/actions/README.md)
cover the private pipes, exact build, desktop prerequisites and limits.
The [action profile](../../computer/actions/semantic.json) has seven
capabilities. The six-operation legacy session remains independent.
The [Windows host revision](https://github.com/wjhuang88/talos/commit/f70cf124e18247aae369eec963c55bba7fe02444)
has no Linux action selector. Keep explicit host selection, approval,
supervision, uncertainty and installed-client evidence with Talos.

On 2026-12-31 (Asia/Shanghai), Arch Linux x86_64, Rust 1.99.0,
Python 3.14.10 and locked `linux-actions` produced the following
local build twice in separate target directories. The two helpers and
two packages matched byte for byte. Both passive exchanges passed.
The lock and the 59 reviewed crate records across five targets are
unchanged. No desktop test executable or script is in the bundle.

| x86_64-unknown-linux-musl local file | Bytes | SHA-256 |
| --- | ---: | --- |
| talos-computer-0.2.0-x86_64-unknown-linux-musl.tbnd | 1,580,941 | `adcb71d233a109f49eb53bcede7610bf5f460a39c3cfb5103e34e9829e08ea1c` |
| plugins/talos-computer/helper | 5,411,672 | `d86b64c4ab23fa1ba9f9309bc188857d7383dcfec388292cfb1d165d15687d61` |

In a clean local clone the qualification launcher rebuilt the same
helper digest for Xvfb and for niri 26.04 nested on Xvfb. Each isolated
run had its own network, home, PID, accessibility registry and private
buses. Only the disposable GTK 4.24.2 app and its guard were in scope.
The system-bus login1 peer was simulated. No access to a real login,
user profile, input device or host application was requested.
AT-SPI 2.62.2 handled the real GTK operations. A button press and a
Unicode whole-value replacement were independently confirmed once
each. The 41 additional scenarios per desktop covered refusals, expiry,
changes during revalidation, cancellation, loss of the result and
independent reconciliation. No guard or protected field changed.
When the private login peer withdrew authority after dispatch, one
effect occurred, the helper reported indeterminate and terminated.
Closing the result pipe also produced exactly one observed effect.

An initial candidate at
[978ac509](https://github.com/wjhuang88/talos-plugins/commit/978ac5091dfa5e2fff3f773307e9429556b09c32)
failed technical review. A button could be renamed during the final
login query. Both isolated backends reproduced the unexpected result.
Discard that candidate. The correction compares the full eligible
control list and frame after the query, bounds the final comparison
to 250 ms and observes login1 session, seat and owner signals. The
worker now drops the D-Bus subscriptions inside its runtime before
shutdown. The delayed rename, duplicate label, read-only edit and
dialog cases all returned stale target with zero independently observed
effects. The lock and seat signal cases also refused with zero effects.

In exploratory checks a masked GtkEntry reported ordinary TEXT (61).
Even the numeric role alone is insufficient. Refuse single-line text,
password controls and ambiguous controls. Allow only a writable
multi-line view with visible editable defaults. No editable text or
editable name is read. Require an active frame and one focused eligible
control. The authorized application and the local accessibility service
must be trusted to supply stable, truthful identities. Logind membership
and lock hints are sampled. A change between samples can go undetected.

Offline static verification compared every report to the exact build
record using the [pinned Kit](../../.github/testkit-release.json) and
[preview.5 CLI and Kit](computer-extraction.md#talos-v0120-preview5-on-2026-12-25).
Each accepted the original and restored package and rejected all four
wrong targets, removal, truncation, an extra byte and an altered payload.
No downloaded helper ran. At #219 only x86_64 had exercised the
application. See the [later ARM64 run](#native-semantic-receipts-on-2026-12-31)
for the superseding source. Return to the matching 0.1.0 legacy selection
only after resolving any pending effect.

[PR #219](https://github.com/wjhuang88/talos-plugins/pull/219) merged as
`0fea3fd340deeb5b03c8b487fb64145a5c85a4ce`. [Main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/52797094782)
reproduced the PR packages on both native Linux CPUs. The x86_64 build
also matched a fresh local build from the merge. ARM64 was 1,561,084
bytes, SHA-256 `3c0ac7da5a11abd8e597d6d6efe6aa3d1239d6034e8631c95ff74e5ed95dc1cc`.
Both downloads passed the three offline readers above, 12 positive and
48 negative checks in total. [PR #220](https://github.com/wjhuang88/talos-plugins/pull/220)
merged the separate display qualification at
`03fef6ef7b7c7ccacb851de5249025c46b9f9e51` after
[22 successful checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52861577803)
and one conditional skip.

### Five-target action candidates

Use the [pinned Talos action parser](https://github.com/wjhuang88/talos/blob/d7895c1e35dcec6c7a5b7dea924fb09ca6c3e5dc/crates/talos-tools/src/computer_host/local/actions.rs)
and [semantic](../../computer/actions/semantic.json) and
[visual](../../computer/actions/visual.json) samples. All five packages
use `talos-computer` 0.2.0, schema 4, `computer` 1.0.0, ABI 1 and
protocol 1.0. The Windows image-capable profile can add all five visual
operations after the seven semantic ones. The other four builds offer
only the seven. The reference parser accepts these two shapes. The
partial-profile proposal was superseded by [the strict visual selection](#one-visual-interface).
Keep capture and disclosure decisions separate. No new image
path, global input, default activation or distribution is part of this
handoff. Keep [#1583](https://github.com/wjhuang88/talos/issues/1583)
as the completed Windows record. Talos owns further client acceptance.

The [macOS procedure](../../computer/qualification/macos/README.md#isolated-semantic-actions)
covers the AX adapter, private AppKit control pipe, single foreground
window and operator permission conditions. The standalone helper starts
monitoring console ownership only at inventory. The old AX and Windows
results remain tied to their own source and scope.

Independent review rejected the first AX implementation `adef7f58`.
A control could change during the last window query while its old
authorization remained usable. [4519058f](https://github.com/wjhuang88/talos-plugins/commit/4519058fd961a763ab652e488eb7827fa9a789d3)
rechecks the complete ordered projection after the query and the
selected control again before dispatch. Portable tests cover a rename,
a duplicate and lost writability with zero attempts. Authority loss
after delivery leaves one uncertain effect. AX remains sampled.
New action profiles also consume the observation and refuse empty or
NUL-containing replacements. Legacy replacement is unchanged.

Technical, security and API follow-up reviews accepted
[d154b2a7](https://github.com/wjhuang88/talos-plugins/commit/d154b2a7eea2c5a4460f39f492ef62142c24ef13).
The lock files and 59 reviewed dependency records are unchanged.
Rust 1.99.0 passed all-target Clippy on both profile choices for
x86_64 Linux musl, Windows MSVC and Apple Silicon. Local Linux tests
passed for linux-actions (47), x11,atspi (53), the simulator (14)
and the packager (40). The following x86_64 Linux results supersede
the earlier producer for integration. Two clean builds and an
independent build agreed. All three offline readers accepted the
original and restored package and rejected the eight invalid cases.

| Local file | Bytes | SHA-256 |
| --- | ---: | --- |
| talos-computer-0.2.0-x86_64-unknown-linux-musl.tbnd | 1,580,401 | `f9020b4816ee2b42c85356d1d1ce25f1d53e532bf74370232b92ecb2dc7c36ea` |
| plugins/talos-computer/helper | 5,411,616 | `f73023e88084d1b2a49450e8ec2cd31054fb7a21cb596f675c9e24814041c107` |

The [native GTK application](../../computer/qualification/linux/actions/README.md#semantic-target-for-an-installed-host)
compiled with GCC 16.2.1, SHA-256
`a8280e50535ce5cfd93bd9ee3a0f4ccfb2f60aba5c9168fa9c5fe3731ef74a59`.
On 2026-12-31 (Asia/Shanghai) the two isolated launchers each passed
seven native executable cases and the 42 PyGObject cases above.
Xvfb and nested niri each observed one invocation, a new label and
one Unicode replacement in the native success case. Empty replacement,
duplicate label, rename, changed focus, read-only edit and disable
all refused with zero effects. Guard counts stayed zero. Login1 was
simulated. No installed host or user desktop participated.
Keep device interactions, lock transitions and host authorization
separate from native builds, passive exchanges and Kit checks.

### Unpublished native packages for Talos

Use the exact [#221 merge](https://github.com/wjhuang88/talos-plugins/tree/f2025b7961374c9bd2f7a883ad4247377199cdaf)
for the five local 0.2.0 builds. [PR CI](https://github.com/wjhuang88/talos-plugins/actions/runs/52864065115)
and [main CI](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129)
built each package twice on its own native worker and exercised both
passive entry points. The two sets match byte for byte on each target.
The x86_64 Linux source build matched both sets. Each link below
identifies the main job. The files use
`talos-computer-0.2.0-<target>.tbnd`. These are unsigned integration
candidates. Preserve the existing Windows preview and legacy packages.

| Target | TBND bytes | TBND SHA-256 | Helper SHA-256 |
| --- | ---: | --- | --- |
| [aarch64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129/job/163660822286) | 406,005 | `78e97f621fbf7678964627b4692639ac1a81008733639713c601157664d96e99` | `831cf4493a96e720ac5c7cfdf3e875f4c01133fa30c3d07af7d6e6f497efbfe9` |
| [aarch64-unknown-linux-musl](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129/job/163660821844) | 1,560,909 | `ddf6288f92cc3d1069a92f712cf19663072eba40f0147064745fbda429b76ada` | `68a4089b9969484a8a8bcfd6c5fb081ae542844cfa67d15fc966e70f8f62ba88` |
| [x86_64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129/job/163660822295) | 419,858 | `54489c56670523016f22ca6ac62de87f5b38027b8458f85cc240ecdba813a39e` | `6e230126c7ed7ada93666d205eb06f8f62a01503c2ec33ce155fab757d33a635` |
| [x86_64-pc-windows-msvc](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129/job/163660822219) | 337,994 | `2962f3ca3ff8c9dcb4c0752d1b2ed6d61666520990caba6fbe86528907dff105` | `6706e3c274572f875411dc5945658b6dbb629a75618f8dab3c389a288b27f4e3` |
| [x86_64-unknown-linux-musl](https://github.com/wjhuang88/talos-plugins/actions/runs/52866448129/job/163660822276) | 1,580,401 | `f9020b4816ee2b42c85356d1d1ce25f1d53e532bf74370232b92ecb2dc7c36ea` | `f73023e88084d1b2a49450e8ec2cd31054fb7a21cb596f675c9e24814041c107` |

Each download passed exact file, source, run, attempt, ZIP digest,
helper, notice and target checks. Each five-package batch passed
30 positive and 120 negative offline checks with the pinned preview.2
Kit and the preview.5 Kit and CLI. Each reader accepted the original
and restored package and refused the four other targets, truncation,
extension, corruption and removal. Downloads remained static data.
For local execution rebuild from the source above, check the matching
local receipt, and pass the actual whole-file digest to the host.

The [Windows semantic run](https://github.com/wjhuang88/talos-plugins/actions/runs/52866546668/job/163661164784)
rebuilt matching bytes at that commit on Windows Server 2025
10.0.26100 x64, image 20261213.340.1, session 2, 96 DPI. The
[WinForms target](../../computer/qualification/windows/uia/actions-app.cs)
had SHA-256 `dc5b5d8572ebee469735b008742e963f7b95a4b30364ddf5678b8bb74183c408`.
All 13 UIA cases passed. Success had one invocation, one Unicode
replacement and one notification. The lost reply had one invocation
and no replay. The remaining cases had no effects. Neighbor and guard
counts were zero. The process advertised twelve operations. Capture
was off. The earlier preview retains its own visual and client results.

### Manual semantic qualification

The [manual workflow](../../.github/workflows/qualify-computer-semantic.yml)
is limited to the maintainer on protected main. Select `linux`,
`macos` or `both`. Record the run, attempt, step outcomes, actual OS and
software versions, fixture and package digests. Each selected worker
builds its own copy from the exact checkout. A skipped job, denied
permission or unavailable foreground application gives no interaction
credit. Ordinary push and PR jobs remain passive. There is no installed
Talos process, operator grant, image request, external input or release.
Keep the [manual installed-host procedure](../../computer/qualification/semantic/session.md)
separate and off hosted workers.

* Each Linux architecture gets two new containers with no network,
  display, bus or device from the worker. They have private Xvfb
  displays and use a nested Sway compositor for Wayland only.
  Each runs the [same 49 cases](../../computer/qualification/linux/actions/driver.py)
  with real GTK, AT-SPI and a private simulated login1 service.
  Image digests pin the Ubuntu bases. Package updates may change
  desktop libraries. The helper receives only `DBUS_SESSION_BUS_ADDRESS`.
* Apple Silicon and Intel each run a separate
  [AppKit child](../../computer/qualification/macos/actions-app.swift)
  under the existing console login. The driver requires the explicit
  hosted flag, matching native worker and protected checkout. It
  targets only the child PID, starts the helper with an empty environment
  and never requests an AX grant. Screen Recording is unused. Intel
  remains secondary. All 13 cases need independent application counters,
  including the discarded invoke and replace replies.

A local x86_64 trial used rootless Podman, GTK 4.22.4, AT-SPI 2.60.4,
Xvfb 21.1.22 and Sway 1.11. The first Sway run timed out waiting
for a fresh active window after the dialog test, before testing
the simulated lock. Two 30-case dialog and lock checks did not
reproduce it. The final private compositor configuration disables
pointer-driven focus and pointer warping. X11 passed 49 checks and
two complete Wayland runs passed 49 each. The native GTK executable
had SHA-256 `f00a6f520b9c6b8848c3b4c3e10e0f1f1a5060463519d051a656d133a885d560`.
No timing or focus check was relaxed in the helper. The cause of the
initial timeout remains unconfirmed.

### Native semantic receipts on 2026-12-31

Use the [#221 packages and helper digests](#unpublished-native-packages-for-talos)
from `f2025b7961374c9bd2f7a883ad4247377199cdaf` for integration.
[PR #222](https://github.com/wjhuang88/talos-plugins/pull/222) added
qualification at `9caa15181b65a8d9f12a6081dcf25d254ff75890`.
Technical, security and API reviews accepted `605b14b7` after the
launcher began checking Git failures and cleaning up timed-out containers.
The [PR](https://github.com/wjhuang88/talos-plugins/actions/runs/52868603073)
and [main](https://github.com/wjhuang88/talos-plugins/actions/runs/52871240405)
builds kept the same production inputs. For each target the TBND and
helper matched across all four batches from #221 and #222. The three
offline readers passed 30 positive and 120 negative checks per batch.

The first command ran at `f2025b79` and the second at `9caa1518`.
Record the resolved commit on any new run.

```sh
gh workflow run qualify-computer-actions.yml --ref main -f visual=false
gh workflow run qualify-computer-semantic.yml --ref main -f platform=both
```

The [four native jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52871274488)
and [Windows UIA](https://github.com/wjhuang88/talos-plugins/actions/runs/52866546668/job/163661164784)
passed on attempt 1. Each worker built its own matching helper and
package. Together they ran 235 semantic cases without capture.

| Native target and job | Worker image revision | Passed | Test application SHA-256 |
| --- | --- | --- | --- |
| [x86_64-unknown-linux-musl](https://github.com/wjhuang88/talos-plugins/actions/runs/52871274488/job/163677068416) | 20261129.29.1 | 49 X11, 49 Wayland | `f00a6f520b9c6b8848c3b4c3e10e0f1f1a5060463519d051a656d133a885d560` |
| [aarch64-unknown-linux-musl](https://github.com/wjhuang88/talos-plugins/actions/runs/52871274488/job/163677068731) | 20261213.212.1 | 49 X11, 49 Wayland | `3ebbcf753ba116db9c66af2e7eb9ef0b4d07bc7ff51868e29150e7de6d71f715` |
| [aarch64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/52871274488/job/163677068914) | 20261215.0602.1 | 13 AX | `215c0000ab456abdc1a555e9e7249dac557c9db41da2c270e92de40c50dec485` |
| [x86_64-apple-darwin](https://github.com/wjhuang88/talos-plugins/actions/runs/52871274488/job/163677068989) | 20261215.0925.1 | 13 AX | `02f7b137c1cbf57a8d7a2243b479274c6a8d88b38eaac7a823736a7a6bf4251c` |

Both Ubuntu 24.04 workers used Ubuntu 26.04 containers with GTK 4.22.4,
AT-SPI 2.60.4, Xvfb 21.1.22 and nested Sway 1.11. Each display ran
seven native C and 42 PyGObject cases. The native success case counted
one invocation, one Unicode edit and zero guard events. The six native
refusals had no effects. The helper received only the reviewed
`DBUS_SESSION_BUS_ADDRESS`. GTK and AT-SPI were real. Login1 was
simulated. The local Sway timeout above remains in the record.

Both Macs ran the foreground AppKit child on macOS 15.8.3 (24H241),
Swift 6.1.2. The helper used an empty environment and existing AX trust.
Each success counted one invocation and one replacement. Discarding
each reply separately left exactly one corresponding effect. All other
cases had no effects. Guard counts stayed zero. Intel remains secondary.

On local Arch x86_64, five additional cases on each of Xvfb and nested
niri mirrored the [Talos `Act` and `Replace` scopes](https://github.com/wjhuang88/talos/blob/d7895c1e35dcec6c7a5b7dea924fb09ca6c3e5dc/crates/talos-tools/src/computer_host/local/actions.rs#L367-L375)
using direct helper calls.
The native app counted clicks, edits and guard events in that order.
Decline and stale duplicate gave 0/0/0, invoke alone 1/0/0 and replace
alone 0/1/0. A lost replacement reply gave 0/1/0 after a read-only
follow-up without replay. Both passive profiles passed in an empty
environment. Six invalid or unavailable bus configurations refused
inventory. Six invalid invocations failed before the greeting completed.

The local read-only directory `bundles/computer-0.2.0/f2025b796137/`
contains the commands, isolated app sources, wire samples, per-target
receipts, inspection reports and counters. Verify the following SHA-256
values, then check all 27 entries with `sha256sum -c SHA256SUMS`.

| Local file | SHA-256 |
| --- | --- |
| `SHA256SUMS` | `43379dcea60692c020a6213f19f50a27a535e4f265eb08fd9d05d3e07dc80bca` |
| `manifest.json` | `8c4a2066b5e7f5b810e2d4408ed4bd19f30e7548ad2cafe7c361e11f35f97809` |
| `observations.json` | `f3d34fc5430f3fca80d0a7cb329ac2508378d861f9f9a6f55279c965c9ab9f6c` |

`source-local/` holds the x86_64 Linux build. Use the four packages
in `ci-static-only/` only as data. Run the Unix snippets in `BUILD.md`
in a single POSIX shell or Bash. Build from the pinned source on each
device and select the actual local digest. Keep the public Windows
0.2.0 preview distinct from this same-version candidate.

Talos owns installed acceptance with explicit SDK and TUI selection,
separate approvals and recovery. Use the action fixtures for
[Linux](../../computer/qualification/linux/actions/README.md#semantic-target-for-an-installed-host),
[macOS](../../computer/qualification/macos/README.md#isolated-semantic-actions)
and [Windows](../../computer/actions/README.md#isolated-interactive-check).
Real permission changes, lock, logout, seat changes, multi-display and
200% DPI checks and model disclosure remain open. No image operation
ran on these candidates. No publication or change to default selection.

### Unix host candidate on 2026-12-31

[Talos #1629](https://github.com/wjhuang88/talos/issues/1629#issuecomment-8239695364)
reported [I445 installed-client results](https://github.com/wjhuang88/talos/blob/a63c5ec762722ad6c3266fa72cfab60aee329605/docs/iterations/I445-unix-computer-actions.md#host-verification)
for [PR #1631](https://github.com/wjhuang88/talos/pull/1631) at
`a63c5ec762722ad6c3266fa72cfab60aee329605`. The claim is
[PR #1630](https://github.com/wjhuang88/talos/pull/1630). Retain
[#1583](https://github.com/wjhuang88/talos/issues/1583) as the
original Windows record under the existing plugin claim.

We compared the [four Unix packages](#unpublished-native-packages-for-talos)
with that receipt. All lengths and whole-file digests match. Both
installed CLIs inspected all four as data. For execution Talos rebuilt
`f2025b7961374c9bd2f7a883ad4247377199cdaf` locally on Linux x86_64.
The helper and [native GTK app](#five-target-action-candidates) digests
also match. The earlier #219 build is separate.

The host team tested the installed TUI and an external Rust SDK client
under GNU and musl on private X11 and nested Wayland. Each of the eight
combinations invoked the button and replaced the value in separate tasks.
All eight final counts were `READBACK 1 1 0`. The 56 negative cases
returned `READBACK 0 0 0`. In eight further runs with a lost reply,
declining recovery preserved the pending record. Reconciliation cleared
it without replay. GTK can finish after an initial observation. Wait
for independent app evidence and observe again without repeating the action.

This candidate used simulated login1 and a loopback model. The receipt
covers installed interaction on Linux x86_64 only. The read-only
producer manifest records the producer's own checks. Keep host review,
merge verification and any further client results with Talos.

[Talos completed I445](https://github.com/wjhuang88/talos/issues/1629#issuecomment-8242400505)
in [#1631](https://github.com/wjhuang88/talos/pull/1631) at
`ed610f78e0c3dbe52e566d9d1457b3b55a5de567`.
[The verified merge record](https://github.com/wjhuang88/talos/blob/4f9bc9c51255c1844ac98d798924c9edf1a19657/docs/iterations/I445-unix-computer-actions.md#verified-merge)
in #1640 confirms all 27 files, four Unix package and helper digest
pairs, 20 frames and eight semantic exchanges. Both the merge and
`432fe25ee` passed the Linux x86_64 matrix above, with eight positive
pairs, 56 refusals without a write and eight recoveries without replay
per round. Both architectures on Linux and macOS passed native approval,
open, close and cleanup checks. Windows regression checks passed too.
Keep #210 open. The simulated login service and installed semantic
results do not qualify image access, real login transitions, physical
devices or distribution.

### Linux observations on 2026-12-29

Built on Arch Linux x86_64 with Rust 1.99.0, locked, debug,
`--target x86_64-unknown-linux-musl`. The test checkout started at
`82b4fdf92a665b68c5a4238a839378716a64072f` and added the standalone
portal example to the existing `atspi` feature. No helper source or
lockfile changed in this check. Portal source SHA-256
`7f527ad23ade4152921049a408cd9dc0ada817dd77db35610179ba7028ea87a4`,
manifest `18dc5e7b9c28cfe98a2f0f13b8667481e1020a01d1fc0a5f3f710170a17371db`
and lockfile `459517293066a22646ff10f280f940694adaa0ef435bff495b44ec3f80ab8037`.
These identify local qualification tools. No new Linux TBND was made.

Used disposable Bubblewrap sessions with private home, PID, runtime,
D-Bus and network namespaces, software rendering and no host display
or input device. Xvfb 26.1.0-4, GTK 4.24.2, AT-SPI 2.62.2, niri 26.04,
headless Mutter 51.2, PipeWire 1.6.12, xdg-desktop-portal 1.22.2 and
its GNOME backend 51.0. The document portal lacked FUSE in isolation.
No document operations or live user sessions were required.

| Example and feature | Local executable SHA-256 | Independent result |
| --- | --- | --- |
| [qualify_x11_capture](../../computer/examples/qualify_x11_capture.rs), x11,atspi | `306f928fa031994519dcc8f79a49aac69dcac88ec2791b093fdbebf63d4863a7` | Covered target 19,200 green pixels, visible control rectangle 19,200 red. Wrong session, previous observation, both revocation points, resize and destruction refused. |
| [qualify_atspi](../../computer/qualification/linux/atspi/probe.rs), x11,atspi | `4a38b851db61229ae807df0da056d0e73cde82aaadcce5be71a14b88adb4d276` | GTK readback on X11 and nested niri verified Unicode replacement, stale and denied references and a lost reply after mutation. The write to A on niri kept B focused. |
| [qualify_wayland_portal](../../computer/qualification/linux/portal.md), atspi | `992e089b0ff864ff75f2f0a0e6b954fadb0b48bd139f585719503f168da095e9` | Compared public property masks to independent busctl readings on each isolated session. |

For each Wayland configuration the probe found no portal before explicit
fixture startup. Then it took four samples, three with independent public
property checks. The [private test bus](../../computer/qualification/linux/test-portal.py)
also covered malformed values, denied reads, independent timeouts and
withdrawal. It reported a window with an explicitly zero device mask
separately from a window with an unavailable input interface.

| Wayland configuration | ScreenCast sources | RemoteDesktop devices |
| --- | --- | --- |
| Nested niri over private Xvfb | 0 | 0 |
| Headless Mutter with both GNOME interfaces ready before the public portal | 7 | 7 |
| Headless Mutter with only ScreenCast configured | 7 | Unavailable |
| Headless Mutter with only RemoteDesktop configured | Unavailable | 7 |
| Headless Mutter with public portal started before backend readiness | 0 | 7 in this run, also 0 during setup experiments |

The unavailable cases returned `InvalidArgs` for the omitted interface.
Mask 7 includes all three known bits of the corresponding group. During
cold startup the GNOME backend itself reported 7 while the public
interface still reported zero. Preserve the public answer. No screenshot
approval, portal session, frame or pointer delivery was tested here.
Keep real grant, revocation, target-bound input and image readback
separate from discovery.

### Native platform checks on 2026-12-29

The [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162535697027)
and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162535696979)
workers at `7282b4d26935d8c45ebf84b78ee5b25fa261f1a4` ran macOS 15.8.3,
images 20261215.0602.1 and 20261215.0925.1 respectively. Each checked
four synthetic permission combinations and then reported
`accessibility=true screen_recording=true` for the passive probe
itself. The probe SHA-256 values in that order were
`c694c2230fa3b871c6dfab85e24c120adab327cc4fa1d9f7d5f8e278a744609e`
and `af8143c4a8cbe1a4736eed467e66e357351ec99d363517f659b16dcd4401690c`.
Neither worker requested permission or tested a window.

The [Linux x64](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162535697001)
and [ARM64](https://github.com/wjhuang88/talos-plugins/actions/runs/52534236584/job/162535697062)
musl workers passed the private portal fixture. The same commit in a
clean local x86_64 checkout repeated the seven X11 cases, GTK checks
on both desktops and four samples per portal configuration. Three pairs
of independent public property queries agreed in each configuration.
The cold start reported 0/0 on this run even though the GNOME backend
reported 7/7. The other four configurations matched the table above.
The debug probe SHA-256 values were
`b7cf84a020b08454111b779f28ab459eb157d28fe60827db3435794488ab9fe4` (X11),
`61ea8f2e2d71d3d8bd588068f5a65b7e6aa4c174d60f9b1b268653c2cb2bbb7f` (AT-SPI) and
`a3017c25e96303f243aec29a463c1a13c0f87aa649ca9cf3a69595d70f6898d1` (portal).
Keep each debug build tied to its checkout.
[Main](https://github.com/wjhuang88/talos-plugins/actions/runs/52537668711)
confirmed both macOS versions, probe digests and flags, and both
Linux private bus checks.

### Window source configuration without an input interface

In three fresh headless Mutter sessions using the ScreenCast-only
configuration above, an independent GIO client confirmed that the
public owner exposed ScreenCast and omitted RemoteDesktop. Before,
during and after each check, the same musl probe built from
`7282b4d26935d8c45ebf84b78ee5b25fa261f1a4` reported a window source
and no readable input mask. Property reads returned 7 and InvalidArgs.

For each check the client subscribed to the matching request path
before calling `CreateSession` and `SelectSources` on that owner.
The options requested one window only (`types=2`, `multiple=false`),
a hidden cursor (`cursor_mode=1`) and no persistence (`persist_mode=0`).
Both responses succeeded. No stream, device or restore token was returned.
An exploratory check had assumed a positive Session version. This
portal exported version 0. The three checks verified
the actual property and Session interface before `Close`, then an
absent interface and UnknownMethod on the same property afterwards.

The client stopped before `Start`. There was no chooser, user grant,
PipeWire stream, captured image or input. The repository probe remains
passive. A configured source does not authorize capture or a pointer.

### Linux display qualification on 2026-12-31

These are isolated checks outside both Linux package profiles. The
[focused X11 example](../../computer/qualification/linux/x11.md)
requires XRes 1.2 to supply a matching local client PID. The
[Wayland configuration example](../../computer/qualification/linux/portal.md#configure-a-single-source-and-close-before-start)
addresses the running public portal. It never starts a stream. The
original passive probe still makes only the two property queries.

On Arch Linux x86_64, Rust 1.99.0, locked debug musl builds from clean
clones produced these local test tools. The digests identify the runs.
They are not release assets. The correction affected X11 only.

| Tool | Source | SHA-256 |
| --- | --- | --- |
| qualify_x11_capture | [89cba9a5](https://github.com/wjhuang88/talos-plugins/commit/89cba9a56668e9fe6e6cd80c0783e985e00fce3e) | `a387a1886910a89f8d580cd9699979cb8ef6c9bae7167490a36996fb1b03cf04` |
| qualify_wayland_portal | [4f1776dd](https://github.com/wjhuang88/talos-plugins/commit/4f1776ddd09d83598ab1ec8aeafd4a3baa0fa0f0) | `2b0c97ca72e9c2a4166d6b3b2ab7a225692ea99284e86f3a769510b65e502ae3` |
| qualify_wayland_window | [4f1776dd](https://github.com/wjhuang88/talos-plugins/commit/4f1776ddd09d83598ab1ec8aeafd4a3baa0fa0f0) | `23311b533bf15c20b0e321fa11fad705aa313a4f48b27bd24b290f1e41812201` |

Private Xvfb passed seven existing checks and thirteen focused checks.
The latter accepted the selected green drawable with a deliberately
incorrect client PID property. They rejected a foreign PID, coverage,
focus loss, a focus round trip, withdrawal, clipping and mapped or
transient InputOnly siblings. The low-level overlap check still read
green while the synthetic root control showed red.

Technical and API review rejected the X11 code at `4f1776dd`. A private
one-pixel peer demonstrated a read after withdrawal during the geometry
reply and a frame reaching the caller before the outer guard rejected
it. At `89cba9a5` both paths recheck events, expiry and withdrawal after
blocking queries, immediately before GetImage and before returning the
frame. The [private peer regression](../../computer/tests/x11_revocation.rs)
checks the request and the inner result separately, including expiry.
All 52 Linux x11,atspi tests passed. Independent technical, security
and API follow-up reviews accepted the corrected qualification scope.

One fresh headless Mutter 51.2 session ran PipeWire 1.6.12, the public
portal 1.22.2 and GNOME backend 51.0. Private bubblewrap namespaces
excluded host displays, input devices and networking. No owner was
present before explicit startup. With RemoteDesktop disabled, three
successive requests on fresh private connections configured window-only
sources and verified session closure. The passive probe reported all
three source types and InvalidArgs for devices. A separate private bus
checked withdrawal and reacquisition of the same owner, mismatched and
duplicate responses, denial, missing replies, malformed results and
failed closure. No chooser, user grant, screen frame or device input
occurred on Wayland.

Both results require further work to bind a native source to a selected
semantic window, protect private content and validate a separate input
route. They add no capability or dependency to a distributed helper.

## Separate macOS visual candidate

Under C8, retain the [five existing candidates](#unpublished-native-packages-for-talos)
and the seven-operation Unix contract with [Talos #1629](https://github.com/wjhuang88/talos/issues/1629).
The [macOS 15+ button build](../../computer/qualification/macos/README.md#isolated-button-images)
is a separate, unpublished 0.2.0 experiment. It adds only window observation
and pixel-selected activation of eligible AX buttons. Both the helper
and the packager distinguish this profile. The installed Unix host requires
a separately reviewed change to accept the additional capabilities and
authorize images. Retain the semantic build for those clients.

Run the passive Mac builds and the pinned Kit before the separate opt-in
desktop qualification. Keep per-CPU and per-operation evidence distinct.
Scroll, typing, single keys, custom surfaces, transitions and disclosure
to a model are outside this candidate. Real-device and installed-client
checks remain open. No distribution or change to the download index.

### First isolated AppKit image run

The [native builds](https://github.com/wjhuang88/talos-plugins/actions/runs/52886616151)
from `6646b7872c2620fe01b977edec33aed69da189b9` matched the
[reviewed pair](https://github.com/wjhuang88/talos-plugins/pull/225#issuecomment-8241789634).
The two Test Kits and CLI each accepted the original and restored package
and rejected eight controls per target. In the separate
[protected fixture run](https://github.com/wjhuang88/talos-plugins/actions/runs/52886671218)
on both CPUs, withholding observation produced zero images, clicks and
guard events. Request four in the new secure-field case then ended before
the frame prefix on each CPU. The initial driver could not identify the
exit category. This is a failed run. It establishes neither a refusal
receipt nor the cause of termination.

Screen the AX children before enumerating windows, use typed Core
Foundation reads for [the window metadata](../../computer/src/macos/ax/actions/screen.m)
and check [synthetic overlaps and invalid types](../../computer/qualification/macos/screen-test.m)
without a display. Report only known termination categories on a broken
pipe. Never replay the request or print the helper's error stream.

### Second isolated AppKit image run

The [passive main builds](https://github.com/wjhuang88/talos-plugins/actions/runs/52890129970)
at `091e3e7e9693f4c8e9f912af6f984def0b0f44c6` matched the
[reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/226#issuecomment-8242348206).
In the [protected run](https://github.com/wjhuang88/talos-plugins/actions/runs/52890141799)
on both macOS 15.8.3 workers at 1×, withheld observation, a secure
field and a covering panel each produced zero returned images, clicks
and guard events. The first positive observe returned `stale_target`
on each CPU. Neither reached the click. Those refusals alone do not
establish that the helper can distinguish a safe window.

Use a standard window with a hidden title, no opening animation and
an explicit first responder. The [opt-in preflight](../../computer/qualification/macos/README.md#isolated-button-images)
checks a fresh private child and reports only a fixed failure category.
Keep the rejection criteria and the wire errors unchanged.

### Third isolated AppKit image run

For `a4025782a6534b07c81e270ab3dd4c671a3f59ba` the [native packages](https://github.com/wjhuang88/talos-plugins/actions/runs/52896498628)
matched the [reviewed builds](https://github.com/wjhuang88/talos-plugins/pull/228#issuecomment-8243273767)
and passed the same offline acceptance and rejection cases. The
[protected run](https://github.com/wjhuang88/talos-plugins/actions/runs/52896516915)
on Apple Silicon and Intel reproduced each helper and package. On
macOS 15.8.3 at 1×, denial, the secure field and the covering panel
returned no images and caused no clicks or guard events. Both metadata
checks then stopped at `child-value`. The independent probe saw
`kAXErrorNoValue` for `AXChildren`. This identifies a failing check in
the new child. It cannot establish every cause of the prior failure.
Neither positive case ran.

[Apple requires a child list for containers](https://developer.apple.com/documentation/applicationservices/kaxchildrenattribute)
and [distinguishes a missing value from a failed message](https://developer.apple.com/documentation/applicationservices/1462085-axuielementcopyattributevalue).
Check both the complete and visible lists in the visual adapter. Reject
either list if it has members, has the wrong type or cannot be read due
to a messaging or provider failure. Recheck the selected leaf before
pressing. These attribute rules do not relax the button role, ownership,
focus, hit, geometry, overlap or permission checks.

### Fourth isolated AppKit image run

The [protected test](https://github.com/wjhuang88/talos-plugins/actions/runs/52899487165)
at `e3c36618813d5d0fb5a9b45a9823229b119199fc` reproduced both
[reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/229#issuecomment-8243804325).
The same three negative cases passed on Apple Silicon and Intel at 1×.
The preflight then exited without a recognized terminal stage on both
workers. This run cannot distinguish an interrupted process from a
malformed or missing receipt. Neither positive case ran.

In the [ignored metadata test](../../computer/src/macos/ax/actions/screen/probe.rs)
flush a fixed marker before each group of checks. Allow only known
markers and exit categories into the failure report. Never credit a
partial result, print the input or error stream or retry the operation.

### Fifth isolated AppKit image run

At `21a8506569e2411f007a9e280822a00acc02f151` the
[protected test](https://github.com/wjhuang88/talos-plugins/actions/runs/52902163008)
reproduced both [reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/230#issuecomment-8244198942).
The Apple Silicon and Intel workers on macOS 15.8.3 at 1× passed the
three negative checks with zero images, clicks and guard events. Both
preflight processes terminated with `SIGABRT` during `selection`,
after the AX checks and before the filter and positive case. This
localizes a failure to the native selector. It does not establish a
particular system call or qualify observation or input.

Use [test-only native stages](../../computer/qualification/macos/README.md#isolated-button-images)
to separate the display, mode, window list and content filter checks.
Keep the eligibility rules and the release protocol unchanged.

### Sixth isolated AppKit image run

At `c5a555976fbdaaf9eef660f8cc8f3fb3589bea8d` both
[Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52905193671/job/163789247476)
and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52905193671/job/163789247016)
reproduced the [reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/231#issuecomment-8244577941).
Each passed denial, secure neighbor and coverage at 1× with no images
or effects. Both metadata probes then ended with `SIGABRT` in
`CGGetDisplaysWithRect` before checking display bounds. No positive
image or button result came from either run.

The [Core Graphics binding tests](https://github.com/servo/core-foundation-rs/blob/14d8c7fb828a1d2c139dd345a6860b0e9648137b/core-graphics/src/display.rs#L942-L956)
document an initialization requirement for this call. On the approved
path, call `CGMainDisplayID` first and reject a missing display.
Continue selecting by AX bounds only. The [synthetic test](../../computer/qualification/macos/screen-test.m)
checks order, failed initialization, an empty or ambiguous result, a
failed query and a unique secondary display without touching a desktop.

### Seventh isolated AppKit image run

At `b574dc3de5fee62b2cc22b08342078bd272fb0c7` the
[Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52907430230/job/163796497038)
and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52907430230/job/163796496740)
workers reproduced the [reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/232#issuecomment-8245042729).
Both macOS 15.8.3 runs at 1× passed the same three denials without
images or effects. Both passed the display queries and returned
`covered` before filter construction. Neither reached a positive
image request. This result cannot identify the overlapping object.

Place the [synthetic app](../../computer/qualification/macos/visual-app.swift)
away from the center before first display. Never move a live target
to clear a refusal. In the separate metadata probe, categorize the
first overlap without exposing identifiers or bounds. The production
selector still refuses every intersection in front of the target.

### Eighth isolated AppKit image run

At `e9187a64d099225feb4d7d3ded100eb5c3bcc386` the
[main builds](https://github.com/wjhuang88/talos-plugins/actions/runs/52910553393)
matched the [reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/233#issuecomment-8245401001).
On both [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52910565116/job/163806749493)
and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52910565116/job/163806749887)
the three refusal controls at 1× on macOS 15.8.3 had zero images or
effects. With the new placement the first preflight returned
`containing-layer`. The rectangle of a different process at a nonzero
layer contained the whole target. This does not identify the owner,
a cursor or a visible obstruction. Neither positive operation ran.

Use only [test metadata](../../computer/qualification/macos/README.md#isolated-button-images)
to compare standard level classes, window alpha, display bounds and the
result of [excluding desktop elements](https://developer.apple.com/documentation/coregraphics/cgwindowlistoption/excludedesktopelements).
The two lists can change between queries. Keep the first refusal even
if the second is clear. Never interpret a matching window level as
authority to ignore a layer.

### Ninth isolated AppKit image run

The [reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/234#issuecomment-8246041494)
at tree `0436a5c483e455c5fd5723b8a77a5485525c6729` matched both locally
built Mac helpers and TBNDs in the [manual run](https://github.com/wjhuang88/talos-plugins/actions/runs/52914534000)
from `c7264927ed29353325fd2aae7d426954423006df`.
[Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52914534000/job/163819720421)
and [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52914534000/job/163819720618)
each passed three refusal controls at 1× on macOS 15.8.3, Swift 6.1.2.
The fixture hashes were `9ac3fc210be8d793321dfab7310725170f8a35d4b6baf08d02a95bc65e9a57ff`
and `f57482938f2d1bc98444416d77b5f4dfb5cf0d7aec1c7f98a881b1bf73980097`
respectively. The first positive case stopped in preflight on each CPU.
No positive image, input or lost-reply recovery was exercised.

The first preceding intersection was at the standard Dock level with
unit window alpha and display-sized bounds. A new list excluding desktop
elements also contained a full overlap. This does not prove the same
window was present in both samples or that the owner was Dock. Neither
[partial visibility](https://developer.apple.com/documentation/appkit/nswindow/occlusionstate-swift.struct/visible)
nor [on-screen status](https://developer.apple.com/documentation/screencapturekit/scwindow/isonscreen)
can prove full visibility. Do not exclude this level or change the
desktop to clear the refusal.

Compare a separate [macOS 26 run](../../computer/qualification/macos/README.md#isolated-button-images)
using the same two target triples, source and manual authorization rules.
Record its local builds separately. Keep the original system available
and preserve the macOS 15.0 minimum.

### Tenth isolated AppKit image run

The [macOS 26 comparison](https://github.com/wjhuang88/talos-plugins/actions/runs/52916908555)
used `cd21949ca053e2fe422440d19d7836bbebe30bfd` on fresh native
macOS 26.7.3 machines at 1× with existing AX and recording grants,
Rust 1.99.0, Swift 6.3.3, Apple clang 21.0.0 and SDK 26.5.
Each worker reproduced its local helper and TBND twice.
The [macOS 15 builds](https://github.com/wjhuang88/talos-plugins/pull/235#issuecomment-8246423558)
use a different toolchain and have their own digests. Only the
following local builds ran in this comparison.

| Target | TBND SHA-256 | Helper SHA-256 | AppKit SHA-256 |
| --- | --- | --- | --- |
| [`aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52916908555/job/163827517159) | `b643c65b530d9120a5065de0fb6089cfdc37e36182677e15837148b1deaee319` | `d242ae4670b23c8cbb1f5cf7078d62cc22d82e40b829019d785ee53f57cf537a` | `4c8a0a857396cbffe758e76b19dbbb6a2e18f0787b21b71c3c0872d868d6c81b` |
| [`x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52916908555/job/163827516766) | `15d944c9d9c2012ad0ccdb4a97d4960e60bbbea0d7c1697f126116b17b516270` | `3396b4f3742fb1ddbc2b53e29bb1697805e4d3673a57edbc7dde4fe7cb0a028e` | `43ff2514112990f8e430892ef4a382eb7fb9ba082d8479b6321d4c46eed6bf83` |

Both jobs passed the first three refusal controls with zero images,
clicks and guard effects. Both then failed preflight at the same
four categories as the [macOS 15 run](#ninth-isolated-appkit-image-run).
No positive capture or click ran. Changing OS and SDK did not remove
the full overlap.

The short-lived visual app requested the regular activation policy
at each launch. Isolate Dock registration using the [accessory policy](https://developer.apple.com/documentation/appkit/nsapplication/activationpolicy-swift.enum/accessory)
before creating the window. Keep the standard foreground window,
normal level, AX checks and unfiltered overlap refusal. Do not infer
the identity of the obstruction or change system presentation settings.

### Eleventh isolated AppKit image run

At `bb9ac48097b5520de7d06cc932c63e8cd6c30e86` both macOS 15.8.3
jobs used Swift 6.1.2, Apple clang 17.0.0 and SDK 15.5. They rebuilt
the [reviewed helpers and packages](https://github.com/wjhuang88/talos-plugins/pull/236#issuecomment-8246856079)
locally with Rust 1.99.0. Each matched the corresponding digests.
The accessory fixture passed the three refusal controls at 1× with
zero delivered images, clicks or guard effects.

| Native job | Fixture SHA-256 | First containing layer |
| --- | --- | --- |
| [Apple Silicon](https://github.com/wjhuang88/talos-plugins/actions/runs/52919574727/job/163836188338) | `b7851d078f0b2b38e91fac7c781b6bba77874e32b76324674e9e8d89c6a68a81` | `above-saver` |
| [Intel](https://github.com/wjhuang88/talos-plugins/actions/runs/52919574727/job/163836188560) | `e54e975745f324e2ee0f91e81cfa3fe0ec7135d0030449932be827f82cb5b7fa` | `dock-level` |

In both cases the first overlap had unit window alpha and display-sized
bounds. Excluding desktop elements still left a full overlap. Neither
job reached the positive cases. The different layer categories cannot
identify an owner or establish that the activation change affected it.

The test window could report readiness on its first active event loop
turn. Require the [fixture's launch and stability checks](../../computer/qualification/macos/README.md#isolated-button-images)
before any command. A ready window still requires independent AX and
unfiltered overlap checks. Do not retry a refused operation.

### AppKit visibility after launch

The [macOS 15](https://github.com/wjhuang88/talos-plugins/actions/runs/52923123090)
and [macOS 26](https://github.com/wjhuang88/talos-plugins/actions/runs/52923786305)
workers built `31cb3fff4b8f75a4ac538ea59b9dfb94275f449a` locally
with Rust 1.99.0. The new [AppKit fixture](../../computer/qualification/macos/visual-app.swift)
waited for launch and six consistent samples of its own window
before reporting readiness. Each job used a fresh hosted console
at 1× with existing Accessibility and Screen Recording grants.

All four jobs passed the same three refusal controls. Missing image
approval, a secure field and a covering panel each resulted in zero
delivered images, clicks and guard events. The separate metadata
probe stopped before the first approved observation. All four jobs
failed with 3 of 18 cases complete. Positive capture, pixel selection
and lost-reply recovery remain unverified.

The first preceding intersection contained the fixture and had
`dock-level`, `unit-alpha` and `display-sized` classifications.
A later list excluding desktop elements still showed a full overlap
(`filtered-contained`). The classes cannot identify the owner or
establish actual pixel coverage. The extra launch checks did not
remove the refusal. Keep the unfiltered visibility check.

| Native job | TBND SHA-256 | Helper SHA-256 | AppKit SHA-256 |
| --- | --- | --- | --- |
| [macOS 15.8.3 `aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923123090/job/163847763264) | `1179d83ec094ae4abaa5d370b760fed509e3e2ab15c5ee8b2d0d2bfd3c12658b` | `e186ac79e4bce0b76d83ea85a1d0809562eb48dc514f22a6e9699f568c86e132` | `7ab491d6573478b70c9034ea6e7b535a7942078637598d6c690dadeede92b6f5` |
| [macOS 15.8.3 `x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923123090/job/163847762754) | `2e15e918e963d3ef0b4a5b4a8d06d91994394d6d013427e355679dadc5b51272` | `ddbe6058d647238785c2a8c4e1f6b9591dffdba24bb1869983f3e555a9b8e8f5` | `a9d6ae39a673f86669f43defd1c42142ee080c2339bf5e92363c2b5cb13f3f5e` |
| [macOS 26.7.3 `aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923786305/job/163849965197) | `a43b6fdaeccec264a6709c22ed102421fce75661d925d2d00128288216452829` | `15c49a3e7692dfc1bdc6d3bf0eeebfeb6c6ecd438dd6b225792f61886e73c409` | `6d01ead66bf5b97989ef5bd23bca397e85645cb386365edca6117793e55f4406` |
| [macOS 26.7.3 `x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923786305/job/163849964975) | `eaf051106a17bb62b1215e3ee83cefccd03c526af14eb5d1d87680c6b249a5c8` | `12d916fb3112980d53e6f7537a8b255407f0651aee818ccc704cdcecb5070718` | `25f61e4e4bdc40e0e2216b05e7fc36b14bbb0a4d2d60180e6bb504f356d06e38` |

On macOS 15.8.3 the workers used Swift 6.1.2, Apple clang 17.0.0
and SDK 15.5. Those helpers and packages matched the passive builds.
The macOS 26.7.3 comparison used Swift 6.3.3, Apple clang 21.0.0
and SDK 26.5. Its helper and package hashes differ on both CPUs.
The local handoff contains only the macOS 15 builds. Both passive
native builders passed the [padded bitmap tests](../../computer/qualification/macos/screen-test.m)
with and without diagnostic markers and the Swift fixture checks.
These tests cover conversion and startup logic only.

The [original Apple Silicon handoff](../computer-macos-handoff.md)
and command below document the button-only candidate. For new device
work use the [combined check](../computer-visual-handoff.md) once.
For the historical [isolated button check](../../computer/qualification/macos/README.md#isolated-button-images),
use a clean local checkout at the source above on a disposable,
unlocked Apple Silicon console with one unobstructed display,
existing grants and explicit approval for the synthetic cases.
Leave other windows and security settings alone. Use Python 3.14,
Rust 1.99.0 and a fresh output directory.

```sh
python3 -B scripts/qualify_computer_ax_actions.py --isolated-macos-desktop \
  --approve-local-buttons --output target/appkit-check
```

Require the metadata check, all 18 case results and exit 0. Retain
only build information, digests, permission state, fixed result
categories and counters. Stop on any failed check. Never save or
send images, live identifiers or pipe data. No repeat of the
[semantic checks](#native-semantic-receipts-on-2026-12-31) is needed.

## Separate Linux X11 visual candidate

C8 adds an [isolated two-button X11 build](../../computer/qualification/linux/actions/README.md#isolated-x11-button-images)
for the two Linux musl targets. It keeps the existing semantic packages,
the legacy session and the Wayland contract intact. Its distinct package
profile carries [three additional runtime dependency records](https://github.com/wjhuang88/talos-plugins/blob/4e7ba0bf002ad891b4e0e164079a8e84175920b6/package/COMPUTER-X11-INVENTORY.tsv).
Only the private display tests authorize button images and individual
AT-SPI actions. The manual workflow selects a platform explicitly.
Do not install this build with I445 or publish it.

Review of the first implementation exposed a late lock during a blocking
X11 query. A test button could still activate and the helper could read
the drawable before detecting withdrawal. Further review identified
button mutation during login checks, delayed event reads and a final
lock before image delivery. The [implementation](../../computer/src/domain/session/linux/actions/screen.rs)
checks the login again after X11 waits, repeats the button and hit tests,
checks pending events without draining a socket and applies the shorter
deadline to native work. Delivery has its own final login check.

At `4dfca866fe349bb9b568160820ac609e0c4b1dac` the private Linux x86_64
[driver](../../computer/qualification/linux/actions/buttons.py) passed
35 cases with Xvfb and simulated login1. At 1× and 2× a successful click
used one image and produced one action. Withholding permission, a secure
neighbor, existing coverage, a lock before acquisition or a button
change during the final login check prevented any GetImage request.
After acquisition, a late lock produced one read and zero returned images.
Changes before input prevented any click. A discarded reply left one
observed action with no replay. All guard counters stayed zero. Separate
technical, security and API reviews accepted the corrections. No real
login, installed image client, model or physical display was tested.

### Isolated X11 button results

At `2160436a02caba6dcd690518621069d3e216de57` the [four native packages](https://github.com/wjhuang88/talos-plugins/actions/runs/52894542368)
matched the [reviewed builds and digests](https://github.com/wjhuang88/talos-plugins/pull/227#issuecomment-8243042451).
Both Kits and the CLI repeated the 24 positive and 96 negative checks
offline. Each protected job built the source on its own CPU. The two
Linux helpers and archives matched the corresponding passive builds.

| Native musl job | Private display | Cases | Archive SHA-256 |
| --- | --- | --- | --- |
| [x86_64](https://github.com/wjhuang88/talos-plugins/actions/runs/52894554781/job/163754466599) | Xvfb 21.1.22, GTK 4.22.4, AT-SPI 2.60.4 | 35 passed | `efa9a1ac28099678967d353c9575276a668dfa2a462a75c4b55ed8079cdab55a` |
| [aarch64](https://github.com/wjhuang88/talos-plugins/actions/runs/52894554781/job/163754466198) | Xvfb 21.1.22, GTK 4.22.4, AT-SPI 2.60.4 | 35 passed | `4da7deac8951f6fda431f637f49052e5a0774528a3e673d00ae8e2b978cf3abd` |

Both workers used an isolated session bus, simulated login1 and explicit
local fixture approval. At each scale the positive action returned one
masked image and activated the requested button once. A lock before
capture prevented the read and a lock at handoff suppressed the image.
A discarded click receipt left one effect. No guard fired. The X RECORD
observer counted requests only. No physical desktop, real login or Unix
image client was involved.

### Wayland identity and image refusal

A private run with `DISPLAY` and `XDG_SESSION_TYPE=wayland` but no
Wayland socket variables advertised the two X11 operations. That was
a negotiation defect. No image or input was demonstrated in that case.
[Reject conflicting hints](../../computer/src/x11/buttons.rs) before
advertising either operation and keep the host environment at the
approved session bus alone on Wayland.

On x86_64 Linux, `4ff6877be23a0eb81f1d145671f37108bc74a839` built
the musl button helper twice. Its SHA-256 was
`0f9451a611bc126fd3463e1ebcf49ca567c15f60eecaaf74974fa0361fb8deae`
and the package was
`ba5b824ab474e41f9e9f1d5fe9df1ff5dcbe0b7dc6fdf688ec8ef112b6ebb3b5`.
The two Test Kits and CLI passed six positive and 24 negative checks
offline. All 35 isolated X11 checks still passed.

The [Wayland driver](../../computer/qualification/linux/actions/README.md#wayland-refusal-and-window-identity)
ran three times each with niri 26.04 and Sway 1.12. Each run matched
two distinct GTK PIDs and window IDs despite identical nonempty titles
and application IDs. The focus change invalidated the earlier button.
All four image requests failed without attachments. There was no
connection to the test X socket and both applications reported zero
effects. Sway gave each window a separate toplevel identifier. Closing
one preserved the other. Both compositors announced the toplevel list.
Only Sway announced a window capture source and image copy. These
checks never bound those interfaces or requested a cast. They used
private compositors with simulated login1. Keep Wayland at seven
operations until source identity, visibility, authorization, capture
and revocation have independent evidence.

### Hosted mixed display tests

On `e3c36618813d5d0fb5a9b45a9823229b119199fc` both protected Linux
jobs reproduced the [reviewed TBNDs and helpers](https://github.com/wjhuang88/talos-plugins/pull/229#issuecomment-8243804325).
Each passed the 35 X11 cases above, then checked the same local helper
in another private container with Sway 1.11, Xwayland disabled and
simulated login1. Both registries reported the list and image copy
interfaces but no toplevel image source. Both applications stayed
unchanged. In each job four image requests were refused without
attachments and one stale target failed. The X socket received no
connection. No image was requested from the compositor.

| Native musl job | TBND SHA-256 | Helper SHA-256 |
| --- | --- | --- |
| [x86_64](https://github.com/wjhuang88/talos-plugins/actions/runs/52899496760/job/163770551080) | `ba5b824ab474e41f9e9f1d5fe9df1ff5dcbe0b7dc6fdf688ec8ef112b6ebb3b5` | `0f9451a611bc126fd3463e1ebcf49ca567c15f60eecaaf74974fa0361fb8deae` |
| [aarch64](https://github.com/wjhuang88/talos-plugins/actions/runs/52899496760/job/163770551491) | `88f6093aba3dbeb60fd5a08d1ec6ce459bd54bb76fa7a1ed6609a639dab0b189` | `0dee710d90985e77e557e2fbbac5b1b63d29d17cf79a93a90c5e2c8960322fda` |

### One private Wayland source

[Standalone qualification](../../computer/qualification/linux/actions/README.md#private-sway-window-source)
at `974463a1355eb4b9dcd83dc0a1b2db487cf74871` on x86_64 Linux
used Sway 1.12, wlroots 0.20, GTK 4.24.2, Wayland 1.26.0 and
wayland-protocols 1.50. Three clean runs each passed ten cases with
explicit local button approval. The registry-only probe reported all
three interfaces at version 1. The source client bound one window by
identifier after the separate driver checked the compositor's PID,
the two GTK PIDs, focus, position and the two distinct handles. Only
the new fixtures ran on this private Sway. No helper was mounted.

| Local executable | SHA-256 |
| --- | --- |
| Registry probe | `6bb7b32ca58fe4ce892f720f115efc07ad954f6c507e882826d086aaf2b003c3` |
| Source client | `1761fdf55f4263f9946d818e757c125ceaec9e9634ae30f17660b241957866b0` |
| GTK fixture | `3683581fb9037175339a8afbeb0f10d3ce030b7b62b274fe4874843bc201894e` |

Per run the source client reported zero captures for a wrong peer,
duplicate and unknown IDs, background selection in an unchanged pair,
two early withdrawals, exit and a new window taking focus. Withdrawal
after one frame prevented pixel inspection. One positive frame matched
the blue and green markers in memory. The overlapping, identically
named neighbor had the reverse order. The applications independently
reported zero actions and guard effects. The 35 X11 cases and the niri
and Sway image refusals still passed separately. No ordinary desktop,
layer or popup visibility, lock, installed host or input device was
qualified by this sample. The Wayland helper still supports seven
actions without images.

### Diskless Linux login and lock checks

Clean producer `8ec4d15c69b6f4028a0f9edd5f49b9162e944618` used
Rust 1.99.0 on Arch Linux x86_64, the locked `x11-visual` profile and
the [five private guest cases](../../computer/qualification/linux/actions/seat.md).
The locally built helpers and TBNDs matched across two builds and
matched [main](https://github.com/wjhuang88/talos-plugins/actions/runs/52905182786).
The two Test Kits and the CLI accepted the original and restored
package and rejected all 24 negative controls offline.

| Local input | SHA-256 |
| --- | --- |
| x86_64-unknown-linux-musl TBND | `ba5b824ab474e41f9e9f1d5fe9df1ff5dcbe0b7dc6fdf688ec8ef112b6ebb3b5` |
| Helper | `0f9451a611bc126fd3463e1ebcf49ca567c15f60eecaaf74974fa0361fb8deae` |
| GTK application | `3683581fb9037175339a8afbeb0f10d3ce030b7b62b274fe4874843bc201894e` |
| X RECORD counter | `c6f5a2128df47b8020eb393037e9f7d690f314a88fb000740a28083406764cbd` |

Five fresh QEMU 11.2.0 KVM boots used kernel 7.3.11-arch1-2, systemd
263, dbus-broker 37, GTK 4.24.2, AT-SPI 2.62.2 and Python 3.14.10.
There was no disk, external network, forwarded input or host desktop.
A guest-only PAM service registered the local user on seat0 and tty1.
It supplied the X display item for Xvfb 26.1.0. The Wayland session ran
Sway 1.12 with Pixman and Xwayland disabled. A preliminary headless
Sway setup failed to start the GTK fixture. Use a private nested Xvfb
backend for Sway. Only the X11 button checks gave the helper `DISPLAY`.
All actions and local frame checks were limited to the new synthetic
targets. No model received images.

| Observation | X11 | Wayland |
| --- | --- | --- |
| Initial and rebuilt semantic sessions | Each invoked once and replaced the whole Unicode value once | Same |
| Set the lock hint, set and clear it, switch to tty2, switch back before use | Sixteen stale refusals across invoke, edit, observe and click | Eight stale refusals across invoke and edit |
| Independent locker | i3lock 2.16 in two guests, four stale refusals | Swaylock 1.8.6 in one guest, two stale refusals |
| End the login after observation | Both processes exited and the scope disappeared | Same |

All 30 stale cases finished within ten seconds from before application
launch through final readback, well under the 30-second observation
lifetime. The application and guard counters stayed zero. The guest
controller checked 16 X11 and eight Wayland terminal switches in strict
alternation. A separate check matched each fixed case and its counters.
Each refused image request caused zero additional GetImage calls.
Each invalidated pixel target had exactly one earlier permitted read.
Denial had no reads. Each successful X11 click at 1× and 2× used one
masked image and produced one effect. Discarding a click receipt
left one effect and no replay.

Setting a hint exercises the logind API only. In the independent lock
cases the locker signaled readiness and GTK lost activation while
`LockedHint` still read `no`. Neither locker was sent input or unlocked.
This verifies the observed combination. It cannot establish the same
behavior for a locker that preserves activation and sends no hint.

For each exit check the independent guest controller verified the live
application and helper in the login scope, helper arguments and open
pipes. It held both pidfds and asked logind to terminate the fixture
session. Within ten seconds the two pidfds signaled exit, the session
and cgroup disappeared and logind was still running. This covers
system session cleanup. It leaves physical login, display-manager
logout, other lockers, installed-client supervision and ARM64 system
transitions open. Keep the previous semantic handoff and #210 open.

## Unix button handoff for Talos

At [`31cb3fff4b8f75a4ac538ea59b9dfb94275f449a`](https://github.com/wjhuang88/talos-plugins/tree/31cb3fff4b8f75a4ac538ea59b9dfb94275f449a), [PR #237](https://github.com/wjhuang88/talos-plugins/pull/237)
and the main merge have the same tree. The
[reviewed packages](https://github.com/wjhuang88/talos-plugins/pull/237#issuecomment-8247388011) matched the
[main Computer builds](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112769) on all four targets.
The [PR checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52921047013) and
[main language checks](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112712) passed.
The [manual AppKit runs](#appkit-visibility-after-launch) failed
before positive capture. All four candidates remain local and unpublished.

Use `bundles/computer-0.2.0/31cb3fff4b8f/` in the shared checkout.
This directory is read-only. Check `SHA256SUMS` against the digest
below, then verify each listed file before inspection.
The directory includes `README.md`, `BUILD.md`, `EVIDENCE.md`,
`manifest.json`, `observations.json`, both fixture sources, three
payload samples, 20 semantic frames, 16 button frames, four receipts,
four static reports and four native TBNDs. The samples are synthetic.
There are no captured pixels or live session identifiers.

| Target and main job | Artifact ID | TBND bytes | TBND SHA-256 | Helper SHA-256 |
| --- | ---: | ---: | --- | --- |
| [`x86_64-unknown-linux-musl`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112769/job/163847720740) | 18312967022 | 1,734,160 | `ba5b824ab474e41f9e9f1d5fe9df1ff5dcbe0b7dc6fdf688ec8ef112b6ebb3b5` | `0f9451a611bc126fd3463e1ebcf49ca567c15f60eecaaf74974fa0361fb8deae` |
| [`aarch64-unknown-linux-musl`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112769/job/163847720523) | 18313075819 | 1,715,135 | `88f6093aba3dbeb60fd5a08d1ec6ce459bd54bb76fa7a1ed6609a639dab0b189` | `0dee710d90985e77e557e2fbbac5b1b63d29d17cf79a93a90c5e2c8960322fda` |
| [`aarch64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112769/job/163847720881) | 18311568655 | 424,583 | `1179d83ec094ae4abaa5d370b760fed509e3e2ab15c5ee8b2d0d2bfd3c12658b` | `e186ac79e4bce0b76d83ea85a1d0809562eb48dc514f22a6e9699f568c86e132` |
| [`x86_64-apple-darwin`](https://github.com/wjhuang88/talos-plugins/actions/runs/52923112769/job/163847720785) | 18312073474 | 438,135 | `2e15e918e963d3ef0b4a5b4a8d06d91994394d6d013427e355679dadc5b51272` | `ddbe6058d647238785c2a8c4e1f6b9591dffdba24bb1869983f3e555a9b8e8f5` |

| Local file | SHA-256 |
| --- | --- |
| `SHA256SUMS` | `5edb8b850b248c1b3e01092efcc67a73119a1b4f413ed83361a3f27166639d72` |
| `manifest.json` | `d980beddd0f1c37d050ac6b7edf6ef5d9ed822320604ea54f41c79eee57b170a` |
| `observations.json` | `10bd26c27653f5c4327f2d6b83529c33cc8c6c2a7b83b78049415ee66801121f` |

Run `sha256sum -c SHA256SUMS` or `shasum -a 256 -c SHA256SUMS`.
All 24 files must match. Every receipt is tied to the specific build.
The local x86_64 Linux package under `source-local` matched two
clean builds and its CI package. The other three under `ci-static-only`
are for static inspection only. Never launch a downloaded helper.
Rebuild locally on each native target with Rust 1.99.0 and Python 3.14
in a clean checkout of the recorded revision. Set `target` to the
corresponding native triple in the table. Use a new output directory.

```sh
python3 -B scripts/test_computer_fixture.py "$target" --visual --output target/unix-buttons
```

The [pinned Kit](../../.github/testkit-release.json), the
[preview.5 Kit and CLI](computer-extraction.md#talos-v0120-preview5-on-2026-12-25)
ran offline on Linux x86_64. Each accepted the original and restored
packages. Each refused the other four targets, truncation, trailing
data, a changed byte and withdrawal. Each four-package batch had
24 acceptances and 96 refusals. The producer also checked the ZIP
digests, receipt contents, TBND schema 4, CPU, license, target notices,
embedded file digests and static inspection text. Independent technical,
security and API reviews covered the changes. In private staging,
30 negative controls rejected altered packages, evidence, profiles,
frames, paths and permissions to use the files. The unmodified set
passed before and after the checks.

The [private pipe](https://github.com/wjhuang88/talos-plugins/blob/4e7ba0bf002ad891b4e0e164079a8e84175920b6/computer/actions/README.md#optional-unix-button-sample)
uses `--actions PID`, protocol 1 and `computer` 1.0.0 ABI 1.
Keep the original six operations on `--session`. The seven semantic
operations precede `observe` and `click` where available. Require
separate authorization for observation and the one matched button
activation. No global input, scroll, text insertion, keys, custom
surfaces or model transfer in the Unix button profile.

* [X11](../../computer/qualification/linux/actions/README.md#isolated-x11-button-images)
  needs only an approved `DBUS_SESSION_BUS_ADDRESS` and a local
  `DISPLAY=:N` for the image helper. Omit `DISPLAY` for semantic work.
  On both CPUs the [private X11 runs](#hosted-mixed-display-tests)
  passed 35 cases each. The tested helper and package bytes match.
  The [x86_64 virtual seats](#diskless-linux-login-and-lock-checks)
  add 30 stale refusals and two login exits with real logind.
  Physical login and ARM64 login transitions remain open.
* [Wayland](#wayland-identity-and-image-refusal) uses only the approved
  `DBUS_SESSION_BUS_ADDRESS`. Seven operations, no image transport.
  The standalone Sway image source is outside the helper.
* [macOS](../../computer/qualification/macos/README.md#isolated-button-images)
  uses an empty helper environment. Check AX and Screen Recording
  separately. Keep Intel at secondary support. See the
  [native results](#appkit-visibility-after-launch) for both architectures.

Keep the [I445 handoff](#unix-host-candidate-on-2026-12-31) at
`f2025b796137` intact. The installed Unix clients accept the earlier
seven-operation packages. The new files have the same version and
filenames but different digests. Do not substitute them. Before any
rollback, stop the worker, resolve uncertain effects against independent
counters without replay, check [the previous hashes](#native-semantic-receipts-on-2026-12-31)
and use a fresh authorized session. Keep #210 open for the remaining
device, installed-client and distribution work.
