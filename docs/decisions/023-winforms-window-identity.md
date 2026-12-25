# 023 WinForms providers with a missing UIA process identifier

Status: Accepted on reviewed merge of [#177](https://github.com/wjhuang88/talos-plugins/pull/177) under [#10](../tasks/computer-extraction.md#additional-native-targets) and [claim #157](https://github.com/wjhuang88/talos-plugins/pull/157). Extends [decision 021](021-computer-desktop-sessions.md).

## Evidence and scope

In a disposable Windows x64 26100.10251 desktop, a .NET Framework 4 form reported its PID. Forms hosted by PowerShell 7.6.11 and 7.7.1 reported the [UIA default of zero](https://learn.microsoft.com/windows/win32/winauto/uiauto-automation-element-propids#uia_processidpropertyid) for both the top-level window and its edit. Current and cached properties, two native UIA clients and a managed client agreed. The target HWND, [Win32 creator PID](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-getwindowthreadprocessid), parent, type and UIA element identity remained available. A PID-only root query returned no windows. A query for the independently verified native handle returned one matching element. Changing the message pump did not fix this.

## Decision

Retain the single caller-selected process and the direct UIA root query. Supplement its PID predicate only with visible WinForms HWNDs verified by USER32 for that PID. Bound the native list and the UIA results to 165 entries. Preserve UIA result order. Never request unrelated names, values, descendants or a global list of zero-PID UIA elements. A nonzero conflicting PID, failed property call or ambiguous result always fails the check.

For a missing PID allow only a WinForm element with its own nonzero native handle. Require current OS ownership, a round trip through [ElementFromHandle](https://learn.microsoft.com/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation-elementfromhandle) and [CompareElements](https://learn.microsoft.com/windows/win32/api/uiautomationclient/nf-uiautomationclient-iuiautomation-compareelements). An edit on this path must also have the selected window as its immediate native parent and root, with the same creator thread. Keep the raw and control view parent checks and repeat identity checks at dispatch. A framework name only narrows eligibility. It cannot establish identity. Keep process lifetime, session, integrity, UIAccess, permission, single use and indeterminate-write rules in force. No changes to the wire protocol, public API, default features or production lock.

## Native boundary and verification

Use the existing windows-sys 0.61.2 USER32 bindings. [EnumWindows](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-enumwindows) passes a stack-owned fixed buffer to one synchronous callback. It may inspect only ownership, visibility and the selected process's native class prefix. It must never allocate or unwind across the ABI. HWNDs are opaque. Class and PID output buffers are local. [GetAncestor](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-getancestor) checks the direct parent and root. The independent probe uses the same version of the bindings to verify its supplied handles. Keep these calls in the Windows boundary. Errors must withhold the candidate. A blocked provider remains subject to host termination.

Test an exact PID, missing or unrelated identity, an ambiguous or stale binding, moved controls, password and read-only controls and both probe launch modes. Require a supervised native package and independent readback on a disposable desktop. Keep the checks in decision 021, operator acceptance and release approval separate. To withdraw this path, restore PID-only selection and withhold packages affected by the missing identifier.
