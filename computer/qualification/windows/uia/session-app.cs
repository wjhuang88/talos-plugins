// Disposable WinForms target. Never launches the helper or contacts another process.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Windows.Forms;

static class SessionApp {
    const string Initial = "initial";
    const string Expected = "\u76ee\u6807\u2713";
    const string Sentinel = "unchanged";
    static int changes, protectedChanges;
    static bool mutated;
    static TextBox replacement;
    static int code = 1;

    static bool Mutation(string mode) {
        return mode == "move" || mode == "replace" || mode == "destroy";
    }

    static bool Matches(string mode, string text, int count, bool protectedIntact, bool changed = false) {
        if (!protectedIntact || changed != Mutation(mode)) return false;
        if (mode == "refuse" || Mutation(mode)) return count == 0 && text == Initial;
        return (mode == "deliver" || mode == "delay") && count == 1 && text == Expected;
    }

    static Button ActionButton(Form form, string name, int x, EventHandler action) {
        var button = new Button { Text = name, Left = x, Top = 120, Width = 122, Height = 30 };
        button.Click += action;
        form.Controls.Add(button);
        return button;
    }

    static TextBox Field(Form form, int y, string text) {
        var field = new TextBox { Left = 20, Top = y, Width = 350, Text = text };
        form.Controls.Add(field);
        return field;
    }

    [STAThread]
    static int Main(string[] args) {
        if (args.Length == 1 && args[0] == "--check") {
            return Matches("refuse", Initial, 0, true) && Matches("deliver", Expected, 1, true)
                && Matches("delay", Expected, 1, true) && !Matches("refuse", Expected, 1, true)
                && !Matches("deliver", Expected, 2, true) && !Matches("deliver", Expected, 1, false)
                && !Matches("deliver", Initial, 1, true) && !Matches("move", Initial, 0, true)
                && Matches("replace", Initial, 0, true, true) && !Matches("destroy", Expected, 1, true, true)
                ? 0 : 1;
        }
        if (args.Length != 2 || args[0] != "--desktop" ||
                (!Mutation(args[1]) && Array.IndexOf(new[] {"deliver", "refuse", "delay"}, args[1]) < 0)) return 2;
        string mode = args[1];
        Application.EnableVisualStyles();
        using (var target = new Form { Text = "Talos test target", ClientSize = new Size(400, 170) })
        using (var guard = new Form { Text = "Talos test guard", ClientSize = new Size(420, 180) })
        using (var timeout = new Timer { Interval = 300000 }) {
            var field = Field(target, 20, Initial);
            var disabled = Field(target, 60, Sentinel);
            disabled.Enabled = false;
            var secure = Field(guard, 20, Sentinel);
            secure.UseSystemPasswordChar = true;
            var readOnly = Field(guard, 55, Sentinel);
            readOnly.ReadOnly = true;
            foreach (var box in new[] { disabled, secure, readOnly }) {
                box.TextChanged += delegate { ++protectedChanges; };
            }
            field.TextChanged += delegate {
                ++changes;
                Console.WriteLine("TARGET changed={0} expected={1}", changes, field.Text == Expected);
                Console.Out.Flush();
                if (mode == "delay" && changes == 1) System.Threading.Thread.Sleep(20000);
            };
            if (Mutation(mode)) {
                ActionButton(guard, mode.ToUpperInvariant(), 10, delegate {
                    if (mutated || target.IsDisposed) return;
                    if (mode == "move") {
                        guard.Controls.Add(field);
                        field.Top = 90;
                    } else if (mode == "replace") {
                        target.Controls.Remove(field);
                        replacement = Field(target, 20, Initial);
                        replacement.TextChanged += delegate { ++protectedChanges; };
                    } else {
                        // Keep managed controls for independent readback after destroying the HWND.
                        target.Controls.Remove(field);
                        target.Controls.Remove(disabled);
                        target.Close();
                    }
                    mutated = true;
                    Console.WriteLine("MUTATION {0}", mode);
                    Console.Out.Flush();
                });
            }
            ActionButton(guard, "Finish", 280, delegate {
                bool intact = protectedChanges == 0 && disabled.Text == Sentinel
                    && secure.Text == Sentinel && readOnly.Text == Sentinel
                    && (replacement == null || replacement.Text == Initial)
                    && (target.IsDisposed == (mode == "destroy" && mutated));
                bool ok = Matches(mode, field.Text, changes, intact, mutated);
                Console.WriteLine("READBACK mode={0} changes={1} protected={2} mutated={3} pass={4}",
                                  mode, changes, intact, mutated, ok);
                code = ok ? 0 : 1;
                guard.Close();
            });
            timeout.Tick += delegate { guard.Close(); };
            guard.Shown += delegate {
                target.Show();
                target.Location = new Point(guard.Left + guard.Width + 10, guard.Top);
                using (var current = Process.GetCurrentProcess())
                using (var graphics = guard.CreateGraphics()) {
                    Console.WriteLine("READY pid={0} session={1} dpi={2} mode={3}",
                                      current.Id, current.SessionId, graphics.DpiX, mode);
                }
            };
            timeout.Start();
            Application.Run(guard);
            field.Dispose();
            disabled.Dispose();
        }
        return code;
    }
}
