using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Diagnostics;
using System.Reflection;
using System.Text;
using Microsoft.Win32;

namespace MirageSetup
{
    internal enum Requirement { Ready, Windows, Editor, Profile, Packages, Running, Incomplete }

    internal sealed class Profile
    {
        public static readonly string DefaultRoot = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Sublime Text");
        public string Root = DefaultRoot;
        public bool Installed;
        public Requirement Need;

        static bool InstalledEditor()
        {
            foreach (var folder in new [] { Environment.SpecialFolder.ProgramFiles,
                Environment.SpecialFolder.LocalApplicationData })
                if (File.Exists(Path.Combine(Environment.GetFolderPath(folder),"Sublime Text","sublime_text.exe")))
                    return true;
            foreach (var hive in new [] {"HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE"})
            {
                string key = hive + @"\SOFTWARE\Microsoft\Windows\CurrentVersion\";
                var path = Registry.GetValue(key+@"App Paths\sublime_text.exe","",null) as string;
                if (path!=null && File.Exists(path.Trim('"'))) return true;
                var dir = Registry.GetValue(key+@"Uninstall\Sublime Text_is1","InstallLocation",null) as string;
                if (dir!=null && File.Exists(Path.Combine(dir,"sublime_text.exe"))) return true;
            }
            return false;
        }

        public static bool EditorRunning()
        {
            var processes = Process.GetProcessesByName("sublime_text");
            foreach (var p in processes) p.Dispose();
            return processes.Length>0;
        }

        public void Scan()
        {
            bool running=EditorRunning();
            Evaluate(Environment.OSVersion.Version.Build, running, running || InstalledEditor());
        }

        public void Evaluate(int build, bool running, bool found)
        {
            var backup=Path.Combine(Root,"Sublime-Mirage-Backup");
            Installed=File.Exists(Path.Combine(backup,"manifest.json"));
            bool profile=Directory.Exists(Path.Combine(Root,"Packages"));
            bool pc=File.Exists(Path.Combine(Root,@"Installed Packages\Package Control.sublime-package"))
                || Directory.Exists(Path.Combine(Root,@"Packages\Package Control"));
            if (build<22000) Need=Requirement.Windows;
            else if (Directory.Exists(backup) && !Installed) Need=Requirement.Incomplete;
            else if (!Installed && !profile) Need=found ? Requirement.Profile : Requirement.Editor;
            else if (!Installed && !pc) Need=Requirement.Packages;
            else Need=running ? Requirement.Running : Requirement.Ready;
        }
    }

    internal static class Engine
    {
        // Only files shipped in the assembly ever enter this temporary directory.
        static void Unpack(string dir, Action<int,string> progress)
        {
            using (var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("Mirage.payload"))
            using (var zip=new ZipArchive(stream,ZipArchiveMode.Read))
            {
                int count=0;
                string prefix=Path.GetFullPath(dir)+Path.DirectorySeparatorChar;
                foreach (var entry in zip.Entries)
                {
                    string path=Path.GetFullPath(Path.Combine(dir,entry.FullName));
                    if (!path.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("安装包路径无效。");
                    Directory.CreateDirectory(Path.GetDirectoryName(path));
                    using (var input=entry.Open())
                    using (var output=new FileStream(path,FileMode.CreateNew,FileAccess.Write))
                        input.CopyTo(output);
                    if (++count%25==0) progress(2+count*28/zip.Entries.Count,"正在准备安装文件");
                }
            }
        }

        public static string Explain(string error)
        {
            if (error.Contains("Custom file already exists"))
                return "检测到同名自定义文件，已停止安装。请先备份并移走冲突文件。\n"+error.Substring(error.LastIndexOf(": ")+2);
            if (error.Contains("runtime") || error.Contains("MirageRuntime"))
                return "已有窗口组件，请先还原旧版，或检查数据目录中的 MirageRuntime 文件夹。";
            if (error.Contains("during installation")) return "安装期间配置被改动，请退出编辑器后重新检测。";
            if (error.Contains("exit Sublime")) return "请先保存文件并退出所有 Sublime Text 窗口。";
            if (error.Contains("Permission") || error.Contains("Access is denied")) return "无法写入配置目录。请检查文件权限，并关闭占用文件的程序。";
            if (error.Contains("space left") || error.Contains("112]")) return "磁盘空间不足，请清理空间后重试。";
            if (error.Contains("Backup exists")) return "检测到备份，请先卸载并还原旧版。";
            if (error.Contains("Package Control")) return "请在 Sublime Text 中安装 Package Control，完成后退出编辑器。";
            return "请检查数据目录和配置文件。\n"+error;
        }

        public static string Run(string root,string mode,Action<int,string> progress)
        {
            if (mode!="full" && mode!="appearance" && mode!="uninstall") throw new ArgumentException("无效的安装选项。");
            string temp=Path.Combine(Path.GetTempPath(),"SublimeMirage-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temp);
            try
            {
                Unpack(temp,progress);
                string app=Path.Combine(temp,"Sublime-Mirage");
                string exe=Path.Combine(app,@"runtime\Mirage.exe");
                var info=new ProcessStartInfo(exe,mode+" --data \""+Path.Combine(root,".")+"\""){
                    WorkingDirectory=app,UseShellExecute=false,CreateNoWindow=true,
                    RedirectStandardError=true,RedirectStandardOutput=true,
                    StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8
                };
                info.EnvironmentVariables["MIRAGE_SETUP_PROGRESS"]="1";
                var warnings=new HashSet<string>();
                using (var child=Process.Start(info))
                {
                    var errors=child.StandardError.ReadToEndAsync();
                    string line;
                    while ((line=child.StandardOutput.ReadLine())!=null)
                    {
                        if (line.StartsWith("@step "))
                        {
                            var part=line.Split(' ');
                            int value;
                            if (part.Length==3 && int.TryParse(part[1],out value))
                                progress(value,part[2]=="restore" ? "正在还原原有配置" :
                                    part[2]=="backup" ? "正在备份原有配置" :
                                    part[2]=="write" ? "正在安装主题和窗口助手" : "正在检查文件和配置");
                        }
                        if (line.StartsWith("Kept locally edited file:")) warnings.Add("手动改过的部分文件已保留。");
                        if (line.StartsWith("Existing shortcut")) warnings.Add("快捷键已保留，切换标题栏可搜索 Toggle Title Bar。");
                        if (line.StartsWith("java missing")) warnings.Add("Java 补全需配置 JDK。");
                        if (line.StartsWith("node missing")) warnings.Add("部分补全功能需 Node.js。");
                    }
                    child.WaitForExit();
                    string error=errors.Result.Trim();
                    if (child.ExitCode!=0) throw new InvalidOperationException(Explain(error));
                }
                progress(100,"已完成");
                return string.Join(" ",warnings);
            }
            finally
            {
                try { Directory.Delete(temp,true); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }
}
