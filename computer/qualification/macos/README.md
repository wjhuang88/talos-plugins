# macOS Computer qualification

## Isolated semantic actions

The [#210](../../../docs/tasks/computer-actions.md#five-target-action-candidates)
producer supports native arm64 and x86_64, with Intel at
[secondary support](../../../docs/decisions/022-computer-intel-mac.md).
Use a clean native checkout, Rust 1.99.0, Python 3.14 and the macOS SDK
with Swift. Run from the plugin repository root. Use a new output folder.
Keep downloaded CI packages for static checks only.

```sh
target="$(rustc -vV | sed -n 's/^host: //p')"
cargo test --locked --manifest-path computer/Cargo.toml --features macos-actions --all-targets
python3 -B scripts/test_computer_fixture.py "$target" --actions --output target/ax-candidate
path="target/ax-candidate/talos-computer-0.2.0-$target.tbnd"
shasum -a 256 "$path"
talos-plugin-testkit inspect-native --target "$target" "$path"
```

`--actions PID` reports the [seven semantic capabilities](../../actions/semantic.json).
`--session PID` retains the six legacy operations. The helper needs no
environment variable, third-party process, capture or input device. A
trusted caller must choose a single live process, use private pipes,
confirm each operation, supervise deadlines and reconcile uncertainty.
Setup, capabilities, open and close do not query a desktop. At first
inventory the standalone helper starts monitoring console ownership.
The embedded caller must provide its own termination and revocation.

Desktop work needs an unlocked local login, the non-root console owner
and a matching process generation. Use Accessibility for the responsible
identity. The helper checks trust without requesting a prompt. Keep
Screen Recording denied. No image or global input operation is offered.
Only one frontmost standard window is eligible. Direct children must
include a unique eligible target. AX must confirm the parent, role,
enabled state, bounds, application-scoped center hit and support for
pressing a button or setting an ordinary text field. The helper never
requests an editable value or editable title. It excludes specialized
and secure subroles. The host and operator must trust the selected
application's metadata.

For the local interactive suite use a fresh disposable desktop with
only the synthetic application. Confirm its use before running. Run
natively outside CI as the console user. The [driver](../../../scripts/qualify_computer_ax_actions.py)
builds another local pair and runs its own [AppKit target](actions-app.swift).
It accepts neither a helper path nor an external PID.

```sh
python3 -B scripts/qualify_computer_ax_actions.py --isolated-macos-desktop --output target/ax-qualification
```

The [manual AppKit workflow](../../../docs/tasks/computer-actions.md#manual-semantic-qualification)
uses a separate hosted opt-in for synthetic source checks. It requires
the maintainer on protected main and existing AX trust. Keep local
operator and installed-host checks on the controlled device.

For an independent host test compile the target alone. Have a separate
test controller own its private stdin and stdout. Run one fresh instance
per case. The self-check exits before opening a window.

```sh
work=$(mktemp -d)
xcrun swiftc computer/qualification/macos/actions-app.swift -o "$work/actions-app"
"$work/actions-app" --check
shasum -a 256 "$work/actions-app"
"$work/actions-app" --isolated
```

Wait for `READY PID` and verify the actual child identity. Keep the
application in front. Invoke 待办 once, wait for `INVOKED 1`, reobserve
已选择 and replace the sole edit with `目标✓`. Expect `REPLACED 1`.
After stopping the helper, send the line `finish` to the application.
Require `READBACK 1 1 0` and exit zero. For a stale case send `duplicate`
after observation and wait for `CHANGED duplicate` before submitting
the old reference. Expect refusal, `READBACK 0 0 0` and exit zero.
Discard an uncertain receipt and count the effect separately. Never
repeat the request.

AX queries are synchronous and sampled. The 250 ms final check limits
age but cannot prevent changes between queries. A local hit does not
prove global visibility. Keep physical lock, logout, permission changes,
host recovery and interactive receipts separate from passive CI checks.

## macOS window capture qualification

The following standalone probes are outside the 0.2.0 semantic package.
Run them separately only with the corresponding permission decisions.

Use a disposable unlocked macOS desktop. The candidate enumerates visible windows.
Record macOS and Xcode versions, screen recording permission, display scale and
the probe digest with the result. Run first with Screen Recording denied.
The probe checks its own CoreGraphics permission before enumerating windows.
With permission denied, expect exit 77 and the diagnostic
`screen recording permission denied before inventory`. This path exits before
sampling, so the probe prints no pixel-count lines. With permission granted,
expect exit 0 and four lines in order: `target target`, `cover cover`,
`overlap cover`, and `overlap target`. Each reports dimensions and the number
of central RGBA pixels. The probe checks window IDs internally.
Recheck the permission after changing it or relaunching the terminal.

In a clean xcap checkout at `7ed7ef15fdc98a27c3e3a0d52034e592b55f3ae8`,
copy `paired_pixels.rs` to `examples/fixture_pixels.rs` and the adjacent
Windows qualification's `xcap-0.9.11.lock` to `Cargo.lock`.
The probe uses xcap's platform-selected window API. Build the macOS path
with the repository-pinned Rust toolchain:

```sh
cargo +1.99.0 build --locked --example fixture_pixels
swift /absolute/path/to/replay-window.swift "$PWD/target/debug/examples/fixture_pixels"
```

The launcher owns two overlapping AppKit windows and keeps the main run loop
active while the probe matches its PID and per-run titles. It captures each
window in isolation and checks its identity, bounds and stacking order before
sampling the overlapping windows. Each central RGBA region must match its own
baseline and differ from the other window's baseline. The launcher closes both
windows after the probe exits.

The [paired native run](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7578329195)
passed on macOS 26.5.2 arm64 at 2× display scale. The earlier
[absolute RGB check](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7573993702)
failed on captured color values. The paired probe compares captured samples in
the same format. Each phase starts a new probe process. Revocation during an
active capture session requires separate evidence.

### Independent passive permission checks

On macOS 11 or later, compile the [paired preflight](check-access.swift)
as a separate executable. Use a disposable account and keep the
responsible application, launch method and executable fixed.

```sh
swiftc check-access.swift -o check-access
./check-access --check
shasum -a 256 check-access
./check-access --isolated-macos
```

The self-test checks all four combinations without asking the OS for
either permission. The second run checks `AXIsProcessTrusted` and
`CGPreflightScreenCaptureAccess` separately for this probe. Neither
check requests a grant, selects a target or samples pixels. Record
both flags, OS, CPU and digest. A successful run can report two
denials. The hosted checks measure this probe in the runner context.
They cannot establish a grant for a helper installed under another
identity or qualify the actual window operations.

For a device run, record both denied, Accessibility alone, Screen
Recording alone, both allowed and withdrawal separately with the
operator. Relaunch if required by macOS. Keep the AX and paired window
checks below separate. Do not prompt from implicit discovery.

### Passive Accessibility qualification

Compile once with `swiftc check-ax.swift -o check-ax` in this directory. Run
`./check-ax` on a disposable macOS desktop with Accessibility denied, granted,
and then withdrawn for the responsible identity. Record that identity, executable
digest and OS version. Expect exit statuses 77, 0 and 77 respectively, with no
permission prompt in any run. Screen Recording permission is independent.

For semantic text replacement, compile the companion probe with
`swiftc replace-ax.swift -o replace-ax`. Run
`swift replay-ax.swift "$PWD/replace-ax" denied` before granting Accessibility,
repeat with `granted`, and run `denied` again after withdrawal. Keep Screen
Recording denied throughout. The launcher checks both text values inside its
own process after the probe exits. The probe requires exactly one matching
fixture window and one direct text field, verifies its owning window, and
issues one AX value replacement. The native run confirmed denial, grant and
withdrawal, including Unicode replacement with Screen Recording disabled.

### Logout with the driver pipe open

The standalone AX helper requires a non-root user owning `/dev/console`.
It checks ownership during semantic operations and polls every 250 ms while
waiting for input. Missing metadata or a different owner ends the session.
This samples console ownership. It does not identify brief transitions
between samples or distinguish login generations belonging to the same UID.

On a disposable console account, obtain an observation, leave the driver
and its input pipe open, and log out from the Apple menu. Monitor the
original helper PID from another account. Record the console UID transition,
helper exit and whether the driver was still holding the pipe. The helper
must exit without a driver timeout or EOF. A disconnect after dispatch
leaves the effect uncertain; do not retry the write.

## Isolated button images

The opt-in `macos-visual` build requires macOS 15 or later and the matching
native developer tools. It uses the same locked Rust crates as `macos-actions`.
The additional source is the in-tree Objective-C bridge to Apple's
ScreenCaptureKit, CoreGraphics and Foundation. No framework is redistributed.
Use a fresh checkout and Rust 1.99.0. Substitute `x86_64-apple-darwin` on
native Intel. Use different output directories for every profile.

```sh
python3 -B scripts/test_computer_fixture.py aarch64-apple-darwin --visual --output target/mac-buttons
```

That check builds twice and exercises only passive exchanges. To run the
[local driver](../../../scripts/qualify_computer_ax_actions.py) use a new
disposable, unlocked console with existing Accessibility and Screen Recording
access. Do not grant access to a daily login. The command separately approves
local observation of the [new two-button app](visual-app.swift) and its
scripted test gestures only. It never consents to model transfer. The manual
[hosted job](../../../.github/workflows/qualify-computer-visual.yml) requires
protected main, the named maintainer and the explicit fixture approval.
Select `macos` for macOS 15 or `macos-26` for macOS 26. Each dispatch
runs just one OS family on [both native architectures](https://github.com/actions/runner-images/blob/ee7766760ec4dcad9825b79ea11308b97c25c89f/README.md#available-images).
The workflow checks the actual major version before the source build.
Record the compiler, SDK and each local helper and TBND hash independently.
The comparison never changes the deployment minimum, passive builder,
seven-operation handoff or supported actions. A failed run on one system
remains a failure even if another system passes.

```sh
python3 -B scripts/qualify_computer_ax_actions.py --isolated-macos-desktop \
  --approve-local-buttons --output target/tested-mac-buttons
```

With explicit button approval the driver runs a separate
[metadata preflight](../../src/macos/ax/actions/screen/probe.rs) before
the first positive case. This ignored test starts another fresh AppKit
child from the private build directory and checks AX, window selection
and creation of a window filter. It never asks for pixels or input.
Only fixed stage names, a termination category and the fixture's zero
counts can reach the report. The last stage entered can locate an
interruption but cannot qualify a check. Require a single complete
success record and a clean exit. Failure stops the test. The helper has
no diagnostic command.

The test driver requests a separate debug build with
`TALOS_APPKIT_METADATA=test` in a new target directory. Only its test
executable implements the [fixed integer markers](../../src/macos/ax/actions/screen/probe.rs)
for the native display queries, window selection and filter setup.
Release builds reject that setting. Ordinary CI links this extra test
without executing it. A full overlap from another process at a
nonzero layer stops the probe. Its diagnostic can report a standard
level class, a window alpha class, whether the bounds match the display
and the result of one later list excluding desktop elements. No exact
number, name, coordinates or identifier is reported. These samples
cannot identify a system owner or prove visibility. Neither sample
authorizes pixels. The helper uses the original, unfiltered list.

The driver supplies only `--actions PID` and an empty environment. The legacy
entry still has six operations. Without recording permission the optional
profile offers only the semantic operations. A client selecting visuals
must require the [complete twelve operations](../../actions/compatibility.md)
before opening, even for this button exercise. Capability
negotiation starts no window lookup or image stream. The regular
`macos-actions` profile always stays at seven. Never substitute the test
package for the [semantic handoff](../../../docs/tasks/computer-actions.md#unpublished-native-packages-for-talos).

The disposable visual fixture uses the AppKit
[accessory policy](https://developer.apple.com/documentation/appkit/nsapplication/activationpolicy-swift.enum/accessory)
before creating its window. This avoids registering a new Dock item
during each short test. Reject a failed policy change. The window
must still be active, key, main and at normal level when the fixture
reports readiness. The helper checks foreground AX ownership and
every preceding intersection independently. No application can
authorize capture by reporting its own visibility.

The fixture opens that window after AppKit
[finishes launching](https://developer.apple.com/documentation/appkit/nsapplication/didfinishlaunchingnotification).
Its first qualifying sample and five further samples at least 100 ms
apart must agree on the window number, integral frame, scale and button
focus. Startup has a five-second deadline. A change after the first
sample stops the test. The app checks only its own state.
[AppKit visibility](https://developer.apple.com/documentation/appkit/nswindow/occlusionstate-swift.struct/visible)
can indicate partial visibility. It cannot certify an unobstructed
window. Keep the separate helper checks and stop on any refusal.

The passive [native test](screen-test.m) feeds two asymmetric rows of
synthetic BGRA through the same bitmap conversion. It checks channel
and row order, source padding, transparent pixels, exact dimensions
and output boundaries. It does not exercise ScreenCaptureKit or AX.

Require one foreground standard window on one non-mirrored display. Match
integral AX points with one visible opaque layer-zero window owned by the
selected process. Reject overlaps in front and unknown roles. The
button fixture has no eligible editor or scrollbar. The extended
fixture below qualifies each separately.
Require one or more distinct standard AX buttons. A leaf must have no
[children](https://developer.apple.com/documentation/applicationservices/kaxchildrenattribute)
and no [visible children](https://developer.apple.com/documentation/applicationservices/kaxvisiblechildrenattribute).
For each list allow an empty array, an unsupported attribute or an
[explicit absence of a value](https://developer.apple.com/documentation/applicationservices/1462085-axuielementcopyattributevalue).
Refuse a wrong type, a nonempty list or a failed message. Repeat the
leaf check on the selected button before pressing. The desktop-independent
filter selects that exact window without child windows, shadows or cursor.
Recheck authorization immediately before the single capture. At 1× or 2×
the image uses the original window extent. Only opaque button interiors,
inset by four points, are copied into an otherwise black RGB PNG. Refuse
uniform interiors and any image whose stored DEFLATE blocks exceed 2 MiB.
No frames go to disk. Each approved point must hit the same retained button
and invokes its AXPress once. No events are posted to the desktop.

The [test cases](../../../scripts/qualify_computer_buttons.py) check denied
capture, secure and covered windows, two asymmetric markers, zero pixels
outside the approved mask, margins, a single click, replay, focus, layout
and ownership of references, disabled or renamed controls, a scroll on
a button instead of a scrollbar and a discarded receipt. Only independent application counters can
resolve the last case. Keep the guard count at zero. A provider can repaint
between samples without changing its AX identity or label. Use only a
qualified application with a faithful AX tree. Do not infer atomic checks,
support for arbitrary surfaces, real permission transitions or installed
host acceptance from this exercise.

## Complete local actions

Use the same clean native checkout, permissions and isolated console
as for [button images](#isolated-button-images). Confirm event-post
access separately. A refusal or an intervening layer ends the attempt.
Do not change the filter, ignore the covering window or grant consent
on the operator's behalf. Never run this command in CI or on a normal
desktop. Only run it after approval of both local test applications,
their synthetic images, text changes and process-directed gestures.

```sh
python3 -B scripts/qualify_computer_ax_actions.py --isolated-macos-desktop \
  --approve-local-buttons --approve-local-actions --output target/tested-mac-full
```

Record the 18 original button cases, including the metadata and filter
preflight before the first positive capture, separately from the 14
[additional cases](../../../scripts/qualify_computer_appkit.py). The
same local helper must complete the first suite before starting the
[second AppKit application](full-app.m). Native CI only compiles this
second fixture and runs its `--check` self-test without starting AppKit.

* Use `sample` to follow [visual.json](../../actions/visual.json)
  independently of the extended `all` case. Check four masked observations,
  a vertical scrollbar moving from 5 to 6, one button activation,
  a right key pair to the registered responder and `L中文✓R` at caret 4.
  Focus changes inside the fixture precede a new observation. Require
  each cumulative application check and the final independent readback.
* Activate `Open` once via AX and once at the observed pixel. Expect
  two invocations and no neighbor events. Move the numeric scrollbar
  from 5 to 7 with one request. Reject wrong axes or a changed range.
  The bar exposes `AXValueIncrement` through the public AppKit attribute
  interface. Compare Chromium's [AX attribute implementation](https://github.com/chromium/chromium/blob/52eed0718d0e7b89ef1bf39ef342c52e0e6779a3/ui/accessibility/platform/ax_platform_node_cocoa.mm#L1948-L2002).
* Confirm each of the eight unmodified key pairs with the focused
  [opted-in button](../../integrations/appkit/README.md). Verify both
  event counters, order and target. Reject a plain button or loss of
  focus. A wrong key receipt or an ignored release is indeterminate.
* Replace the literal using the semantic edit. In another session insert
  `中文🦀` into `LR` at the sole collapsed range. Check the new count and
  caret in UTF-16 units and the exact value independently in the app.
  Refuse a selected range, moved caret, masked pixel and stale observation.
  Never read the editor contents from the helper.
* Check that ignored scrolls terminate, and reconcile a discarded key
  reply by the application counters alone. Never repeat the input.

This run does not exercise a Talos installation, model, real permission
withdrawal or login transitions. Keep a separate record for each CPU
and OS. Intel remains a [secondary target](../../../docs/decisions/022-computer-intel-mac.md).
