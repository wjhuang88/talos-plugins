// Isolated #210 fixture. It observes its own messages and application state.
// No desktop capture, input generation, UI Automation, files or network.
using System;
using System.Diagnostics;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

static class VisualApp {
    const string Todo = "\u5f85\u529e";
    const string Chosen = "\u5df2\u9009\u62e9";
    const string Done = "\u5df2\u5b8c\u6210";
    const string Inserted = "L\u4e2d\u6587\u2713R";
    static int chosen, wheel, down, clicks, keyDown, keys, edits, other, guarded;
    static int code = 2;
    static bool failed;
    static bool changed;
    static bool sample;
    static bool ignoreWheel, ignoreEdit;
    static int ignored;
    static int stage;
    static bool covered, disabledCover;
    static string previous = "LR";
    static Form target, popup;
    static Shield guard;
    static Canvas area;
    static Button choose;
    static TextBox field;

    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr window);
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point position);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("kernel32.dll", ExactSpelling=true)] static extern void SetLastError(uint error);
    [DllImport("user32.dll", ExactSpelling=true, SetLastError=true)]
    static extern int GetWindowLongW(IntPtr window, int index);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr window, IntPtr after,
        int x, int y, int width, int height, uint flags);
    [DllImport("dwmapi.dll")] static extern int DwmFlush();

    static void Say(string result) {
        Console.WriteLine(result);
        Console.Out.Flush();
    }
    static bool Counts(int invoked, int turns, int presses, int opened, int downs, int released,
                       int changes, int wrong, int protectedEvents, bool standalone = false) {
        if (standalone)
            return invoked == 0 && turns == 1 && presses == 1 && opened == 1 &&
                downs == 1 && released == 1 && changes == 1 && wrong == 0 && protectedEvents == 0;
        return 0 <= invoked && invoked <= 1 && 0 <= turns && turns <= invoked
            && 0 <= opened && opened <= turns && opened == presses
            && 0 <= released && released <= opened && released == downs
            && 0 <= changes && changes <= 1 && wrong == 0 && protectedEvents == 0;
    }
    static void PaintNow() {
        target.Refresh();
        area.Refresh();
        if (DwmFlush() != 0) failed = true;
    }
    static Point Decode(IntPtr raw) {
        long data = raw.ToInt64();
        return new Point((short)data, (short)(data >> 16));
    }
    sealed class Shield : Form {
        protected override bool ShowWithoutActivation { get { return true; } }
        protected override void WndProc(ref Message m) {
            switch (m.Msg) {
            case 0x201: case 0x202: case 0x20a: case 0x20e:
            case 0x100: case 0x101: case 0x102: case 0xc2:
                ++guarded;
                break;
            }
            base.WndProc(ref m);
        }
    }
    sealed class Entry : TextBox {
        protected override void WndProc(ref Message m) {
            if (ignoreEdit && m.Msg == 0xc2) {
                Say("IGNORED " + (++ignored));
                return;
            }
            base.WndProc(ref m);
        }
    }
    sealed class Canvas : Control {
        public Canvas() {
            SetStyle(ControlStyles.Selectable | ControlStyles.UserPaint, true);
            AccessibleRole = AccessibleRole.Pane;
            AccessibleName = "Tasks A";
            Bounds = new Rectangle(20, 80, 320, 100);
            TabStop = true;
        }
        protected override void OnPaint(PaintEventArgs e) {
            e.Graphics.Clear(changed ? Color.Red : clicks == 1 ? Color.Lime : wheel == 1 ? Color.Yellow : Color.Blue);
            string title = changed ? "Different task" : clicks == 1 ? "Sample B - Done" : wheel == 1 ? "Sample B - Details" : "Sample A";
            e.Graphics.DrawString(title, Font, clicks + wheel == 0 ? Brushes.White : Brushes.Black, 125, 40);
        }
        static bool Mark(Point point) {
            return point.X == 61 && point.Y == 60;
        }
        public static bool CorrectPoint() {
            return Mark(new Point(61,60)) && !Mark(new Point(60,61)) && !Mark(new Point(34,13));
        }
        protected override void WndProc(ref Message m) {
            switch (m.Msg) {
            case 0x20a: // WM_MOUSEWHEEL uses screen coordinates.
                if (chosen != (sample ? 0 : 1) || !Mark(PointToClient(Decode(m.LParam))) ||
                    (short)(m.WParam.ToInt64() >> 16) != -120 || (short)m.WParam.ToInt64() != 0) failed = true;
                if (ignoreWheel) {
                    Say("IGNORED " + (++ignored));
                    return;
                }
                ++wheel;
                AccessibleName = "Tasks B";
                PaintNow();
                Say("SCROLLED " + wheel);
                return;
            case 0x201:
                if (wheel != 1 || !Mark(Decode(m.LParam)) || m.WParam.ToInt64() != 1) failed = true;
                ++down;
                return;
            case 0x202:
                if (down != 1 || !Mark(Decode(m.LParam)) || m.WParam != IntPtr.Zero) failed = true;
                ++clicks;
                AccessibleName = "Details B done";
                choose.Text = Done;
                PaintNow();
                Say("DETAILS " + clicks);
                return;
            case 0x100:
                if (!Focused || m.WParam.ToInt64() != 39 || (m.LParam.ToInt64() & 0xc0000000L) != 0) failed = true;
                ++keyDown;
                return;
            case 0x101:
                if (!Focused || keyDown != 1 || m.WParam.ToInt64() != 39 ||
                    (m.LParam.ToInt64() & 0xc0000000L) != 0xc0000000L) failed = true;
                ++keys;
                AccessibleName = "Details B key accepted";
                Say("KEY " + keys);
                return;
            case 0x20e: case 0x102: case 0xc2:
                ++other;
                return;
            }
            base.WndProc(ref m);
        }
    }
    static bool CoversSample(Rectangle bounds) {
        // The independent PNG reader checks this complete rectangle, including (81, 140).
        return bounds.Contains(new Rectangle(68, 124, 32, 24));
    }
    static bool HasOrder(IntPtr window, bool topmost) {
        const int GWL_EXSTYLE = -20, WS_EX_TOPMOST = 8;
        // A valid extended style can be zero. .NET Framework does not
        // clear the previous native error before calling GetWindowLongW.
        SetLastError(0);
        int style = GetWindowLongW(window, GWL_EXSTYLE);
        if (style == 0 && Marshal.GetLastWin32Error() != 0) return false;
        return ((style & WS_EX_TOPMOST) != 0) == topmost;
    }
    static bool CheckCover(bool disabled) {
        if (DwmFlush() != 0) return FailCover("flush");
        if (Form.ActiveForm != target || GetForegroundWindow() != target.Handle || !area.Focused)
            return FailCover("focus");
        if (failed) return FailCover("state");
        if (!guard.Visible || guard.Enabled == disabled ||
            !HasOrder(guard.Handle, true) || !HasOrder(target.Handle, false) ||
            !CoversSample(target.RectangleToClient(guard.RectangleToScreen(guard.ClientRectangle))))
            return FailCover("geometry");
        // WindowFromPoint can skip disabled windows. Always test before disabling.
        if (!disabled && WindowFromPoint(target.PointToScreen(new Point(81, 140))) != guard.Handle)
            return FailCover("hit");
        return true;
    }
    static bool FailCover(string reason) {
        failed = true;
        Say("FAILED cover " + reason);
        return false;
    }
    static void Command(string command) {
        switch (command) {
        case "check-scroll": case "check-click": case "check-press_key": case "check-type_text": {
            // A normal event line is insufficient. Check the application's
            // cumulative state synchronously before any further observation.
            string[] steps = {"check-scroll", "check-click", "check-press_key", "check-type_text"};
            if (!sample || stage >= steps.Length || steps[stage] != command) {
                Say("FAILED");
                return;
            }
            ++stage;
            if (Form.ActiveForm != target || GetForegroundWindow() != target.Handle ||
                chosen != 0 || wheel != 1 || down != (stage >= 2 ? 1 : 0) || clicks != down ||
                keyDown != (stage >= 3 ? 1 : 0) || keys != keyDown || edits != (stage == 4 ? 1 : 0) ||
                ignored != 0 || guarded != 0 || other != 0 || choose.Text != (stage >= 2 ? Done : Todo) ||
                field.Text != (stage == 4 ? Inserted : "LR") ||
                (stage == 4 ? (!field.Focused || field.SelectionStart != 4 || field.SelectionLength != 0)
                            : !area.Focused)) failed = true;
            break;
        }
        case "cover": case "disabled-overlay": {
            // ShowWithoutActivation only governs showing the form. Move and raise
            // this existing shield in one operation without activating it.
            const uint SWP_NOSIZE = 1, SWP_NOACTIVATE = 0x10;
            var pos = target.PointToScreen(new Point(48, 108));
            covered = true;
            if (!SetWindowPos(guard.Handle, new IntPtr(-1), pos.X, pos.Y, 0, 0, SWP_NOSIZE | SWP_NOACTIVATE)) {
                FailCover("placement");
                return;
            }
            guard.Refresh();
            if (!CheckCover(false)) return;
            if (command == "disabled-overlay") {
                disabledCover = true;
                guard.Enabled = false;
                if (!CheckCover(true)) return;
            }
            break;
        }
        case "check-cover":
            if (!covered) { FailCover("placement"); return; }
            if (!CheckCover(disabledCover)) return;
            break;
        case "edit":
            field.Focus();
            field.Select(1, 0);
            if (!field.Focused || field.SelectionStart != 1 || field.SelectionLength != 0) failed = true;
            break;
        case "ignore-wheel": ignoreWheel = true; break;
        case "ignore-edit": ignoreEdit = true; break;
        case "selection": field.Select(0, 1); break;
        case "repaint":
            changed = true;
            area.AccessibleName = "Different task";
            if (!area.Focused) failed = true;
            break;
        case "password": field.UseSystemPasswordChar = true; break;
        case "change-focus": choose.Focus(); break;
        case "move": target.Left += 16; break;
        case "resize": target.Width += 20; break;
        case "child": area.Left += 10; break;
        case "disable": area.Enabled = false; break;
        case "replace":
            area.Dispose();
            area = new Canvas();
            target.Controls.Add(area);
            area.Focus();
            break;
        case "guard":
            guard.Activate();
            if (Form.ActiveForm != guard) failed = true;
            break;
        case "dialog":
            popup.Show(target);
            if (Form.ActiveForm != popup) failed = true;
            break;
        case "other-monitor":
            var screen = Screen.FromControl(target);
            var next = Array.Find(Screen.AllScreens, delegate(Screen s) { return s.DeviceName != screen.DeviceName; });
            if (next == null) { Say("NO SECOND MONITOR"); return; }
            target.Location = new Point(next.WorkingArea.Left + 32, next.WorkingArea.Top + 32);
            if (Screen.FromControl(target).DeviceName != next.DeviceName) failed = true;
            break;
        case "finish":
            if (covered && !CheckCover(disabledCover)) return;
            bool ok = !failed && ignored == (ignoreWheel || ignoreEdit ? 1 : 0) && Counts(chosen, wheel, down, clicks, keyDown, keys, edits, other, guarded, sample)
                && field.Text == (edits == 1 ? Inserted : "LR")
                && choose.Text == (clicks == 1 ? Done : chosen == 1 ? Chosen : Todo);
            Say(String.Format("FINAL {0} {1} {2} {3} {4} {5} {6} {7} {8} {9}",
                              chosen, wheel, down, clicks, keyDown, keys, edits, other, guarded, ok));
            code = ok ? 0 : 1;
            target.Close();
            return;
        default: target.Close(); return;
        }
        PaintNow();
        Say(failed ? "FAILED" : "CHANGED " + command);
    }
    static void ReadCommands() {
        try {
            for (;;) {
                string command = Console.ReadLine();
                target.BeginInvoke(new Action<string>(Command), command ?? "stop");
                if (command == null || command == "finish") return;
            }
        } catch (InvalidOperationException) {
            // The operator closed the application.
        }
    }
    static Button AddButton(int x, string text, EventHandler handler) {
        var button = new Button { Left=x, Top=12, Width=128, Height=36, Text=text };
        button.Click += handler;
        target.Controls.Add(button);
        return button;
    }
    [STAThread]
    static int Main(string[] args) {
        if (args.Length == 1 && args[0] == "--check") {
            return Counts(1,1,1,1,1,1,1,0,0) && Counts(0,0,0,0,0,0,0,0,0)
                && Counts(0,1,1,1,1,1,1,0,0,true) && !Counts(0,1,1,1,1,1,1,0,0)
                && !Counts(1,1,1,1,1,1,1,0,0,true) && !Counts(0,1,1,1,1,1,1,0,1,true)
                && !Counts(1,2,1,1,1,1,0,0,0) && !Counts(1,1,1,0,0,0,0,0,0)
                && !Counts(1,1,1,1,1,0,0,0,0) && !Counts(1,1,1,1,1,1,1,1,0)
                && !Counts(1,1,1,1,1,1,1,0,1) && !Counts(1,1,1,1,1,1,2,0,0)
                && Decode(new IntPtr(0x000ffff6)) == new Point(-10,15)
                && CoversSample(new Rectangle(48,108,76,68)) && CoversSample(new Rectangle(68,124,32,24))
                && !CoversSample(new Rectangle(68,124,31,24)) && !CoversSample(new Rectangle(68,125,32,24))
                && Canvas.CorrectPoint() ? 0 : 1;
        }
        sample = args.Length == 1 && args[0] == "--isolated-sample";
        if (args.Length != 1 || (!sample && args[0] != "--isolated") ||
            !Environment.UserInteractive || Process.GetCurrentProcess().SessionId == 0 ||
            !SetProcessDpiAwarenessContext(new IntPtr(-4))) return 77;
        Application.EnableVisualStyles();
        using (target = new Form { Text = "Talos tasks", AutoScaleMode = AutoScaleMode.None,
                 FormBorderStyle = FormBorderStyle.None,
                 ClientSize = new Size(400,260), StartPosition=FormStartPosition.Manual, Location=new Point(16,32) })
        using (guard = new Shield { FormBorderStyle=FormBorderStyle.None, ShowInTaskbar=false,
                 BackColor=Color.Magenta, StartPosition=FormStartPosition.Manual, Location=new Point(520,90),
                 ClientSize=new Size(76,68) })
        using (popup = new Form { Text="Approval dialog", ClientSize=new Size(160,100) })
        using (var timeout = new System.Windows.Forms.Timer { Interval = 120000 }) {
            AddButton(20,"Other",delegate {++other;});
            choose=AddButton(164,Todo,delegate {
                ++chosen;
                choose.Text=Chosen;
                area.Focus();
                if (!area.Focused) failed=true;
                PaintNow();
                Say("INVOKED " + chosen);
            });
            area=new Canvas();
            target.Controls.Add(area);
            field=new Entry { Left=20,Top=205,Width=320,Text=previous,BackColor=Color.White };
            field.TextChanged += delegate {
                if (field.Text == previous) return;
                previous=field.Text;
                if (previous != Inserted) failed=true;
                Say("INSERTED " + (++edits));
            };
            target.Controls.Add(field);
            timeout.Tick += delegate { target.Close(); };
            timeout.Start();
            target.Deactivate += delegate { if (covered) failed = true; };
            area.LostFocus += delegate { if (covered) failed = true; };
            guard.Show();
            target.Shown += delegate {
                target.Activate();
                area.Focus();
                target.BeginInvoke(new Action(delegate {
                    PaintNow();
                    using (var p=Process.GetCurrentProcess()) {
                        Say(String.Format("READY {0} {1} {2} {3}", p.Id, p.SessionId, GetDpiForWindow(target.Handle),
                            !failed && target.ClientSize == new Size(400,260) && Form.ActiveForm==target && area.Focused));
                    }
                    var reader=new Thread(ReadCommands);
                    reader.IsBackground=true;
                    reader.Start();
                }));
            };
            Application.Run(target);
        }
        return code;
    }
}
