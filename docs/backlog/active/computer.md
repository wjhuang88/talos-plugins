# Computer preview maintenance

Parent [plugin #10](https://github.com/wjhuang88/talos-plugins/issues/10) ·
[Claim #157](../../tasks/computer-extraction.md#additional-native-targets) ·
[Remaining work](../../tasks/computer-extraction.md#remaining-release-and-device-work)

The five Talos targets already have 0.1.0 developer previews. Keep the public
files, the [historical GNU build](../../releases/computer-0.1.0.md) and
existing device observations intact. The tasks below can progress independently.
They do not authorize another release.

## C1 Check the five published packages offline

**P1 · Proposed under #10.** The [target check](../../../scripts/check_computer_targets.py)
compares workflows and the [Mac check](../../../scripts/check_computer_macos.py)
compares two producer exports. A maintainer still needs a repeatable check
across the three public releases. Confirm the assignment for the new checker
under #10 before implementation.

- Accept explicitly supplied copies of the [Linux musl](../../releases/computer-0.1.0-linux-musl.md),
  [macOS](../../releases/computer-0.1.0-macos.md) and [Windows](../../releases/computer-0.1.0-windows.md)
  release files and independently reviewed pins. Reuse the existing inspectors.
  Compare each release against its own source commit. The three commits differ.
- With the five correct bundles, report one row per exact target with support
  tier, source, TBND and helper digests, notice check, CLI and Kit results, and
  links to the separate device record. The check runs offline without loading
  a helper. Report attestation verification separately.
- Test missing, duplicated, extra GNU, altered and swapped-target inputs,
  a wrong source revision and mismatched notices. Each must fail. Accept the
  documented Windows source evidence with a different device digest while
  still rejecting a changed **published** file. Keep Intel AX unverified.
- Add a documented command, small regression fixtures and a clean-checkout
  run against the public files to the [Computer guide](../../../computer/README.md)
  and #10. Reuse [decision 024](../../decisions/024-computer-source-acceptance.md)
  when assessing source changes. A new archive digest alone requires file
  verification and does not trigger a full desktop rerun.

## C2 Windows approval and recovery

**P1 · Needs an isolated Windows x64 desktop and operator.** Carry forward
[the WinForms source results](../../tasks/computer-extraction.md#windows-source-acceptance-on-2026-12-25).
Use the [operator procedure](../../../computer/qualification/semantic/session.md)
on a clean local build with an installed Talos CLI and TUI. Record each
interface separately. Verify explicit selection, refusal before dispatch and
one approved replacement in the disposable application. Confirm the guard
and protected fields stayed unchanged. For a lost receipt, verify restart
remains blocked through declined reconciliation, then independently check
the effect before manual recovery. Require one send and no replay. A timely
success leaves the lost-receipt case open.

## C3 Apple Silicon on one installed host

**P1 · Needs an isolated Apple Silicon Mac and operator.** Retain the
[#171 evidence](../../tasks/computer-extraction.md#apple-silicon-interactive-evidence-on-2026-12-25).
Use one recorded, unmodified installed host for the outstanding combined
AX run. Follow the [AppKit cases](../../../computer/qualification/semantic/session.md#exercise-the-host)
for delivery, refusal, stale targets, permission withdrawal and interrupted
replies. Verify both windows before recovery. Record the exact failure stage
or leave it unknown. Keep any instrumented diagnostics separate. Under
[decision 022](../../decisions/022-computer-intel-mac.md) Intel remains
secondary with build and installed no-device checks. No Intel desktop is
required for this work.

## C4 Managed lifecycle checks

**P2 · Needs the corresponding isolated machine and host coordination.**
Record Windows managed logoff, user switching, lock and reconnection as
distinct cases. On macOS distinguish installed-host session loss from
the standalone driver. Before each transition verify the intended session.
Afterwards check helper exit, revocation, outstanding writes, stale-reference
refusal and cleanup. Link host evidence with the [Talos owner](https://github.com/wjhuang88/talos/issues/1192).
The [standalone Windows result](../../tasks/computer-extraction.md#standalone-windows-logoff-on-2026-12-25)
closed #1267. It covers only the original standalone run.

For C2–C4 use [decisions 020](../../decisions/020-computer-session.md)
and [021](../../decisions/021-computer-desktop-sessions.md). Record OS, grant,
session type, revisions, actual digests, test application, host request count,
independent readback, cleanup and limitations under #10. Keep data synthetic.
Exclude user text, screen captures and terminal transcripts. A missing
operator or device leaves that result unverified. The existing Linux
evidence covers GTK on Xvfb. A claim about a full desktop environment needs
a separate run there.
