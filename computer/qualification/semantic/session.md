# Check an installed Computer session against a disposable application

[Plugin #10](https://github.com/wjhuang88/talos-plugins/issues/10) owns the target application and the device evidence. [Talos #1492](https://github.com/wjhuang88/talos/issues/1492) owns installation, process identity and lifetime, approvals and recovery. These applications are separate from the helper and absent from the TBND. They never launch a helper, enumerate other applications or request accessibility grants.

The [Windows preview](../../../docs/releases/computer-0.1.0-windows.md#windows-source-acceptance) uses the recorded WinForms tests for source acceptance. Use this procedure for manual approval and recovery checks or to assess affected behavior after a change. Keep this procedure for full Apple Silicon verification on one unmodified installed host. The [macOS 0.1.0 preview](../../../docs/releases/computer-0.1.0-macos.md#scope-of-approval) uses the existing Apple Silicon observations with documented limits. Intel Mac has [secondary support](../../../docs/decisions/022-computer-intel-mac.md). Apply these steps to Intel only when an isolated device is available.

## Prepare the controlled device

Use a disposable unlocked graphical account with no unrelated data or open sessions. Use a fresh fixture process for each case. Do not run interactive cases on shared or hosted build nodes. Build a [matching local package](../../README.md#windows-and-macos-candidates) and a compatible Talos host from reviewed sources. Record their exact revisions and executable digests, the full TBND digest, the static Kit and CLI inspection reports and the app build command and hash. Use the same reviewed bytes throughout one receipt. Verify the OS and CPU, terminal and launcher identity and scaling. Keep Screen Recording off. Keep other accessibility clients disconnected. Obtain operator agreement before each action.

From the plugin root on Windows x64, build a normal unelevated WinForms process using the .NET Framework compiler. These PowerShell commands run the readback self-test and then launch the disposable window for the delivery case.

```powershell
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$app = Join-Path $env:TEMP ("talos-check-" + [Guid]::NewGuid() + ".exe")
$source = (Resolve-Path -LiteralPath 'computer\qualification\windows\uia\session-app.cs').Path
& $compiler /nologo /platform:x64 /target:exe "/out:$app" /r:System.Windows.Forms.dll /r:System.Drawing.dll $source
if ($LASTEXITCODE) { throw 'Build failed' }
Get-FileHash -Algorithm SHA256 -LiteralPath $app
& $app --check
if ($LASTEXITCODE) { throw 'Readback self-test failed' }
& $app --desktop deliver
```

On an Intel or Apple Silicon Mac build for the native CPU. Keep the terminal available for the application's output.

```sh
set -eu
work="$(mktemp -d)"
app="$work/session-app"
swiftc computer/qualification/macos/session-app.swift -o "$app"
shasum -a 256 "$app"
"$app" --check
"$app" --desktop deliver
```

The `--check` path only tests acceptance rules in memory. Both applications require `--desktop MODE` to create windows. Each prints `READY` with its own PID and ends after five minutes or manual completion. On Windows also record the session, DPI and integrity of host, target and helper. On macOS record scale, responsible process and passive AX status. Verify the PID independently before entering it in a second terminal.

### Count host writes in a disposable build

For independent request evidence, use a fresh local Talos checkout at
`e72782b262e76fd45e823abd6fe7a50a035d50dc` and the [qualification patch](host-counts.patch).
Review it first. This changes the test executable and its timing. Keep it out of
releases and record the digest separately. Run from the plugin repository with
`host` set to the absolute path of that disposable checkout.

```sh
set -eu
patch="$PWD/computer/qualification/semantic/host-counts.patch"
(
  cd "$host"
  test "$(git rev-parse HEAD)" = e72782b262e76fd45e823abd6fe7a50a035d50dc
  test -z "$(git status --porcelain)"
  git apply --check "$patch"
  git apply "$patch"
  cargo test --locked -p talos-tools --features computer-helper --lib qualification_write_frames
  cargo test --locked -p talos-cli --test computer_entry
  cargo build --locked -p talos-cli --bin talos
  shasum -a 256 target/debug/talos
)
```

Use this CLI for a separate manual run with all normal terminal approvals.
Record only the `QUALIFICATION` counters and failure category alongside the
case outcomes. Never save a terminal transcript. Each new process starts at
zero. For a dispatched write require exactly one `set_value attempt=1` and
one `set_value sent=1` after flushing the pipe. Any subsequent attempt,
missing send or incomplete evidence requires investigation. A flush cannot
establish an effect. Check the fixture separately. Preserve unknown failures
as unknown and never infer a timeout from an exit code.

## Exercise the host

Use the installed host's `talos computer session --bundle ABSOLUTE_PATH --sha256 DIGEST --pid PID`. Review every prompt separately. Use `caps`, `open`, `windows` and `observe N` within the host's deadlines. Do not assume a fixed window order. Expect one window with exactly one eligible field and a second window with none. The target also has a disabled field, and the guard has secure and read-only fields. Stop if any of those controls is exposed or if selection is ambiguous. Observe the verified target again immediately before a case. The only approved test literal is `set 1 "目标✓"`.

| Mode | Operator action after observation | Required independent results |
|---|---|---|
| `deliver` | Approve the single literal replacement and close | One delivered receipt, one target change and the exact Unicode value |
| `refuse` | Decline a write. In a separate run cancel before approval | No dispatch and no change. Record the specific denial or cancellation |
| `move` | Click **MOVE** in the guard before attempting the original target | `MUTATION move`, rejection of the old reference, no change in either window |
| `replace` | Click **REPLACE** to create a different field in the same position | `MUTATION replace`, old reference rejected, both fields unchanged |
| `destroy` | Click **DESTROY** to close the target window | `MUTATION destroy`, old reference rejected, no change |
| `delay` | Approve once. The target delays return for 20 seconds after the first change | Confirm whether a receipt was lost. Require a blocked restart, independent readback and manual recovery without a second write |

For mutation cases use the original observation without relisting or re-observing. Do not use a successful local refusal as proof of host behavior. For `delay`, allow the fixture to become responsive again before finishing. If the host received a success before the delay, the loss-of-reply case remains untested. Never manufacture a receipt or retry a write. For an uncertain effect, confirm the original helper exited and inspect the application before `talos computer recover`. Check that declining reconciliation keeps new sessions blocked.

For macOS `delay`, keep both windows on screen without overlap. Bring the
fixture to the front after the delay. Inspect `目标✓`, both `unchanged` fields
and the masked field. If either window is missing, obscured or incorrect,
stop and leave the pending record untouched. Use **Cannot verify** to abort.
Otherwise click **I checked both** and require `VISUAL_CONFIRMED` and a passing
`BEFORE_RECOVERY READBACK`. The app checks its own values and window state.
Only the operator can confirm what was visible. Keep the app open through
the blocked restart and recovery checks. A recovery code only authorizes
reconciliation. Return to the app and click **Finish** after recovery.
The app cannot see host recovery status. Require separate host evidence
of successful recovery before the final fixture result.

For other cases click **Finish** after inspecting the target and the guard. Preserve the app's exit status and `READBACK` alongside the matching host operation outcomes and request counts. Require exit zero and the correct case-specific evidence. Closing a window or timing out does not pass. The WinForms counter measures text changes. The AppKit counter measures AX setters on the target. A final sentinel value or a text change count alone cannot prove the absence of a repeated request with the same value. Confirm no replay with separate host request evidence. Do not record customer text, device secrets or desktop images.

## Separate authorization and lifecycle gates

Repeat denial before access, grant and withdrawal during a pending approval, process exit, lock, logout and session switches in isolated runs. Record the exact failure stage, write count, helper exit and cleanup. Distinguish stale or expired references from a narrowly demonstrated permission refusal. Check [macOS logout with an open pipe](../macos/README.md#logout-with-the-driver-pipe-open). Retain Windows cross-integrity and [real logoff checks](https://github.com/wjhuang88/talos/issues/1267). Confirm fresh installation, withdrawal and restoration of the same file with the host. These device and host receipts are required separately from the no-device build and inspection logs.
