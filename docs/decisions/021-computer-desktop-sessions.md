# 021 Windows and macOS Computer sessions

Status: Accepted on reviewed merge under [#10](../tasks/computer-extraction.md#additional-native-targets) and [claim #157](https://github.com/wjhuang88/talos-plugins/pull/157).

## Contract

Extend [decision 020](020-computer-session.md) to Windows UI Automation and macOS Accessibility. [Talos #1492](https://github.com/wjhuang88/talos/issues/1492) owns host selection, permission checks, the process tree, revalidation and uncertain-write recovery under [#1192](https://github.com/wjhuang88/talos/issues/1192). Use the existing schema 4 package and v1 domain over protocol 1.0. A trusted caller supplies one decimal PID. No device access is needed for setup, capabilities, open or close. A new window inventory discards all old references. A new observation discards the previous controls. Preserve enumeration order, limit the inventory to 165 windows and 256 direct controls per observation and expire all derived handles with the inventory after at most 180 seconds. Consume a target before writing. Never retry after possible dispatch.

The reusable API is `ComputerSession`. The original macOS adapter signatures used an external `accessibility::AXUIElement` type. Source users of those functions must migrate to the session API. The new opaque AX wrappers are private. Retain the separate qualification launcher and the no-feature simulator.

## Native boundaries

- Windows uses the locked `windows-sys` declarations for query and synchronization handles, user and integrity SID comparisons, current session, input desktop, HWND ownership and balanced COM initialization. Require matching integrity and user, no UIAccess, an active nonzero session and the default input desktop. Query direct UIA children of the root by PID, then check native window ownership and retained UIA identity. Release elements and UIA before leaving the worker's MTA. Only enabled non-password direct Edit controls with a writable ValuePattern are eligible.
- macOS uses the locked `libc` BSD process record for PID generation and real, saved and effective UID checks. Use `accessibility-sys` with checked Core Foundation objects and explicit Copy, Create and Get ownership. Type-check every array member, role, Boolean, window and parent. Check passive AX trust, a non-root console owner, current membership, PID, non-secure text role and writability before dispatch. Only the standalone process starts a 250 ms console-owner monitor on first inventory. Read the CoreGraphics session dictionary for the logged-in console UID and reject any reported lock. The supplementary lock key can be absent. Sampling cannot prove an unlocked screen or detect every same-UID transition.
- No new crate versions. Removing the high-level macOS bindings drops the Cocoa chain, including the two unresolved MIT sources. Preserve the prior dependency evidence for historical builds. Review platform notice text against the selected locked archives and retained source notices.

## Acceptance

Use [the candidate instructions](../../computer/README.md#windows-and-macos-candidates) on the matching native runner and inspect each exact package with the pinned Test Kit. Temporary Actions artifacts are for static inspection and host integration. Rebuild locally for any execution. The new session checks require no device permissions or app inventory. They do not sign or publish the session candidates. The host must be able to terminate blocked calls, handle revocation, lock and logout, and keep an uncertain write pending. An embedded caller owns those responsibilities directly. Keep device qualification, host acceptance and public release separate. Keep [Windows cleanup](https://github.com/wjhuang88/talos/issues/1267) open.
