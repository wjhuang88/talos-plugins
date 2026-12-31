# Computer helper

For current development see the [unified native action interface](actions/compatibility.md)
and the [five-target candidate](../docs/tasks/computer-actions.md#one-visual-interface).
Windows, macOS, X11 and the dedicated Wayland configuration require one
ordered twelve-operation offer. Run only locally built helpers on a
separate, explicitly authorized test desktop. Keep the published files
and older client selections separate.

The [Windows x64 0.2.0 developer preview](../docs/releases/computer-0.2.0-windows.md)
adds an opt-in action profile. Use the public download for static checks.
The I436 TUI and SDK require a [trusted local build](actions/README.md#build-and-check-without-accessing-a-desktop).
Existing 0.1.0 downloads and the six-operation session remain unchanged.
See the [platform matrix](../docs/tasks/computer-actions.md#c8-platform-preflight),
[Wayland source and input checks](qualification/linux/portal.md) and
[macOS permission checks](qualification/macos/README.md#independent-passive-permission-checks)
before selecting a device test.

This standalone Rust workspace exercises the v1 window inventory and focus contracts against
a deterministic in-process desktop. It requires no display server or desktop
permission. Run these commands from this directory or an exported copy.

```sh
cargo build --locked
cargo test --locked --no-default-features
cargo run --locked --quiet < v1/request.json
```

The fixture recognizes session UUID 1 and window UUID 2 (in full UUID form).
The sample prints `{"completed":{}}`. An unknown window prints `"stale_target"`.
Malformed input exits unsuccessfully before dispatch.

The [Computer workflow](../.github/workflows/computer.yml) repeats this check on Linux, Windows and macOS. Run the commands below on the corresponding platform from this directory. They check the adapters and probes without interacting with a live desktop. The device qualification tools are for developers only.

| Platform | Commands |
|---|---|
| Linux | `cargo test --locked --features x11,atspi --all-targets` and `cargo check --locked --features x11,atspi --all-targets` |
| Windows MSVC | `cargo check --locked --features windows-uia --all-targets` and `cargo check --locked --manifest-path qualification/windows/uia/Cargo.toml --all-targets` |
| macOS | `cargo check --locked --features macos-ax --all-targets` and compile each [Swift probe](qualification/macos/README.md) with `swiftc` |

## Request the Linux preview in chat

Use [Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5) or a source build containing [e3a2384b](https://github.com/wjhuang88/talos/commit/e3a2384b7cf68796823d6f4ef83690efbea39b3d). The earlier v0.12.0-preview.4 predates this feature. Start with a disposable, same-user AT-SPI application. The helper can replace the entire value of an editable control.

1. Run `talos diagnostics computer` with the CLI you intend to use. For the [musl preview](../docs/releases/computer-0.1.0-linux-musl.md#qualified-packages), check for `x86_64-unknown-linux-musl` or `aarch64-unknown-linux-musl` and the AT-SPI download option. A local GNU build on the same CPU selects a different ABI.
2. Run `talos --tui` and enter `/computer enable` without arguments. Before approving the first download, compare the URL, size and whole-file SHA-256 with the [release record](../docs/releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24). Talos fetches one matching file. It rechecks the private copy in `~/.talos/computer/` on each use and can reuse it offline. A failed check stops setup.
3. Verify the application path and PID in the picker. Confirm the selection, then review each operation separately. Downloading the file does not start the helper. Use `/computer disable` to stop. If a write loses its receipt, follow the [recovery steps](https://github.com/wjhuang88/talos/blob/e3a2384b7cf68796823d6f4ef83690efbea39b3d/docs/reference/COMPUTER.md#recover-after-interruption) before taking further action.

For a trusted local build, enter `/computer enable SHA256 /absolute/file.tbnd` with the digest of that file. This [local selection](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/reference/COMPUTER.md#use-computer-in-chat) bypasses the download cache. Use a [Windows x64 developer preview](#use-the-windows-preview-in-chat) or the [macOS developer preview](#use-the-macos-preview-in-chat).

## Use a local Linux session

Use the [published Linux musl files and verification steps](../docs/releases/computer-0.1.0-linux-musl.md#public-verification-on-2026-12-24) or build from reviewed source as described below. With the published file, substitute its absolute path for `session.tbnd` and use the SHA-256 of that exact archive.

The reusable backend and the supervised session use the same AT-SPI implementation. Select one trusted application PID. The supported operations are capabilities, open, window inventory, semantic observation, literal value replacement and close. The backend reports opaque identifiers. It does not read text, take screenshots, request focus, use the clipboard or inject global input. The OS session bus must be available over a local Unix socket. The application must expose a unique live AT-SPI owner and an identifiable editable control.

For an isolated **Linux musl x86_64 or aarch64** build use Rust 1.99.0 at the plugin repository root. Use a clean checkout, a new output file in a trusted directory and the matching Talos build. The optional build check uses Python 3.14. It remaps build paths, compares the locked runtime dependency list with the [notices](../package/COMPUTER-LINUX-NOTICES.txt) and verifies a temporary TBND against the helper and assets. It prints the helper and archive digests. Neither Talos nor the helper runs Python.

```sh
target="$(uname -m)-unknown-linux-musl"
rustup target add "$target"
python3 -B scripts/test_computer_fixture.py "$target" --session
helper="$PWD/computer/target/$target/release/talos-computer-helper"
cargo run --locked -p talos-plugin-package -- computer "$target" "$helper" "$PWD/session.tbnd"
talos bundle inspect-native --target "$target" "$PWD/session.tbnd"
```

For a Rust-only build, replace the Python step with `cargo build --locked --manifest-path computer/Cargo.toml --target-dir computer/target --release --no-default-features --features atspi --target "$target"`. Verify the dependency inventory and exact digests independently. Paths and digests may differ. Package immediately after building. The simulator build uses the same output name.

The Linux session packager requires a matching 64-bit CPU and a static executable. It accepts static PIE with relocation metadata and rejects an ELF interpreter or a shared library dependency, including a typical GNU build on the same CPU. A static header alone cannot identify the linked libc or enabled features. Verify the exact musl target, features and helper digest against your build record. Talos and the Kit check the executable and target independently. Do not substitute downloaded or simulated bytes.

Compare the inspection report against the trusted build, including the full-file SHA-256. Only use your own reviewed native package. A digest cannot establish publisher identity. The supervised CLI requires the [Talos #1192 implementation](https://github.com/wjhuang88/talos/issues/1192). The released v0.12.0-preview.4 lacks this command. Use an interactive terminal with the independently checked digest and known application PID.

```sh
talos computer session --bundle "$PWD/session.tbnd" --sha256 "$digest" --pid "$pid"
```

Check the file and PID, then approve each request separately. Use `open`, `windows` and `observe 1` to identify targets. Enter `set 1 "Hello"` only for an independently identified first control. This replaces its entire value. Use `close` to end. An interrupted write may already have succeeded. Verify helper exit and inspect the application independently before `talos computer recover`. Start a new session and observe again. Never retry automatically. See the [host guide](https://github.com/wjhuang88/talos/blob/main/docs/reference/COMPUTER.md).

Use a Talos CLI compiled for the same musl triple. In a compatible Talos source checkout, install musl-tools and pkg-config and run `cargo install --locked --target "$target" --path crates/talos-cli --root /your/private/prefix --bin talos` with the matching C compiler. Run `/your/private/prefix/bin/talos diagnostics computer` to confirm the target before use.

### Embed the backend in Rust

Link the `talos-computer-helper` crate with feature `atspi` on Linux from a trusted checkout. On a dedicated native thread, create `talos_computer_helper::ComputerSession::new(pid)`. Pass each independently approved original v1 byte slice, a finite `std::time::Instant` deadline and a shared `&AtomicBool` cancellation flag to `execute`. Parse the returned JSON string as a success object or a typed failure. Treat an error after possible dispatch as uncertain. Discard the session on interruption, loss of identity, uncertainty or close. The [qualification caller](qualification/linux/atspi/session.rs) shows the request sequence for one controlled application.

The embedding application owns user consent, stable process selection, one-at-a-time dispatch, cancellation, durable pending state, independent readback and recovery. In-process code shares the caller's privileges and failure domain. Use the supervised helper when termination must be enforceable. The host starts it with `--session PID` on private framed pipes. Never expose this mode to a model or a shell as a permission shortcut.

### Qualify a disposable desktop

Use an isolated Arch Linux development environment with the standard `/usr/lib` layout, user namespaces, Bubblewrap, Xvfb, D-Bus tools including `dbus-monitor` and `gdbus`, GTK 4, AT-SPI and Python with PyGObject. From the repository root, use your own reviewed host, archive and trusted digest. Set `XVFB` if Xvfb is outside `/usr/bin`.

```sh
cargo build --locked --manifest-path computer/Cargo.toml --features atspi \
  --target-dir computer/target --example qualify_session
bash computer/qualification/linux/atspi/verify-session.sh \
  "$talos" "$PWD/session.tbnd" "$digest" "$PWD/computer/target/debug/examples/qualify_session"
```

The runner uses a private display, bus and home, with only loopback for the provider fixture. Never run the inner Python driver directly. Expect seven passing groups. An independent GTK readback and a method-call counter verify the target and exactly five writes, including the single interrupted write. The runner stops its own fixture and kills its selected child to lose a reply. Rejection, stale targets, cancellation and recovery must add no writes. No live desktop permission or provider credential is required.

### Qualify the two Linux release targets

The [manual workflow](../.github/workflows/qualify-computer-musl.yml) runs only for the maintainer on protected main. It builds the CLI and Test Kit from the same pinned Talos revision as each other. Each native runner builds its own static helper, compares the complete CLI and Kit inspection reports, tests fresh installation by direct file, withdrawal and restoration, then runs the seven groups in a non-root Debian container with no external network. Only the CLI, package and Rust test caller are mounted read-only. The evidence artifact contains the tested TBND and a JSON receipt. Passing the software checks alone does not authorize publication.

To reproduce from a clean checkout with Python 3.14, follow the workflow's platform pins and build steps. Use the system Python with PyYAML to run `python3 -B scripts/check_computer_targets.py /path/to/talos/.github/workflows` from the plugin root. The same check in Computer CI compares CLI archive names and Test Kit targets on Talos main with both Computer matrices and the native notice inventory. Select the matching container image digest in `BASE` and the host revision in `TALOS_SOURCE`. Use `--runtime podman` for a locally built Podman image. Use only trusted locally built files.

## Use the macOS preview in chat

Choose the [macOS 0.1.0 developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-macos)
for the exact target in `talos diagnostics computer`. Under emulation, the CLI
can use a different architecture from the physical Mac. Use
[Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5)
or a source build with the
[host lifetime fix](https://github.com/wjhuang88/talos/pull/1507).

1. Follow the [download and verification steps](../docs/releases/computer-0.1.0-macos.md#download-and-verify)
   in a fresh private directory. Keep the verified TBND at a stable local path.
2. Run `talos --tui` on the unlocked local console. Enter
   `/computer enable SHA256 /absolute/path/to/file.tbnd`. Replace `SHA256` with the
   full digest of the TBND and give the absolute path literally, without quotes.
   The short download command applies to Linux only.
3. Start with an isolated application. Confirm its executable and PID and
   review Accessibility access for the responsible process. Screen Recording
   is unnecessary. Approve each operation separately. A replacement overwrites
   the whole value of the selected text control.
4. Use `/computer disable` to stop. If a write has no receipt, never repeat it.
   Check the actual application and helper exit before following the
   [recovery procedure](https://github.com/wjhuang88/talos/blob/e72782b262e76fd45e823abd6fe7a50a035d50dc/docs/reference/COMPUTER.md#recover-after-interruption).

The [Apple Silicon evidence](../docs/releases/computer-0.1.0-macos.md#scope-of-approval)
spans several development builds. [Intel Mac has secondary support](#intel-mac-secondary-support).
No operator has verified interactive AX behavior on Intel.

## Use the Windows preview in chat

For 0.2.0 actions, follow the [I436 procedure](../docs/releases/computer-0.2.0-windows.md#isolated-execution-and-rollback).
Verify the local build and select it with `/computer actions SHA256 PATH`.
The steps below apply only to the original 0.1.0 session.

Use [Talos v0.12.0-preview.5](https://github.com/wjhuang88/talos/releases/tag/v0.12.0-preview.5)
and the [Windows x64 developer preview](https://github.com/wjhuang88/talos-plugins/releases/tag/bundle-talos-computer-v0.1.0-windows).
Start with a disposable application in the same unlocked local session.
Use an ordinary account and the same integrity level for Talos and the
application. Do not elevate either process.

1. Check for `x86_64-pc-windows-msvc` in `talos diagnostics computer`.
   Follow the [PowerShell download and verification steps](../docs/releases/computer-0.1.0-windows.md#download-and-verify).
   Keep the TBND on a fixed local drive. Use a private profile without junctions
   or reparse points.
2. In that PowerShell session, print `"/computer enable $sha $bundle"`.
   Start `talos --tui` and enter the printed command. Use the full TBND digest
   and the literal absolute path, without quotes even if it contains spaces.
3. Confirm the selected executable and PID. Review each request separately.
   Replacing text overwrites the entire field. Stop with `/computer disable`.
   If a write has no receipt, inspect the application and confirm helper exit
   before [manual recovery](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/docs/reference/COMPUTER.md#recover-after-interruption).
   Never repeat an uncertain write.

The [Windows Sandbox tests](../docs/releases/computer-0.1.0-windows.md#windows-source-acceptance)
cover the WinForms source fix. The published package passed installed-host
checks without desktop operations. Manual authorization and recovery remain
unverified.

## Windows and macOS candidates

The following table builds the legacy 0.1.0 session. For the Windows
0.2.0 profile use the [actions build](actions/README.md#build-and-check-without-accessing-a-desktop).

Use a clean checkout and a matching native runner with Rust 1.99.0 and Python 3.14. Run one command from the repository root with a new output directory. The runner selects the indicated feature automatically. The script builds with locked dependencies, checks the notice inventory, exercises a live non-graphical parent PID and packages the exact tested bytes.

| Runner | Feature | Build and no-device check |
|---|---|---|
| Windows x64 MSVC | `windows-uia` | `python -B scripts/test_computer_fixture.py x86_64-pc-windows-msvc --session --output target/computer-session` |
| Apple Silicon | `macos-ax` | `python3 -B scripts/test_computer_fixture.py aarch64-apple-darwin --session --output target/computer-session` |
| Intel Mac | `macos-ax` | `python3 -B scripts/test_computer_fixture.py x86_64-apple-darwin --session --output target/computer-session` |

On Windows the session build uses the MSVC linker option `/Brepro`. On Windows
and both Mac targets, `--output` compiles again in an empty Cargo target
directory and repackages the second executable. The executables and complete
TBND files must match byte for byte before export. A different toolchain or
SDK can change the result.

The directory contains `talos-computer-0.1.0-TARGET.tbnd` and `TARGET.json`. Compare the SHA-256 of the full TBND and the helper with the separate build log. Use only the digest of the actual reviewed file. Run `talos-plugin-testkit inspect-native --target TARGET PATH.tbnd` and `talos bundle inspect-native --target TARGET PATH.tbnd`. Expect schema 4, plugin and component `talos-computer` 0.1.0, capability `computer` 1.0.0, ABI 1 and entry `plugins/talos-computer/helper` with `.exe` on Windows. The temporary Actions artifacts are untrusted data for static checks. Do not launch a downloaded artifact or confuse it with a public release.

Use [the Rust session API](#embed-the-backend-in-rust) with the matching feature. On macOS migrate callers of the earlier AX element functions to `ComputerSession`. The framed helper takes only `--session PID` over dedicated stdin and stdout pipes. Preserve system environment variables on Windows. No special helper variables or device grants are needed for hello, capabilities, open, close and stop. No window or accessibility query occurs during this exchange. The first approved window inventory checks platform authorization. A stale target ends the session. A failed write after dispatch may already have taken effect.

### Intel Mac secondary support

The [macOS developer preview](../docs/releases/computer-0.1.0-macos.md#public-verification-on-2026-12-25)
includes Apple Silicon and Intel Mac together.
Intel Mac retains a native binary with **secondary support**. The hosted checks
exercise the installed CLI and TUI without accessing the desktop. Interactive
AX behavior on Intel is unverified. See [decision 022](../docs/decisions/022-computer-intel-mac.md).

On Apple Silicon, check the Intel build from the repository root with Rust
1.99.0, the macOS SDK and Python 3.14. This checks the locked helper, notices,
Mach-O architecture and TBND contents. It discards the temporary package and
never runs the Intel helper or produces a session receipt.

```sh
rustup target add x86_64-apple-darwin
python3 -B scripts/test_computer_fixture.py x86_64-apple-darwin --build-only
```

### Check a current build with the installed host

The maintainer can dispatch [the Windows and macOS qualification](../.github/workflows/qualify-computer-desktop.yml) from protected main. Each fresh GitHub-hosted runner installs the locked Talos CLI and Kit from the [v0.12.0-preview.5 source](https://github.com/wjhuang88/talos/commit/bcc02b95948378e70d42a3c512ff9da275591ad7). The [host-owned driver](https://github.com/wjhuang88/talos/blob/bcc02b95948378e70d42a3c512ff9da275591ad7/scripts/accept_computer_host.py) builds the plugin from the selected main commit. It checks the actual TBND digest, a declined operation, capabilities, open, close, stop, loss of the selected process and the TUI picker. The Windows test terminal uses a pinned CI-only `pywinpty` wheel. Both inspectors must agree with the build record.

Compare the run log with the three files in each temporary artifact. The original JSON describes the local build before host acceptance. The separate `installed-host.json` binds the passed checks to both commits, the CLI, Kit and exact TBND. It records the native OS, CPU, runner image version when supplied, debug host build and release helper build. Both records must have `device: false`. The driver has no window, control or write step. Keep the files for static inspection only. No workflow here can authorize a release.

On Windows the job selects the default x64 MSVC toolset with Windows SDK
`10.0.26100.0` for the producer. Compare the `windows_inputs` record with the
local toolset and SDK, the SHA-256 of `link.exe`, `msvcrt.lib`, `kernel32.lib`
and `ucrt.lib`, then check both output digests. These files identify a subset
of the link inputs. The [Windows build comparison](../docs/tasks/computer-extraction.md#windows-build-comparison-on-2026-12-25)
distinguishes the original UIA evidence from the current hosted build.

The manual job uses `macos-26` on Apple Silicon and `macos-15-intel` on Intel.
To match the [Apple Silicon device package](../docs/tasks/computer-extraction.md#apple-silicon-package-reproduction),
set `DEVELOPER_DIR=/Library/Developer/CommandLineTools` in the build environment
and check `xcrun --sdk macosx --show-sdk-version` for 26.5. Verify both digests
even on a matching SDK. Routine CI still uses macOS 15 for compatibility.

On all three targets the job also copies the local build into a temporary
directory and runs the installed CLI. Windows keeps the same disposable
account and checks its journal. Each Mac uses a temporary home.
After shutdown the job removes the copy and
requires the specific package rejection from a new session. It restores the
same bytes to the same path, opens and closes another CLI session, then
enables and disables the TUI selection. Check `local_file` in the installed-host
record and `macos_sdk` on Macs. This tests local package withdrawal.
Desktop permission revocation requires a separate operator session.

### Compare both Mac packages before release

Use the two original producer export directories. Each holds one TBND and its
target JSON. Supply the full reviewed source commit and independent whole-file
SHA-256 for each. Set `TALOS` and `KIT` to the executable paths of locally
installed inspectors from the same trusted Talos revision. Relative paths
resolve from the working directory. Run from the repository root with Python 3.14.

```sh
python3 -B scripts/check_computer_macos.py \
  --apple-silicon "$ARM_DIRECTORY" "$ARM_SOURCE" "$ARM_SHA256" \
  --intel "$INTEL_DIRECTORY" "$INTEL_SOURCE" "$INTEL_SHA256" \
  --cli "$TALOS" --kit "$KIT"
```

The comparison is static. Verify the original build logs and the corresponding
host and device records separately. A hosted ARM64 build can differ from the
one used on the operator's Mac. Keep the original file and its own digest.
Only claim that an observation covers a particular artifact if the helper and
full TBND digests match. For functional coverage, compare the relevant source
and configuration under [decision 024](../docs/decisions/024-computer-source-acceptance.md).
Keep the new build receipt separate from the device record.

### Interactive acceptance

The [Windows source record](../docs/releases/computer-0.1.0-windows.md#windows-source-acceptance)
covers the WinForms repair. Manual approvals and recovery in an installed
CLI and TUI remain open. For the macOS 0.1.0 preview the
maintainer accepted the [recorded Apple Silicon observations and limitations](../docs/releases/computer-0.1.0-macos.md#scope-of-approval).
Full AX coverage on one unmodified installed host remains outstanding.
An Intel Mac operator can contribute results when a device becomes available.

Build the [disposable WinForms or AppKit target](qualification/semantic/session.md) and use the matching installed host. The application verifies the effect separately. The hosted self-test runs only the in-memory readback rules.

On a clean Windows x64 image, check that the installed MSVC host and Kit start with `--version` before requesting access. If the runtime is missing (for example, loader status `0xc0000135` with a missing `VCRUNTIME140.dll`), install the matching [Microsoft Visual C++ x64 Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist) from Microsoft in the disposable image. Check its signature first.

Some modern WinForms providers return zero for the UIA process ID. The helper can resolve visible forms of the selected process through verified native handles. For a missing ID it requires a WinForms HWND, matching OS ownership and UIA identity. An edit must also belong to the same thread and native parent. Conflicting IDs and unverified handles remain ineligible. See [decision 023](../docs/decisions/023-winforms-window-identity.md) and the [two-window replay](qualification/windows/uia/README.md).

Use a disposable unlocked desktop, one controlled application with independently observed text fields, a trusted local package and a compatible installed [Talos host](https://github.com/wjhuang88/talos/issues/1492). Verify exact package and application identity before granting each operation. Keep keyboard injection and capture disabled. Check the selected control independently before each literal replacement. Record the package, helper and host digests, OS, CPU, session and DPI or scale. Preserve the application counter and an unrelated sentinel. Require exactly one observed change, refusal on stale references, control movement, replacement or process exit, and zero changes on denial and cancellation. Drop a write reply, verify blocked restart, inspect the independent value and reconcile without replay. Verify process cleanup and host recovery separately.

- Windows requires the same active nonzero session, user, default input desktop and integrity level with UIAccess disabled. For each desktop operation, `ComputerSession` and `--session` require an explicit [unlocked session flag](https://learn.microsoft.com/en-us/windows/win32/api/wtsapi32/ns-wtsapi32-wtsinfoex_level1_w). A locked or unknown state stops access. Check refusal across integrity levels and during lock separately on a disposable desktop. Preserve the [UIA fixture controls](qualification/windows/uia/README.md) and [standalone logoff result](../docs/tasks/computer-extraction.md#standalone-windows-logoff-on-2026-12-25). Managed logoff and session changes remain unverified.
- macOS requires the same non-root console user and passive Accessibility authorization for the responsible process. Keep Screen Recording denied. Record the launcher, denial before approval, withdrawal after observation and [logout with a blocked pipe](qualification/macos/README.md#logout-with-the-driver-pipe-open). The helper checks the CoreGraphics session for login and console ownership and rejects a reported screen lock. The extra lock key can be absent. Confirm host supervision.

These checks require separate operator and installed-host receipts. The older line-based qualification driver only exercises a private fixture. Never supply fixture titles or window handles to the framed helper.

## Review native dependencies

Run from the repository root with Python 3.11 or newer and the pinned Rust toolchain. Cargo may download locked sources. No desktop or target SDK is required.

```sh
python3 -B scripts/test_computer_notices.py
python3 -B scripts/check_computer_notices.py
```

The [inventory](../package/COMPUTER-NATIVE-INVENTORY.tsv) covers normal dependencies excluding procedural macros for Linux musl on x86_64 and aarch64 (atspi), Windows MSVC x86_64 (windows-uia) and both Intel and Apple Silicon macOS (macos-ax). Each row records the Cargo.lock archive checksum, declared license, SHA-256 of each root LICENSE, LICENCE, COPYING or NOTICE file (including suffixes), and target membership. For crates without root files, `reviewed/` identifies a [preserved notice](../package/computer-notices/) tied to the exact crate version and source revision. The check reads the extracted sources selected by Cargo. It does not inspect linked binaries or decide whether the notices are legally sufficient.

CI runs `python3 -B scripts/check_computer_notices.py --strict` to reject drift, missing declarations and unresolved notices. It compares the packaged Windows and macOS texts to the reviewed sources. Use `--print-notices windows-uia` or `--print-notices macos-ax` for a fresh comparison. See the [review history](../docs/tasks/computer-extraction.md#native-notice-source-review). For an intentional change, redirect `--print-inventory` to a temporary file and review the diff and original license texts before updating the baseline. Retain the packaged notice checks separately.

## Package the fixture

Use a clean plugin repository for this step. The helper itself still builds independently. Match the runner OS and CPU to the selected target. For Linux musl use a GNU host on the same CPU and run `rustup target add "$target"` in the repository root first. Linux downloads of Talos v0.12.0-preview.2 require musl. The [Computer workflow](../.github/workflows/computer.yml) checks these builds.

| Runner | Target | Helper name |
|---|---|---|
| Linux x86_64 GNU | `x86_64-unknown-linux-musl` | `talos-computer-helper` |
| Linux ARM64 GNU | `aarch64-unknown-linux-musl` | `talos-computer-helper` |
| Windows x86_64 MSVC | `x86_64-pc-windows-msvc` | `talos-computer-helper.exe` |
| macOS ARM64 | `aarch64-apple-darwin` | `talos-computer-helper` |
| macOS Intel | `x86_64-apple-darwin` | `talos-computer-helper` |

For example, in Bash on macOS ARM64 run the local build and confirm it prints `{"completed":{}}`.

```sh
target=aarch64-apple-darwin
cargo build --manifest-path computer/Cargo.toml --locked --release --no-default-features --target "$target"
helper="computer/target/$target/release/talos-computer-helper"
"$helper" < computer/v1/request.json
cargo run --locked -p talos-plugin-package -- computer-fixture "$target" "$helper" fixture.tbnd
talos bundle inspect-native --target "$target" fixture.tbnd
talos-plugin-testkit inspect-native --target "$target" fixture.tbnd
```

Use a new output name. The packager treats its input as data. The two inspection commands require independently verified builds supporting [ADR-136](https://github.com/wjhuang88/talos/blob/8a523ac37c43bce7b44f83b414efb01f2f4ce2f7/docs/decisions/136-native-tbnd-inspection.md). For a CI download, compare the outer artifact digest with the CI record, then compare the same `.tbnd` file against the job's `Checked archive` and `Checked fixture` sizes and SHA-256 values. Both commands must report the same target, unsigned test identity, component, [project license](../LICENSE) and [fixture notices](../package/COMPUTER-FIXTURE-NOTICES.txt). A different target must fail. Leave downloaded bytes inert.

To repeat the [CI check](../scripts/test_computer_fixture.py) in a fresh checkout with Python 3.14, run `python3 -B scripts/test_computer_fixture.py "$target"` from the root. It remaps build paths, runs the local fixture, compares two packages, decodes the archive independently and checks the dependency inventory. Python is only for build verification. This unsigned test file cannot authorize installation, prove device access or exercise a native backend. See [remaining work](../docs/tasks/computer-extraction.md#fixture-packaging).

## Record Computer replies

From the root of a trusted, clean checkout, choose a [matching target](#package-the-fixture). Use Python 3.14 for build verification and a new directory under a private, stable local parent. The following Linux x86_64 example runs a locally compiled simulator twice with device features off. It saves the recordings separately from packaging.

```sh
python3 -B scripts/test_computer_fixture.py x86_64-unknown-linux-musl --recordings examples-local
```

Check the files with the [verified v0.12.0-preview.5 Kit](../docs/tasks/computer-extraction.md#talos-v0120-preview5-on-2026-12-25) or a separately [verified candidate Kit](../docs/language-ci.md#check-a-protocol-candidate-offline) that supports [recorded messages](https://github.com/wjhuang88/talos/blob/4b02f1c30ac539d966f4655cb0101b28300cb747/docs/reference/HELPER-PROTOCOL.md). The pinned v0.12.0-preview.2 predates this command. With the chosen Kit on your path, run each command separately.

```sh
talos-plugin-testkit check-protocol --capability test.computer examples-local/complete.bin
talos-plugin-testkit check-protocol --capability test.computer examples-local/missing.bin
talos-plugin-testkit check-protocol --capability test.computer examples-local/late.bin
```

The first command prints `offline-only protocol=1.0 requests=2 results=1 errors=1`. The second request uses a stale window ID and the simulator returns `"stale_target"`. The other two commands must exit with failure and report `helper reply indeterminate`. The second reply is absent in one file and arrives after cancellation in the other. Do not replay a request based on these examples.

For comparison with a matching Talos build, replace `talos-plugin-testkit` with `talos bundle`. Each CI runner checks the exact v1 replies and all three recording digests before packaging. The synthetic frames describe two independent simulator calls. They cannot prove a live session, a timeout interval or a device effect.

## Sign a test repository

Choose a single successful attempt of the [Computer workflow](../.github/workflows/computer.yml) and verify its commit, runner targets, test results and artifact digests. Each runner executes its own local build and reports the tested helper and archive. The signing job reads the records through job outputs separately from the five unsigned artifacts. It runs the verified public Test Kit to inspect the packages and never runs downloaded helpers. The public `computer-signed-rehearsal` artifact and unsigned inputs are retained for seven days.

To repeat the signing step locally, check out that source with Rust 1.99.0 and the locked dependencies cached. Work in a private directory at the repository root with no concurrent writers. Set `source_sha` to the full lowercase commit SHA and `run_id` and `attempt` to the workflow's decimal run ID and attempt number. Copy the text **after** `Fixture record ` from the five native job logs into `fixture-record.txt`. Follow the [target table](#package-the-fixture) from top to bottom, one ASCII line per target with a final LF. Each line has these fields separated by single spaces.

```text
SOURCE RUN_ID ATTEMPT TARGET HELPER_SHA256 HELPER_BYTES ARCHIVE_SHA256 ARCHIVE_BYTES
```

Put only the five original downloads in `fixture-inputs/computer-fixture-TARGET/talos-computer-fixture-0.1.0-TARGET.tbnd` using the exact triples above. Use regular files and real directories. Keep the build record independent. A local record supplied by the package author alone cannot prove a native test.

```sh
cargo run --offline --locked -p talos-plugin-package -- sign-computer-fixtures \
  "$source_sha" "$run_id" "$attempt" fixture-record.txt fixture-inputs signed
```

Verify the printed public root SHA-256 separately from the files. The command checks each helper digest and re-encodes the entire unsigned package with the reviewed assets. The upgrade changes only the version to 0.1.1. Expect `signed/metadata/{1.root.json,1.targets.json,1.snapshot.json,timestamp.json}` and ten files in `signed/targets` named `SHA256.talos-computer-fixture-VERSION-TARGET.tbnd`. Four fresh Ed25519 keys sign the public metadata and stay in memory. Each run creates a different root and seven-day expiry. Compare the targets across runs. Do not compare the metadata bytes across runs.

Before upload the Linux x86_64 signing job checks all ten targets against the runner records using the [published Kit](../.github/testkit-release.json). To repeat this static check on Linux x86_64, run `python3 -B scripts/verify_published_kit.py --computer fixture-record.txt signed` from the repository root. It downloads the pinned Kit and compares the source tag, JSON and executable before inspecting either version. Older runs with a different target set require their original signing command at the recorded commit.

On mismatch, expiry or mixed attempts, discard the test set, repeat all five builds together if needed and use a fresh output directory. Never replace an existing repository. Use the two static checks above on all ten files. The [host procedure](https://github.com/wjhuang88/talos/blob/7b5bf2e8af9a7cc5ff2ad7f1341f56cbb1f0f1ed/docs/reference/OFFLINE-BUNDLES.md) covers verification, platform selection and rollback in an isolated test store. The repository grants no production or desktop authority.

## Check the host SDK separately

After the default build, pass the absolute path of `target/debug/talos-computer-helper` (with `.exe` on Windows) to the [SDK example](https://github.com/wjhuang88/talos/blob/83223fceeb02e70bb338ec3d0901547ad38af40f/crates/talos-core/examples/computer_helper_interop.rs) from a separate Talos checkout. Run this command at the Talos root with the path to your fixture binary.

```sh
cargo run --locked -p talos-core --example computer_helper_interop -- /absolute/path/to/talos-computer-helper
```

The example serializes SDK requests, starts the fixture and decodes its output
with the public success and failure types. It checks enumeration, focus and stale-target refusal. Successful validation exits zero.
The stdin/stdout interface is a development harness. Production transport,
installation and signing belong to PLUGIN-002.

## Linux candidate qualification (I359)

On 2026-12-09 the I355 candidate at `2982298a342024a05cb759faa2121f1543e57616` built with `cargo +1.99.0 build --locked --bin computer-use-linux`. The local debug executable had SHA-256 `e82b4dd48e0d61c71213179730c6c3eebf9a70e431af2e6300e9a49f73318e5e`.

On Arch Linux, Xvfb 21.1.26-1 provided a disposable 800×600 X11 display without a window manager. The test used private PID, network and mount namespaces, a fresh home and runtime directory, a private D-Bus session and no host input devices. Running the candidate's `doctor` exited 0. Its D-Bus introspection activated desktop portal services, including the permission store and documents portal. The documents portal's FUSE mount failed in this environment. Consequently, the upstream doctor is unsuitable for implicit Talos capability discovery.

The report preferred xdotool for input and X11 for screenshots and listed zero window-control routes. The upstream X11 screenshot path reads the root drawable. The run exercised diagnostics only. Window-private capture, target-bound input, cancellation, and desktop-specific Wayland behavior still require separate native tests before advertising those capabilities.

A second Xvfb run mapped two 200×140 Xlib windows with separate key-event counters. A positive control focused each window in turn and delivered one key to each. With B still focused, the candidate's stdio MCP fixture sent `press_key` naming A by title. The candidate reported it could not focus the target; both counters remained at one. This is a measured refusal on bare Xvfb. It establishes neither successful target-bound delivery nor behavior under a compositor. In the same session the candidate's screenshot command reported an 800×600 X11 PNG (8,750 bytes), the dimensions of the entire display. This route cannot be advertised as a private capture of either 200×140 window.

On nested niri 26.04 (8ed0da4), using software rendering over the isolated Xvfb parent, the candidate's windows command found both native Wayland GTK entry windows. Their distinct compositor IDs, titles and focus flags matched niri IPC. Starting with B focused, a targeted press_key for A returned failure because the private portal lacked RemoteDesktop.CreateSession. An independent compositor query then showed A focused: a reported input failure can still change desktop state. The response reported no ydotool replay. After closing A, retrying discovery by its old window ID through a separate test request produced “No window matched” before input. This run measured inventory, focus change and stale-ID refusal; key delivery and revocation require independent evidence. Treat focus changes as effects when mapping upstream failures to the domain contract.

### Replaying the Linux qualification

Build the pinned candidate above. On an Arch Linux test host with bubblewrap, Xvfb, Xlib headers, a C compiler, xdotool, Python 3, jq, dbus-run-session, niri, zenity and software-rendering Mesa, run both commands from the exported helper directory. Supply the absolute paths to the built candidate and Xvfb. The C listener is a test window only and is compiled in a temporary directory.

```sh
sh qualification/linux/replay.sh x11 /absolute/path/to/computer-use-linux /absolute/path/to/Xvfb
sh qualification/linux/replay.sh niri /absolute/path/to/computer-use-linux /absolute/path/to/Xvfb
```

For X11, record the positive control, screenshot dimensions and backend, targeted response and final event sequence (ready, A, B). For niri, compare the compositor and candidate window IDs, inspect the targeted response, then record the compositor's focused ID and the response for the destroyed target. Record local software versions and executable digest alongside the results. Portal availability may differ; inspect the actual effects on that session.

### Replaying X11 window capture and lifetime checks

On a host with the Xlib and XComposite development headers, run the isolated pixel fixture:

```sh
sh qualification/linux/replay.sh x11-capture /absolute/path/to/Xvfb
```

On 24-bit Xvfb the fully covered green window's named pixmap contains 19,200 green pixels while the same rectangle on the fixture display contains 19,200 red pixels. After resize, repaint and destruction, the original and resized pixmaps still contain the old green and new blue images. The fixture checks every pixel in memory. A production adapter must independently prove live target identity, geometry generation and current disclosure authorization. This experiment qualifies XComposite behavior only.

### Native niri inventory and focus

The Linux library accepts an already-connected compositor socket supplied by the caller. Inventory issues opaque references scoped to that connection. Focus rechecks existence, sends one ID-addressed action and reads back the compositor's focused window. Disconnect or revocation after dispatch produces an indeterminate outcome. No backend reconnect or retry occurs. The default stdin fixture continues to use its simulated desktop.

In a disposable niri session with exactly two consenting fixture windows, run the following from the helper directory. The example focuses both fixture windows.

```sh
cargo run --locked --example niri_inventory -- "$NIRI_SOCKET"
```

On nested niri 26.04, both window references were stable across repeated reads and both focus actions passed compositor readback. Socket-pair tests cover revocation and disconnect after dispatch. Keyboard input, private capture and production carrier integration remain pending.

### Isolated X11 window capture qualification

From this directory, build the optional Linux adapter and run its fixture with an
absolute path to Xvfb. The launcher requires Bubblewrap and starts its own X server
in private namespaces. The example creates both windows itself.

```sh
cargo build --locked --features x11 --example qualify_x11_capture
sh qualification/linux/replay-helper-capture.sh target/debug/examples/qualify_x11_capture /absolute/path/to/Xvfb
```

The fixture checks that the visible region is red while capture of the covered
window returns 19,200 green pixels. It rejects a different session and a token from an earlier observation before consulting the grant. It also checks refusal after a grant is
revoked, the target resizes, or the target is destroyed. This library path
currently qualifies viewable borderless direct children of the fixture root
with no child windows, a 24-bit TrueColor visual and 32-bit pixels. The host must keep the authorized observation alive between inventory and capture. Product entry-point integration remains pending.

### Linux qualification matrix

These observations apply to the standalone helper and the named test sessions.
Product entry points still require an authorized executor and target binding.

| Session | Window inventory and focus | Window capture | Targeted text replacement |
| --- | --- | --- | --- |
| X11 (private Xvfb) | Capture fixture supplies its own window identity | Covered borderless X11 target passed the XComposite pixel and lifetime checks above | GTK 4.24.2 AT-SPI fixture passed |
| Wayland (nested niri 26.04) | Native inventory and focus passed on one IPC connection | Start returned success; the Winit backend supplied no GBM device and delivered no frame | GTK 4.24.2 AT-SPI fixture passed |
| Mutter 51.2 (headless, default plugin) | Untested | Untested | GTK AT-SPI Unicode replacement and stale-target refusal passed |
| Full GNOME Shell Wayland session | Untested | Untested | Untested |
| KWin 6.8.4 (virtual Wayland output) | Untested | Untested | GTK AT-SPI Unicode replacement and stale-target refusal passed |
| Full KDE Plasma Wayland session | Untested | Untested | Untested |
| cosmic-comp (Winit over Xvfb) | Untested | Untested | GTK AT-SPI Unicode replacement and stale-target refusal passed |
| Full COSMIC Wayland session | Untested | Untested | Untested |

Mutter ran with its default plugin and `--headless --no-x11 --virtual-monitor 800x600`.
The COSMIC fixture used Arch package `cosmic-comp 1:1.12.0-1` (binary revision
`0681eaf68324d2afd8cac175d1e10a22b7d34cdf`) with `COSMIC_BACKEND=winit` and
`--no-xwayland` over a private Xvfb display. In each session GTK connected over
Wayland and independently read back the text. Both replays rejected stale targets
after window recreation and returned an indeterminate receipt when the target
exited during mutation. [Mutter run evidence](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7573309975)

The KWin run used an isolated D-Bus session with software rendering and an 800×600
virtual output. Start the compositor inside the disposable fixture environment with
`kwin_wayland --virtual --socket wayland-qualify --width 800 --height 600`.
Once the socket is ready, set `WAYLAND_DISPLAY=wayland-qualify`, `GDK_BACKEND=wayland`
and `GTK_A11Y=atspi` for the existing GTK fixture and AT-SPI probe. The fixture
verified the text in its own process after replacement and reported loss of the
reply when the target exited during mutation. [Run evidence](https://github.com/wjhuang88/talos/issues/1192#issuecomment-7573198418)

At niri revision `8ed0da4`, the screencast implementation requests a GBM
device before initializing PipeWire. Both Winit and Headless return `None`.
Exposing the host render node reproduced the same failure in the nested session.
Qualifying this capture route requires an isolated TTY/DRM session and a pixel
comparison of overlapping fixture windows.
[Backend selection](https://github.com/YaLTeR/niri/blob/8ed0da4/src/backend/mod.rs#L159-L169) · [Screencast initialization](https://github.com/YaLTeR/niri/blob/8ed0da4/src/screencasting/mod.rs#L81-L86)

From the helper directory, run the GTK fixture with Bubblewrap, Xvfb, D-Bus,
Python GObject bindings for GTK 4 and AT-SPI, and niri for the second replay:

```sh
cargo build --locked --features atspi --example qualify_atspi
sh qualification/linux/atspi/replay.sh /absolute/path/to/Xvfb target/debug/examples/qualify_atspi x11
sh qualification/linux/atspi/replay.sh /absolute/path/to/Xvfb target/debug/examples/qualify_atspi niri
```

The application reads both entries after each attempted write. The fixture covers
Unicode replacement, wrong-window and stale-object refusal, the UTF-8 byte limit,
revocation checks and loss of the reply after mutation. This exercises AT-SPI
EditableText in GTK. Keyboard injection, arbitrary toolkits and mapping an X11
or niri window identity to an accessible object require separate qualification.

### Windows WGC candidate qualification (I360)

Use a disposable interactive Windows desktop with the candidate xcap 0.9.11
checkout at `7ed7ef15fdc98a27c3e3a0d52034e592b55f3ae8`. Copy
`qualification/windows/wgc_pixels.rs` into that checkout's `examples`
directory. Copy the supplied `qualification/windows/xcap-0.9.11.lock` to the
checkout root as `Cargo.lock`. This qualification lockfile has SHA-256
`2cc3879abdb132b9634e6d1cc11ec153432d793913c234d5cc7dc9dbd4e2ee79`.
Copy `qualification/windows/wgc_pixels.manifest` to the checkout root. Build the probe with its per-monitor DPI declaration:

```powershell
cargo +1.99.0-x86_64-pc-windows-msvc rustc --locked --example wgc_pixels --features wgc --target x86_64-pc-windows-msvc -- -C link-arg=/MANIFEST:EMBED -C link-arg=/MANIFESTINPUT:wgc_pixels.manifest
```

Run `qualification/windows/replay-wgc.ps1 -Probe <path-to-wgc_pixels.exe>`
from a Windows PowerShell STA session. The launcher creates two test windows at
the same location, keeps their message loop running, and closes them on exit.
The probe matches their process ID and per-run titles, verifies the cover is
above the target, and checks the central pixels of each frame against its own
window's solid color. Output contains dimensions and counts. Run only on the
disposable test desktop because xcap enumerates visible windows.

On Windows 26H2 build 26300.9974 at 150% system scale, the DPI-aware probe
passed three consecutive paired-window replays per launcher. PowerShell 7
(`pwsh -NoProfile -STA`) produced 320×240 frames with 19,200 interior pixels
checked per window. Windows PowerShell (`powershell.exe -NoProfile -STA`)
produced 480×360 frames with 43,200 interior pixels checked per window.
Without the manifest, the PowerShell 7 run timed out after xcap rejected the
requested region as out of bounds. Other DPI settings, permission
withdrawal and the Cua input path still require native qualification.
This standalone candidate is outside the shipped helper dependency graph.

### macOS and Windows semantic helper replay

From this helper directory, use a disposable unlocked desktop and Python 3. The launcher owns two windows. The helper session resolves the launcher's target window, observes its editable control, applies one Unicode value and refuses a second request using the consumed reference. The launcher checks both windows independently.

macOS, with Accessibility granted to the responsible launch identity:

```sh
cargo build --locked --features macos-ax
swift qualification/macos/replay-ax.swift "$(command -v python3)" granted "$PWD/qualification/semantic/replay.py" "$PWD/target/debug/talos-computer-helper"
```

Repeat the macOS command with `denied` after withdrawing Accessibility from the responsible identity. The helper must exit before inventory with the passive denial diagnostic, and AppKit must read both original field values. This run checks startup with the grant withdrawn. For live withdrawal, start the same command with `withdraw` while AX is granted. At the printed helper PID, withdraw Accessibility from the responsible identity and press Enter in the launching terminal. Record the permission transition, PID and outcome. This run checks refusal of a fresh semantic observation and both original field values. It issues no write after withdrawal.

Windows, from PowerShell in the interactive desktop:

```powershell
cargo build --locked --features windows-uia
.\qualification\windows\uia\replay-uia.ps1 -Helper .\target\debug\talos-computer-helper.exe -Python python.exe
```

Record the commit, binary digest, exit code, OS and permission state. These commands exercise the standalone helper's qualification entry. Installed application dispatch requires the trusted carrier.
