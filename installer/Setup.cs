using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
[assembly: AssemblyVersion("0.1.0.0")]
[assembly: AssemblyInformationalVersion("0.1.0-alpha")]

internal static class Setup {
    const string Gui = "flac3d700_gui.exe";
    const string Hook = "flac7_language.pth";
    const string Folder = "flac7_language_assets";
    const string Marker = "# FLAC3D7-Language managed entry v1";
    const string Owner = "FLAC3D7-Language payload directory v1";
    static readonly Encoding Utf8 = new UTF8Encoding(false);
    static readonly string[] Files = { "__init__.py", "runtime.py", "resources/zh_CN.ts", "resources/zh_CN.qm" };
    static readonly string State = Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA") ??
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "FLAC3D7-Language");

    static byte[] Resource(string name) {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(name))
        using (var b = new MemoryStream()) {
            s.CopyTo(b);
            return b.ToArray();
        }
    }

    static string Discover(string supplied, bool quiet) {
        var locations = new List<string>();
        if (supplied != null) {
            locations.Add(supplied);
            locations.Add(Path.Combine(supplied, Gui));
            locations.Add(Path.Combine(supplied, "exe64", Gui));
        } else {
            foreach (var folder in new[] { Environment.SpecialFolder.CommonPrograms, Environment.SpecialFolder.Programs }) {
                string start = Environment.GetFolderPath(folder);
                if (!Directory.Exists(start)) continue;
                dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
                foreach (string dir in Directory.GetDirectories(start, "*FLAC3D*7*"))
                    foreach (string link in Directory.GetFiles(dir, "*.lnk"))
                        locations.Add((string)shell.CreateShortcut(link).TargetPath);
            }
            locations.Add(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "Itasca", "FLAC3D700", "exe64", Gui));
        }
        string exe = locations.FirstOrDefault(p => File.Exists(p) && String.Equals(Path.GetFileName(p), Gui, StringComparison.OrdinalIgnoreCase));
        if (exe == null && !quiet && supplied == null) {
            using (var dlg = new OpenFileDialog { Title = "选择 FLAC3D 7.0 图形程序", Filter = "FLAC3D 7.0|" + Gui }) {
                if (dlg.ShowDialog() == DialogResult.OK) return Discover(dlg.FileName, true);
            }
        }
        if (exe == null) throw new IOException("找不到 FLAC3D 7.0 图形程序。可通过 --host 指定安装目录。");
        return Path.GetFullPath(exe);
    }

    static string Inspect(string exe) {
        string bin = Path.GetDirectoryName(exe);
        string version = File.ReadAllText(Path.Combine(bin, "..", "baseversion.txt"));
        if (!Regex.IsMatch(version, @"(?m)^#define MAJOR_VERSION 7\s*$")) throw new IOException("需要 FLAC3D 7.0。");
        var report = new List<string> { "GUI = " + exe, version.Trim() };
        foreach (string file in new[] { "Qt5Core.dll", "Qt5Widgets.dll", "python36.dll", "python36/Lib/site-packages/PySide2/QtCore.pyd", "python36/Lib/site-packages/PySide2/QtWidgets.pyd", "python36/Lib/site-packages/PySide2/shiboken2.pyd" }) {
            string path = Path.Combine(bin, file);
            if (!File.Exists(path)) throw new IOException("缺少文件 " + path);
            report.Add(file + " = " + FileVersionInfo.GetVersionInfo(path).FileVersion);
        }
        report.Add("Qt catalogs = " + String.Join(", ", Directory.GetFiles(Path.Combine(bin, "translations"), "*.qm").Select(Path.GetFileName)));
        report.Add("PySide2 Qt zh_CN = " + File.Exists(Path.Combine(bin, "python36/Lib/site-packages/PySide2/translations/qt_zh_CN.qm")));
        string pyside = File.ReadAllText(Path.Combine(bin, "python36/Lib/site-packages/PySide2/__init__.py"));
        report.Add("PySide2 " + Regex.Match(pyside, @"(?m)^__version__\s*=.*$").Value.Trim());
        return String.Join(Environment.NewLine, report);
    }

    static void NoLink(string path) {
        try {
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new IOException("安装路径包含重解析点：" + path);
        } catch (FileNotFoundException) { } catch (DirectoryNotFoundException) { }
    }

    static void CheckParents(string path) {
        for (var part = new DirectoryInfo(path); part != null; part = part.Parent) NoLink(part.FullName);
    }

    static void ValidateHook(string path) {
        NoLink(path);
        if (!File.Exists(path)) return;
        string[] lines = File.ReadAllLines(path);
        if (lines.Length != 3 || lines[0] != Marker ||
            !Regex.IsMatch(lines[1], "^" + Folder + "/[a-f0-9]{64}$") ||
            lines[2] != Encoding.ASCII.GetString(Resource("hook")).Trim())
            throw new IOException("启动文件含有未知内容，已保留：" + path);
    }

    static void CommitText(string path, string value) {
        string tmp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try {
            File.WriteAllText(tmp, value, Utf8);
            if (File.Exists(path)) File.Replace(tmp, path, null);
            else File.Move(tmp, path);
        } finally { if (File.Exists(tmp)) File.Delete(tmp); }
    }

    static void RestoreEnglish() {
        CheckParents(State);
        Directory.CreateDirectory(State);
        string ini = Path.Combine(State, "language.ini");
        NoLink(ini);
        var lines = File.Exists(ini) ? File.ReadAllLines(ini).ToList() : new List<string>();
        int section = lines.FindIndex(line => line.Trim() == "[General]");
        if (section < 0) { section = lines.Count; lines.Add("[General]"); }
        int next = section + 1;
        while (next < lines.Count && !lines[next].TrimStart().StartsWith("[")) {
            if (Regex.IsMatch(lines[next], @"^\s*language\s*=")) lines.RemoveAt(next);
            else next++;
        }
        lines.Insert(section + 1, "language=en");
        CommitText(ini, String.Join("\n", lines) + "\n");
    }

    static void ValidateRelease(string release) {
        NoLink(release);
        NoLink(Path.Combine(release, "flac7_language"));
        NoLink(Path.Combine(release, "flac7_language", "resources"));
        NoLink(Path.Combine(release, "flac7_language", "__pycache__"));
        foreach (string file in Files) NoLink(Path.Combine(release, "flac7_language", file));
    }

    static void RemoveRelease(string release) {
        ValidateRelease(release);
        string pkg = Path.Combine(release, "flac7_language");
        foreach (string file in Files) {
            string path = Path.Combine(pkg, file);
            if (File.Exists(path)) File.Delete(path);
        }
        string cache = Path.Combine(pkg, "__pycache__");
        if (Directory.Exists(cache)) foreach (string f in Directory.GetFiles(cache))
            if (Regex.IsMatch(Path.GetFileName(f), @"^(__init__|runtime)\.cpython-36(\.opt-[12])?\.pyc$")) File.Delete(f);
        foreach (string dir in new[] { cache, Path.Combine(pkg, "resources"), pkg, release })
            if (Directory.Exists(dir) && !Directory.EnumerateFileSystemEntries(dir).Any()) Directory.Delete(dir);
    }

    static void OwnedRoot(string root, bool create) {
        NoLink(root);
        string marker = Path.Combine(root, "owner.txt");
        NoLink(marker);
        if (Directory.Exists(root)) {
            if (!File.Exists(marker) || File.ReadAllText(marker) != Owner)
                throw new IOException("同名目录缺少语言包标记，已保留：" + root);
        } else if (create) {
            Directory.CreateDirectory(root);
            CommitText(marker, Owner);
        }
    }

    static void Install(string site) {
        string root = Path.Combine(site, Folder), hook = Path.Combine(site, Hook);
        ValidateHook(hook);
        OwnedRoot(root, true);
        var blobs = Files.Select(f => Resource(f)).ToArray();
        string id;
        using (var hash = SHA256.Create()) id = BitConverter.ToString(hash.ComputeHash(blobs.SelectMany(x => x).ToArray())).Replace("-", "").ToLowerInvariant();
        string release = Path.Combine(root, id);
        bool created = false;
        try {
            if (!Directory.Exists(release)) {
                string stage = Path.Combine(root, ".stage-" + Guid.NewGuid().ToString("N"));
                Directory.CreateDirectory(Path.Combine(stage, "flac7_language", "resources"));
                try {
                    for (int i = 0; i < Files.Length; i++)
                        File.WriteAllBytes(Path.Combine(stage, "flac7_language", Files[i]), blobs[i]);
                    Directory.Move(stage, release);
                    created = true;
                } finally { if (Directory.Exists(stage)) RemoveRelease(stage); }
            }
            ValidateRelease(release);
            for (int i = 0; i < Files.Length; i++)
                if (!File.ReadAllBytes(Path.Combine(release, "flac7_language", Files[i])).SequenceEqual(blobs[i]))
                    throw new IOException("已安装的语言包文件与安装包不一致：" + Files[i]);
            string bootstrap = Encoding.ASCII.GetString(Resource("hook")).Trim();
            CommitText(hook, Marker + "\n" + Folder + "/" + id + "\n" + bootstrap + "\n");
        } catch { if (created) RemoveRelease(release); throw; }
    }

    static void Uninstall(string site) {
        string hook = Path.Combine(site, Hook), root = Path.Combine(site, Folder);
        ValidateHook(hook);
        OwnedRoot(root, false);
        // The activation file is the commit point. A partial cleanup leaves FLAC3D in English.
        if (File.Exists(hook)) File.Delete(hook);
        if (!Directory.Exists(root)) return;
        foreach (string dir in Directory.GetDirectories(root)) {
            string id = Path.GetFileName(dir);
            if (!Regex.IsMatch(id, "^[a-f0-9]{64}$")) continue;
            ValidateRelease(dir);
            string[] paths = Files.Select(f => Path.Combine(dir, "flac7_language", f)).ToArray();
            if (!paths.All(File.Exists)) continue;
            using (var hash = SHA256.Create()) {
                string actual = BitConverter.ToString(hash.ComputeHash(paths.SelectMany(File.ReadAllBytes).ToArray())).Replace("-", "").ToLowerInvariant();
                if (actual == id) RemoveRelease(dir);
            }
        }
        string marker = Path.Combine(root, "owner.txt");
        if (Directory.EnumerateFileSystemEntries(root).All(p => p == marker)) {
            File.Delete(marker);
            Directory.Delete(root);
        } else {
            throw new IOException("启动入口已移除。已修改或未知的文件保留在 " + root);
        }
    }

    [STAThread]
    static int Main(string[] args) {
        bool quiet = args.Contains("--quiet");
        try {
            string supplied = null;
            for (int i = 0; i < args.Length; i++) {
                if (args[i] == "--quiet" || args[i] == "--inspect") continue;
                if (args[i] != "--host") throw new ArgumentException("未知参数：" + args[i]);
                if (supplied != null || ++i == args.Length || args[i].StartsWith("--"))
                    throw new ArgumentException("--host 需要一个安装路径。");
                supplied = args[i];
            }
            string exe = Discover(supplied, quiet);
            if (args.Contains("--inspect")) { Console.WriteLine(Inspect(exe)); return 0; }
            using (var mutex = new Mutex(false, @"Global\FLAC3D7LanguageSetup")) {
                try { if (!mutex.WaitOne(0)) throw new IOException("另一个安装程序正在运行。"); }
                catch (AbandonedMutexException) { }
                try {
                    if (Process.GetProcessesByName(Path.GetFileNameWithoutExtension(Gui)).Any(p => String.Equals(p.MainModule.FileName, exe, StringComparison.OrdinalIgnoreCase)))
                        throw new IOException("请保存工程并关闭 FLAC3D 后再运行。");
                    string site = Path.Combine(Path.GetDirectoryName(exe), "python36", "Lib", "site-packages");
                    CheckParents(site);
#if UNINSTALL
                    Uninstall(site);
                    string result = "语言补丁已卸载。下次启动 FLAC3D 将使用原版界面。";
#elif ENGLISH
                    RestoreEnglish();
                    string result = "已恢复英文。之后仍可在 Language / 语言菜单切换。";
#else
                    Inspect(exe);
                    Install(site);
                    string result = "安装完成。请通过原有快捷方式启动 FLAC3D，在主菜单 Language / 语言 中切换。";
#endif
                    if (!quiet) MessageBox.Show(result, "FLAC3D 7.0 语言补丁");
                } finally { mutex.ReleaseMutex(); }
            }
            return 0;
        } catch (Exception ex) {
            Console.Error.WriteLine(ex.Message);
            if (!quiet) MessageBox.Show(ex.Message, "FLAC3D 语言补丁", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
