using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

class FragForge : Form {
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Log = Path.Combine(Root, "desktop.log");
    readonly WebView2 view = new WebView2 { Dock = DockStyle.Fill };
    readonly Process backend = new Process();
    bool closing, ready;

    [STAThread]
    static void Main() {
        bool first;
        using (var mutex = new Mutex(true, @"Local\FragForgeDesktop", out first)) {
            if (!first) {
                try { Microsoft.VisualBasic.Interaction.AppActivate("FragForge"); } catch (ArgumentException) {}
                return;
            }
            Application.EnableVisualStyles();
            Application.Run(new FragForge());
        }
    }

    FragForge() {
        Text = "FragForge";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        WindowState = FormWindowState.Maximized;
        MinimumSize = new Size(720, 500);
        BackColor = Color.FromArgb(16,19,29);
        Controls.Add(new Label { Text = "FragForge yuklanmoqda...", Dock = DockStyle.Fill,
            ForeColor = Color.White, Font = new Font("Segoe UI",18), TextAlign = ContentAlignment.MiddleCenter });
        Controls.Add(view);
        view.DefaultBackgroundColor = BackColor;
        Shown += Start;
        FormClosing += (s,e) => {
            closing = true;
            try { backend.StandardInput.Close(); } catch (InvalidOperationException) {}
        };
    }

    async void Start(object sender, EventArgs args) {
        try {
            File.WriteAllText(Log, DateTime.Now.ToString() + Environment.NewLine);
            var psi = new ProcessStartInfo(Path.Combine(Root, @".venv\Scripts\python.exe"), @"-u backend\desktop.py") {
                WorkingDirectory = Root, UseShellExecute = false, CreateNoWindow = true,
                RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true
            };
            psi.EnvironmentVariables["PYTHONUTF8"] = "1";
            var previous = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), @"FragForge\workspace");
            if (Directory.Exists(previous)) psi.EnvironmentVariables["FRAGFORGE_WORKSPACE"] = previous;
            psi.EnvironmentVariables["PATH"] = Path.Combine(Root, @".venv\Scripts") + ";" +
                Environment.GetEnvironmentVariable("PATH") + ";" + Environment.GetEnvironmentVariable("PATH", EnvironmentVariableTarget.User);
            backend.StartInfo = psi;
            backend.ErrorDataReceived += (s,e) => {
                if (e.Data != null) try { File.AppendAllText(Log, e.Data + Environment.NewLine); } catch (IOException) {}
            };
            backend.Start();
            backend.BeginErrorReadLine();
            string line;
            do {
                line = await backend.StandardOutput.ReadLineAsync();
                if (closing) return;
                if (line == null) throw new Exception("FragForge ishga tushmadi. O'rnatgichni qayta ishga tushiring.");
            } while (!line.StartsWith("READY "));
            var home = new Uri("http://127.0.0.1:" + int.Parse(line.Substring(6)) + "/");
            var env = await CoreWebView2Environment.CreateAsync(null, Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"FragForge\WebView2"));
            await view.EnsureCoreWebView2Async(env);
            var core = view.CoreWebView2;
            core.Settings.IsStatusBarEnabled = false;
            core.Settings.AreDevToolsEnabled = false;
            core.NewWindowRequested += (s,e) => {
                e.Handled = true;
                Uri target;
                if (Uri.TryCreate(e.Uri, UriKind.Absolute, out target) &&
                    (target.Scheme == "https" || target.Scheme == "http" || target.Scheme == "blob"))
                    core.Navigate(e.Uri);
            };
            core.NavigationCompleted += async (s,e) => {
                if (ready || closing) return;
                if (!e.IsSuccess) { Fail(e.WebErrorStatus.ToString()); return; }
                try {
                    for (int i = 0; i < 120 && !closing; i++) {
                        if (await core.ExecuteScriptAsync("!!document.querySelector('#root *')") == "true") {
                            ready = true;
                            view.BringToFront();
                            view.Focus();
                            File.AppendAllText(Log, "WebView2 UI ready" + Environment.NewLine);
                            return;
                        }
                        await Task.Delay(250);
                    }
                    if (!closing) Fail("Interfeys yuklanmadi. O'rnatgichni qayta oching.");
                } catch (Exception ex) { if (!closing) Fail(ex.Message); }
            };
            core.HistoryChanged += (s,e) => Text = core.CanGoBack ? "FragForge    (Alt + ←)" : "FragForge";
            core.Navigate(home.AbsoluteUri);
            while (!closing && !backend.HasExited) await Task.Delay(500);
            if (!closing) {
                if (backend.ExitCode != 0) Fail("FragForge to'xtadi.");
                else Close();
            }
        } catch (Exception ex) { if (!closing) Fail(ex.Message); }
    }

    void Fail(string message) {
        MessageBox.Show(this, message + "\n\nJurnal: " + Log, "FragForge", MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }
}
