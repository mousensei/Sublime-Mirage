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
    internal enum Requirement { Ready, Windows, Editor, Profile, Packages, Running, Incomplete, Occupied }

    internal sealed class Profile
    {
        public static readonly string DefaultRoot = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Sublime Text");
        public string Root=DefaultRoot;
        public const string PortableName="Sublime Text (Mirage)";
        static readonly string Local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        public static readonly string DefaultPortable=Path.Combine(Local,"Programs",PortableName);
        public string PortableDir=DefaultPortable;
        public string LocationFile=Path.Combine(Local,"Sublime Mirage","portable.txt");
        public string Programs=Environment.GetFolderPath(Environment.SpecialFolder.Programs);
        public string Editor;
        internal string StarterHash;
        internal string Starter {get {return Path.Combine(Root,@"MirageRuntime\MirageStart.exe");}}
        internal string LaunchPath {get {
            return StarterHash!=null && File.Exists(Starter) && Bootstrap.Matches(Starter,StarterHash) ? Starter : Editor;
        }}
        public bool Installed,MissingManager,IsAppearance,HasLsp;
        internal bool CanManageComponents {get {return Installed && SameVersion && !IsAppearance && Need==Requirement.Ready;}}
        internal string LspAction {get {return HasLsp?"update-light":"update-full";}}
        internal string ModeLabel {get {return IsAppearance?"仅外观":HasLsp?(SameVersion?"轻量体验 + LSP":"完整体验"):"轻量体验";}}
        internal Version InstalledVersion;
        internal static readonly Version CurrentVersion=Assembly.GetExecutingAssembly().GetName().Version;
        internal static readonly Version ReleaseVersion=new Version(CurrentVersion.Major,CurrentVersion.Minor,CurrentVersion.Build);
        internal bool Newer {get {return InstalledVersion!=null && InstalledVersion>ReleaseVersion;}}
        internal bool SameVersion {get {return ReleaseVersion.Equals(InstalledVersion);}}
        internal string VersionLabel {get {return InstalledVersion==null?"旧版":"v"+InstalledVersion;}}

        bool ReadProfile(string backup)
        {
            InstalledVersion=null;
            IsAppearance=HasLsp=false;
            if(!Installed)return true;
            try{
                string metadata=Path.Combine(backup,"profile.txt");
                if(File.Exists(metadata)){
                    var parts=File.ReadAllText(metadata).Trim().Split(' ');
                    if(parts.Length!=2 || !Version.TryParse(parts[0],out InstalledVersion)
                        || (parts[1]!="light" && parts[1]!="full" && parts[1]!="appearance"))return false;
                    IsAppearance=parts[1]=="appearance";
                    HasLsp=parts[1]=="full";
                }else{
                    // Earlier manifests contain file paths, without an explicit mode or version.
                    string manifest=File.ReadAllText(Path.Combine(backup,"manifest.json"));
                    if(!manifest.TrimStart().StartsWith("{") || !manifest.Contains("\"after\""))return false;
                    IsAppearance=!manifest.Contains("MirageJdtls.py\"") && !manifest.Contains("LSP-")
                        && !manifest.Contains("LSP.sublime-settings\"");
                    HasLsp=!IsAppearance;
                }
                return true;
            }catch(IOException){return false;}
             catch(UnauthorizedAccessException){return false;}
        }
        enum Destination { Automatic, NewPortable, Existing }
        Destination selection;
        public Requirement Need;
        public Func<bool> IsRunning=EditorRunning;
        public bool CanProceed {get {return Need==Requirement.Ready || Need==Requirement.Editor ||
            Need==Requirement.Profile || Need==Requirement.Packages;}}
        public bool IsPortable {get {return Root.Equals(Path.Combine(PortableDir,"Data"),StringComparison.OrdinalIgnoreCase);}}
        public bool ChoosingInstall {get {return selection==Destination.NewPortable ||
            Need==Requirement.Editor || Need==Requirement.Occupied;}}

        public void SelectInstall(string folder)
        {
            selection=Destination.NewPortable;
            PortableDir=folder;
            Root=Path.Combine(folder,"Data");
        }

        public void SelectProfile(string folder)
        {
            selection=Destination.Existing;
            Root=folder;
        }

        // Only remember completed installations. A moved or disconnected drive
        // must not become a new download destination on the next launch.
        public void RememberInstall()
        {
            selection=Destination.Existing;
            Directory.CreateDirectory(Path.GetDirectoryName(LocationFile));
            File.WriteAllText(LocationFile,PortableDir);
        }

        string SavedInstall()
        {
            try{
                if(!File.Exists(LocationFile))return null;
                string path=File.ReadAllText(LocationFile).Trim();
                if(path.Length>3 && path[1]==':' && path[2]=='\\' && Directory.Exists(Path.Combine(path,"Data"))
                    && IsEditor(Path.Combine(path,Bootstrap.EditorFile)))return Path.GetFullPath(path);
            }catch(IOException){}
            catch(UnauthorizedAccessException){}
            catch(ArgumentException){}
            catch(NotSupportedException){}
            return null;
        }

        internal static bool IsEditor(string path)
        {
            if(!File.Exists(path))return false;
            var info=FileVersionInfo.GetVersionInfo(path);
            return info.ProductName=="Sublime Text" && info.FileMajorPart>=4;
        }

        static string InstalledEditor()
        {
            foreach(var hive in new[]{"HKEY_CURRENT_USER","HKEY_LOCAL_MACHINE"})
            foreach(var prefix in new[]{@"\SOFTWARE\",@"\SOFTWARE\WOW6432Node\"}){
                string key=hive+prefix+@"Microsoft\Windows\CurrentVersion\";
                var path=Registry.GetValue(key+@"App Paths\sublime_text.exe","",null) as string;
                if(path!=null && IsEditor(path.Trim('"')))return path.Trim('"');
                var dir=Registry.GetValue(key+@"Uninstall\Sublime Text_is1","InstallLocation",null) as string;
                if(dir!=null && IsEditor(Path.Combine(dir,Bootstrap.EditorFile)))return Path.Combine(dir,Bootstrap.EditorFile);
            }
            var local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            foreach(var folder in new[]{Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                local,Path.Combine(local,"Programs")}){
                var path=Path.Combine(folder,"Sublime Text",Bootstrap.EditorFile);
                if(IsEditor(path))return path;
            }
            return null;
        }

        public static bool EditorRunning()
        {
            var processes=Process.GetProcessesByName("sublime_text");
            foreach(var p in processes)p.Dispose();
            return processes.Length>0;
        }

        public void Scan()
        {
            string normal=InstalledEditor();
            if(selection==Destination.Automatic){
                string saved=SavedInstall();
                PortableDir=saved ?? DefaultPortable;
                var portableRoot=Path.Combine(PortableDir,"Data");
                if(saved!=null)
                    Root=portableRoot;
                else if(File.Exists(Path.Combine(DefaultRoot,@"Sublime-Mirage-Backup\manifest.json")))
                    Root=DefaultRoot;
                else if(File.Exists(Path.Combine(portableRoot,@"Sublime-Mirage-Backup\manifest.json")) || normal==null)
                    Root=portableRoot;
                else Root=Directory.Exists(Path.Combine(Path.GetDirectoryName(normal),"Data")) ?
                    Path.Combine(Path.GetDirectoryName(normal),"Data") : DefaultRoot;
            }
            Editor=IsPortable ? Path.Combine(PortableDir,Bootstrap.EditorFile) : Root.Equals(DefaultRoot,StringComparison.OrdinalIgnoreCase) ?
                normal : Path.Combine(Path.GetDirectoryName(Root) ?? Root,Bootstrap.EditorFile);
            bool found=IsEditor(Editor);
            if(!found) Editor=null;
            Evaluate(Environment.OSVersion.Version.Build,IsRunning(),found || selection==Destination.Existing);
        }

        public void Evaluate(int build,bool running,bool found)
        {
            var backup=Path.Combine(Root,"Sublime-Mirage-Backup");
            bool fresh=selection==Destination.NewPortable;
            Installed=!fresh && File.Exists(Path.Combine(backup,"manifest.json"));
            bool profile=Directory.Exists(Path.Combine(Root,"Packages"));
            MissingManager=!File.Exists(Path.Combine(Root,Bootstrap.ManagerFile))
                && !Directory.Exists(Path.Combine(Root,@"Packages\Package Control"));
            if(build<22000)Need=Requirement.Windows;
            else if(running)Need=Requirement.Running;
            else if(!fresh && Directory.Exists(backup) && !Installed)Need=Requirement.Incomplete;
            else if(fresh || (!Installed && !found))Need=Directory.Exists(PortableDir) || File.Exists(PortableDir) ?
                Requirement.Occupied : Requirement.Editor;
            else if(!Installed && MissingManager)Need=Requirement.Packages;
            else if(!Installed && !profile)Need=Requirement.Profile;
            else Need=Requirement.Ready;
            if(!ReadProfile(backup) && Need!=Requirement.Windows && Need!=Requirement.Running)
                Need=Requirement.Incomplete;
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
            if (error.Contains("newer version"))return "已安装更高版本，请使用对应版本的安装程序。";
            if (error.Contains("Recovery files"))return "未能完整回滚，请保留恢复点并检查文件。\n"+error;
            if (error.Contains("Cannot rebuild"))return "无法重建启动器，请检查所选目录和编辑器文件。";
            if (error.Contains("Custom file already exists"))
                return "检测到同名自定义文件，已停止安装。请先备份并移走冲突文件。\n"+error.Substring(error.LastIndexOf(": ")+2);
            if (error.Contains("runtime") || error.Contains("MirageRuntime"))
                return "已有窗口组件，请先还原旧版，或检查数据目录中的 MirageRuntime 文件夹。";
            if (error.Contains("during installation")) return "安装期间配置被改动，请退出编辑器后重新检测。";
            if (error.Contains("exit Sublime")) return "请先保存文件并退出所有 Sublime Text 窗口。";
            if (error.Contains("Permission") || error.Contains("Access is denied")) return "无法写入配置目录。请检查文件权限，并关闭占用文件的程序。";
            if (error.Contains("space left") || error.Contains("112]")) return "磁盘空间不足，请清理空间后重试。";
            if (error.Contains("Backup exists")) return "检测到备份，请先卸载并还原旧版。";
            if (error.Contains("Package Control")) return "无法写入 Package Control，请关闭编辑器并重新检测。";
            return "请检查数据目录和配置文件。\n"+error;
        }

        public static string Run(string root,string mode,Action<int,string> progress,Profile profile=null,string tool=null)
        {
            bool toolAction=mode=="tool-install" || mode=="tool-remove";
            if(toolAction ? !ToolInfo.ValidId(tool) : tool!=null ||
                (mode!="tools" && mode!="light" && mode!="full" && mode!="appearance" && mode!="uninstall"
                && mode!="launcher" && mode!="update-light" && mode!="update-full" && mode!="update-appearance"))
                throw new ArgumentException("无效的安装选项。");
            string command=toolAction ? mode+" --tool "+tool : mode;
            var listing=new StringBuilder();
            string temp=Path.Combine(Path.GetTempPath(),"SublimeMirage-"+Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(temp);
            try
            {
                Unpack(temp,progress);
                string app=Path.Combine(temp,"Sublime-Mirage");
                string exe=Path.Combine(app,@"runtime\Mirage.exe");
                var info=new ProcessStartInfo(exe,command+" --data \""+Path.Combine(root,".")+"\""){
                    WorkingDirectory=app,UseShellExecute=false,CreateNoWindow=true,
                    RedirectStandardError=true,RedirectStandardOutput=true,
                    StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8
                };
                info.EnvironmentVariables["MIRAGE_SETUP_PROGRESS"]="1";
                info.EnvironmentVariables.Remove("MIRAGE_SETUP_EDITOR");
                if(profile!=null && mode!="uninstall"){
                    string editor=profile.Editor ?? (profile.Need==Requirement.Editor ? Path.Combine(profile.PortableDir,Bootstrap.EditorFile) : null);
                    if(editor!=null)info.EnvironmentVariables["MIRAGE_SETUP_EDITOR"]=editor;
                }
                var warnings=new HashSet<string>();
                using (var child=Process.Start(info))
                {
                    var errors=child.StandardError.ReadToEndAsync();
                    string line;
                    while ((line=child.StandardOutput.ReadLine())!=null)
                    {
                        if(mode=="tools"){listing.AppendLine(line);continue;}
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
                        if (line.StartsWith("Existing shortcut")) warnings.Add("已保留原有快捷键，冲突的命令请从命令面板运行。");
                        if (line.StartsWith("@starter ") && profile!=null)profile.StarterHash=line.Substring(9);
                        if (line=="Startup helper unavailable") warnings.Add("启动助手不可用，启动时可能短暂显示原生标题栏。");
                    }
                    child.WaitForExit();
                    string error=errors.Result.Trim();
                    if (child.ExitCode!=0) throw new InvalidOperationException(toolAction || mode=="tools" ? "组件操作未完成。\n"+error : Explain(error));
                }
                progress(100,"已完成");
                return mode=="tools"?listing.ToString():string.Join(" ",warnings);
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
