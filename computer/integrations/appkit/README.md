# Opting in to a complete AppKit key pair

[TalosPairButton](TalosPairButton.m) belongs in a qualified application.
It is separate from the helper and package. Use it for a dedicated
programmatically created button that owns its first-responder behavior.
Override `talosKey:down:` to handle the eight fixed, unmodified keys and
return whether each half was handled. Retain the same focus, title,
geometry and neighbors during the pair. Do not attach a default or cancel
button, a key equivalent or another action that can intercept the keys.
Do not opt in on a button that already needs an accessibility identifier.

The helper requires a single eligible foreground window and an approved
fresh observation. It sends one pair using only
[process-directed Quartz](https://developer.apple.com/documentation/coregraphics/cgevent/posttopid(_:)).
Check event-post access, session, AX identity, focus, screen access and
time before both sends. A key-down by itself must not change the receipt.
The old mark and full target projection must still match before key-up.
If the target or authority is lost, stop without posting to a different
recipient. A missing half can leave application state uncertain. Discard
the session and reconcile inside the application.

The responder keeps its local receipt in
[AXIdentifier](https://developer.apple.com/documentation/applicationservices/kaxidentifierattribute).
The initial value is `talos-key.receipt-0-none-0000000000000000`. After
both matching events return handled, use `talos-key.receipt-N-KEY-TAG`.
N is the next decimal unsigned 32-bit counter. KEY is the exact wire
token. TAG is the 16-character lowercase hex representation of the
[Quartz user-data field](https://developer.apple.com/documentation/coregraphics/cgeventfield/eventsourceuserdata)
on both events, with prefix `544b` and a fresh 48-bit suffix. The
correlation field cannot authenticate the sender. Observe the mark only
on the retained focused button. There is no new host field, event tap,
clipboard operation or global input. A missing, late or different mark
after posting is an uncertain effect. Never repeat a press to elicit it.

Compare Cua's [keyboard routing](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-macos/src/input/keyboard.rs#L751-L761)
and [window identity](https://github.com/trycua/cua/blob/ba1f9905dbe06c2880a619cd2c6d67cb9fb068fd/libs/cua-driver/rust/crates/platform-macos/src/ax/exact_target.rs).
Use the public API exclusively. A successful post cannot establish
delivery on its own. Normal buttons without an opt-in can still receive
approved AX presses. A focused plain text field can take a directed
insertion. Neither can receive a key through this adapter.
