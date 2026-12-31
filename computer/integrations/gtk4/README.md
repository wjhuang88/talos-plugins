# Opting a GTK 4 editor into directed keys

On both Linux display systems the helper targets the approved GTK
process through AT-SPI. Ordinary eligible widgets need no application
changes for buttons, editable text or scrollbars. GTK 4 applications
that want `press_key` can explicitly register one editor and one
application-owned key controller. Other applications refuse this
gesture. The helper never invokes the virtual keyboard of a seat.

Build [talos-keys.c](talos-keys.c) into the approved GTK application.
The TBND contains no GTK adapter library or runtime GTK dependency.
Use the application UI thread before presenting a new window.

```c
GtkEventController *keys = gtk_event_controller_key_new();
g_signal_connect(keys, "key-pressed", G_CALLBACK(on_press), NULL);
g_signal_connect(keys, "key-released", G_CALLBACK(on_release), NULL);
gtk_widget_add_controller(GTK_WIDGET(editor), keys);
if (!talos_keys_install(window, panel, editor, GTK_EVENT_CONTROLLER_KEY(keys)))
    return 1;
```

Use a single active window with one direct `GtkBox` and one plain
`GtkTextView` child of that box. Reserve the `talos-key` action name
on the window and panel. The box must expose no other parameterless
enabled actions. Keep its action group and the controller fixed for the
life of the widget. Do not use this integration in a private, privileged
or multi-purpose editor. Like any AT-SPI action, it is accessible to
other authorized accessibility clients in this login. Use an isolated
session and a trusted application. This adapter does not authenticate
those clients or grant the Talos host permission.

The application explicitly handles Return, Escape, Tab, BackSpace and
the four arrows as one synchronous GTK controller signal pair. Keycode
and modifiers are zero. No physical GDK event accompanies the signals.
Handle the exact key in `on_press`, return true only when accepted,
and complete the pair in `on_release`. Keep the controller, widget
and focus stable. Do not depend on default text-view bindings or call
APIs that require a current GDK event. A receipt is issued only after
both signals return and the same editor remains eligible. The counter
is a window action name for readback only. The helper never activates
it or any other window action.

See [the isolated application](../../qualification/linux/actions/visual-app.c)
and [the independent driver](../../qualification/linux/actions/full.py).
The application counts both signals and detects mismatched keys. The driver
also checks refusal without opt-in and termination without replay when
a handler declines a key, moves focus or loses the reply.
