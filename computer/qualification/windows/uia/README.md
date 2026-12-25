# Windows UI Automation text replacement fixture

In this directory on a disposable interactive Windows desktop, run:

```powershell
cargo +1.99.0 build --locked --target x86_64-pc-windows-msvc
.\replay-uia.ps1 .\target\x86_64-pc-windows-msvc\debug\i360-uia-qualification.exe
```

The launcher owns both text boxes and gives the cover a distinct sentinel value. Checking the value precondition before parent identity would return a generic failure, which fails the negative test. It first supplies the other window’s textbox, requiring the specific parent-mismatch exit code 77 and zero change events on both controls. The probe reads the target through UIA ValuePattern, checks its process, parent and per-run window title, then sets a Unicode value. The launcher checks the resulting values and change events on both controls. Record the Windows build, DPI, integrity level, desktop session, executable digest and result. This covers one stable control. Reparenting, denial and session loss need separate qualification before product dispatch.

Run with `-NoProfile -STA` under Windows PowerShell 5.1 or PowerShell 7. The launcher retains the child process handle before polling so 5.1 can report the actual exit code. The `READBACK` line counts distinct successive text values separately from notifications. Modern WinForms can send two identical notifications for one change. Require exactly one transition to the expected Unicode value. Both fields must receive zero notifications on refusal and the cover must receive zero throughout.

The fixture pins uiautomation 0.25.3 with default features. Its pattern-only build imports a disabled input module. The probe checks both HWNDs, their creating process and thread, the native parent and the UIA raw and control parents. A missing UIA PID on WinForms requires independent ownership and element identity checks. A conflicting PID is rejected. Only a wrong parent returns 77. The only write uses ValuePattern. The product helper does not depend on this fixture. See [decision 023](../../../../docs/decisions/023-winforms-window-identity.md).
