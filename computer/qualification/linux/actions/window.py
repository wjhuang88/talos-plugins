"""Disposable GTK surface with an independent command pipe and effect counters."""
import json
import os
import subprocess
import warnings
import sys
from pathlib import Path

if __file__ != "/fixture/window.py" or not Path("/helper").is_file():
    raise SystemExit("Run verify.sh in a clean local checkout")

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

Gtk.init()
window = Gtk.Window(title="Isolated control test")
window.set_decorated(False)
window.set_default_size(360, 280)
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
window.set_child(box)
counts = {"target": 0, "guard": 0, "edit": 0, "secret": 0}


def count(key):
    counts[key] += 1


def button(label, key):
    widget = Gtk.Button(label=label)
    widget.connect("clicked", lambda _: count(key))
    return widget


target = button("待办", "target")
guard = button("Other", "guard")
disabled = button("Disabled", "guard")
disabled.set_sensitive(False)
entry = Gtk.TextView()
entry.set_size_request(240, 48)
masked = Gtk.Entry()
masked.set_visibility(False)
masked.connect("changed", lambda _: count("secret"))
secret = Gtk.PasswordEntry()
secret.set_text("sample")
entry.get_buffer().connect("changed", lambda _: count("edit"))
secret.connect("changed", lambda _: count("secret"))
for widget in (target, guard, disabled, entry, masked, secret):
    box.append(widget)


def present():
    window.present()
    if os.environ["GDK_BACKEND"] == "x11":
        from gi.repository import GdkX11
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            xid = GdkX11.X11Surface.get_xid(window.get_surface())
        subprocess.run(["xdotool", "windowfocus", str(xid)], check=True)
    target.grab_focus()


def snapshot():
    print(json.dumps(dict(**counts, correct=entry.get_buffer().props.text == "Task 演示",
                          active=window.is_active(), width=window.get_width())), flush=True)


def command(*_):
    global target
    op = sys.stdin.readline().strip()
    if op == "rename":
        target.set_label("Changed")
    elif op == "duplicate":
        guard.set_label("待办")
    elif op == "unsafe":
        target.set_label("a\nb")
    elif op == "disable":
        target.set_sensitive(False)
    elif op == "hide":
        target.set_visible(False)
    elif op == "focus":
        guard.grab_focus()
    elif op == "masked":
        masked.grab_focus()
    elif op == "protected":
        secret.grab_focus()
    elif op == "replace":
        box.remove(target)
        target = button("待办", "target")
        box.prepend(target)
        target.grab_focus()
    elif op == "another":
        extra = Gtk.TextView()
        extra.set_size_request(120, 34)
        box.append(extra)
        def allocated(*_):
            if extra.get_width() <= 0:
                return True
            snapshot()
            return False
        extra.add_tick_callback(allocated)
        return True
    elif op == "readonly":
        entry.set_editable(False)
    elif op == "dialog":
        second.present()
    elif op != "status":
        raise SystemExit(1)
    snapshot()
    return True


second = Gtk.Window(title="Dialog")
second.set_transient_for(window)
second.set_modal(True)
second.set_child(button("Guard", "guard"))
GLib.io_add_watch(sys.stdin, GLib.IO_IN, command)
present()
GLib.MainLoop().run()
