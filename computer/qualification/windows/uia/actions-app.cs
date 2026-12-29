// Disposable WinForms target for #210. No helper, UIA or external input APIs.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;

static class ActionsApp {
    const string Todo = "\u5f85\u529e";
    const string Selected = "\u5df2\u9009\u62e9";
    const string Expected = "\u76ee\u6807\u2713";
    const string Secret = "not-for-observation";
    static int invoked, writes, notifications, other, guarded;
    static string last = Secret;
    static bool failed;
    static Form target, guard;
    static Button select, neighbor;
    static TextBox field;
    static int code = 2;

    static void Say(string message) {
        Console.WriteLine(message);
        Console.Out.Flush();
    }
    static bool Valid(int clicks, int edits, int unexpected, int alerts) {
        return clicks >= 0 && clicks <= 1 && edits >= 0 && edits <= 1
            && unexpected == 0 && alerts == 0;
    }
    static Button AddButton(Form owner, int x, string text, EventHandler handler) {
        var button = new Button { Left = x, Top = 12, Text = text, Width = 105, Height = 32 };
        button.Click += handler;
        owner.Controls.Add(button);
        return button;
    }
    static TextBox AddEdit(Form owner, int y) {
        var box = new TextBox { Left = 14, Top = y, Width = 320, Text = Secret };
        owner.Controls.Add(box);
        return box;
    }
    static void OnSelect(object sender, EventArgs args) {
        ++invoked;
        select.Text = Selected;
        Say("INVOKED " + invoked);
    }
    static bool Transition(string next) {
        ++notifications;
        if (next != Expected) failed = true;
        if (last == next) return false;
        last = next;
        ++writes;
        return true;
    }
    static void Command(string command) {
        switch (command) {
        case "rename": select.Text = "Changed"; break;
        case "duplicate": neighbor.Text = Todo; break;
        case "move": target.Left += 17; break;
        case "child": select.Top += 5; break;
        case "resize": target.Width += 20; break;
        case "disable": select.Enabled = false; break;
        case "guard":
            guard.Activate();
            if (Form.ActiveForm != guard) failed = true;
            break;
        case "replace":
            select.Dispose();
            select = AddButton(target, 128, Todo, delegate { ++other; });
            break;
        case "finish":
            bool intact = !failed && Valid(invoked, writes, other, guarded)
                && field.Text == (writes == 1 ? Expected : Secret);
            Say(String.Format("READBACK {0} {1} {2} {3} {4} {5}",
                              invoked, writes, other, guarded, intact, notifications));
            code = intact ? 0 : 1;
            target.Close();
            return;
        default:
            target.Close();
            return;
        }
        Say(failed ? "FAILED" : "CHANGED " + command);
    }
    static void ControlLoop() {
        try {
            for (;;) {
                string command = Console.ReadLine();
                target.BeginInvoke(new Action<string>(Command), command ?? "stop");
                if (command == null || command == "finish") return;
            }
        } catch (InvalidOperationException) {
            // A closed test window must not be recreated by the driver.
        }
    }
    [STAThread]
    static int Main(string[] args) {
        if (args.Length == 1 && args[0] == "--check") {
            return Valid(1, 1, 0, 0) && Valid(0, 0, 0, 0) && !Valid(2, 0, 0, 0)
                && !Valid(0, 2, 0, 0) && !Valid(0, 0, 1, 0) && !Valid(1, 0, 0, 1)
                && Transition(Expected) && !Transition(Expected) && writes == 1 && notifications == 2
                && !failed && Transition("unexpected") && failed ? 0 : 1;
        }
        if (args.Length != 1 || args[0] != "--isolated" ||
            !Environment.UserInteractive || Process.GetCurrentProcess().SessionId == 0) return 77;
        Application.EnableVisualStyles();
        using (target = new Form { Text = "Talos actions", ClientSize = new Size(360, 200),
                                  StartPosition = FormStartPosition.Manual, Location = new Point(12, 24) })
        using (guard = new Form { Text = "Protected neighbor", ClientSize = new Size(360, 160),
                                 StartPosition = FormStartPosition.Manual, Location = new Point(400, 24) })
        using (var deadline = new System.Windows.Forms.Timer { Interval = 120000 }) {
            neighbor = AddButton(target, 12, "Other", delegate { ++other; });
            select = AddButton(target, 128, Todo, OnSelect);
            AddButton(target, 242, "Disabled", delegate { ++other; }).Enabled = false;
            field = AddEdit(target, 58);
            field.TextChanged += delegate {
                if (Transition(field.Text)) Say("REPLACED " + writes);
            };
            var secure = AddEdit(target, 96);
            secure.UseSystemPasswordChar = true;
            secure.TextChanged += delegate { ++other; };
            var readOnly = AddEdit(target, 130);
            readOnly.ReadOnly = true;
            readOnly.TextChanged += delegate { ++other; };
            AddButton(guard, 12, Todo, delegate { ++guarded; });
            AddEdit(guard, 62).TextChanged += delegate { ++guarded; };
            deadline.Tick += delegate { target.Close(); };
            deadline.Start();
            guard.Show();
            target.Shown += delegate {
                target.Activate();
                neighbor.Focus();
                target.BeginInvoke(new Action(delegate {
                    using (var p = Process.GetCurrentProcess())
                    using (var g = target.CreateGraphics()) {
                        Say(String.Format("READY {0} {1} {2} {3}", p.Id, p.SessionId, (int)g.DpiX,
                                          Form.ActiveForm == target && neighbor.Focused));
                    }
                    var commands = new Thread(ControlLoop);
                    commands.IsBackground = true;
                    commands.Start();
                }));
            };
            Application.Run(target);
        }
        return code;
    }
}
