using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;

namespace MirageSetup
{
    // Downloads are pinned to the two upstream releases tested together.
    // Updating either component requires a new installer, never a mutable URL.
    internal static class Bootstrap
    {
        internal const string EditorUrl="https://download.sublimetext.com/sublime_text_build_4215_x64.zip";
        internal const string ManagerUrl="https://github.com/sublimehq/package_control/releases/download/4.2.8/Package.Control.sublime-package";
        internal const string EditorHash="14f9d6190d5d118bd61a7067a6b00e27e6a82f5f42a94e675792ec7734e09aca";
        internal const string ManagerHash="8e146f33a48e7c42e4a2e93b0f3f9fe2282e7fcbbadd9b502fef85d15f055f83";
        const string ExeHash="b3bba60bf219501996fe5349ec659eff25daf0072c0ae81f2ceac8b0c06788f2";
        internal const string ManagerFile=@"Installed Packages\Package Control.sublime-package";
        internal const string EditorFile="sublime_text.exe";

        internal static bool Matches(string path,string hash)
        {
            using(var input=File.OpenRead(path))
            using(var sha=SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(input)).Replace("-","")
                    .Equals(hash,StringComparison.OrdinalIgnoreCase);
        }

        static bool Allowed(Uri uri)
        {
            return uri.Scheme==Uri.UriSchemeHttps && uri.IsDefaultPort &&
                (uri.Host=="download.sublimetext.com" || uri.Host=="github.com" ||
                 uri.Host=="release-assets.githubusercontent.com" || uri.Host=="objects.githubusercontent.com");
        }

        static void Fetch(string url,string dest,int limit,Action<int> update)
        {
            Uri uri=new Uri(url);
            for(int redirect=0;redirect<5 && Allowed(uri);redirect++){
                var request=(HttpWebRequest)WebRequest.Create(uri);
                request.UserAgent="Sublime-Mirage-Setup/"+Profile.ReleaseVersion;
                request.AllowAutoRedirect=false;
                request.Timeout=30000;
                request.ReadWriteTimeout=30000;
                using(var response=(HttpWebResponse)request.GetResponse()){
                    if((int)response.StatusCode>=300 && (int)response.StatusCode<400){
                        uri=new Uri(uri,response.Headers["Location"]);
                        continue;
                    }
                    if(response.StatusCode!=HttpStatusCode.OK || response.ContentLength>limit)
                        throw new InvalidDataException("下载内容异常，已停止安装。");
                    using(var input=response.GetResponseStream())
                    using(var output=new FileStream(dest,FileMode.CreateNew,FileAccess.Write)){
                        var buffer=new byte[65536];
                        int count,done=0,last=-1;
                        long size=response.ContentLength>0 ? response.ContentLength : limit;
                        while((count=input.Read(buffer,0,buffer.Length))>0){
                            done+=count;
                            if(done>limit)throw new InvalidDataException("下载文件过大，已停止安装。");
                            output.Write(buffer,0,count);
                            int value=(int)(100L*done/size);
                            if(value!=last){update(value);last=value;}
                        }
                    }
                    return;
                }
            }
            throw new InvalidDataException("下载地址不在官方来源列表中，已停止安装。");
        }

        static void Download(string url,string hash,string path,int max,string label,int start,int end,Action<int,string> progress)
        {
            progress(start,"正在下载 "+label);
            try{
                Fetch(url,path,max,p=>progress(start+(end-start)*p/100,"正在下载 "+label));
            }catch(WebException ex){
                throw new IOException(label+" 下载失败，请检查网络后重试。\n"+new Uri(url).Host+" · "+ex.Status);
            }
            progress(end,"正在校验 "+label);
            if(!Matches(path,hash))
                throw new InvalidDataException(label+" 校验失败。未使用该文件，请检查网络或下载新版安装程序。");
        }

        static void ExtractEditor(string path,string stage)
        {
            var prefix=Path.GetFullPath(stage)+Path.DirectorySeparatorChar;
            using(var stream=File.OpenRead(path))
            using(var zip=new ZipArchive(stream,ZipArchiveMode.Read)){
                foreach(var entry in zip.Entries){
                    var file=Path.GetFullPath(Path.Combine(stage,entry.FullName));
                    if(!file.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))
                        throw new InvalidDataException("编辑器压缩包路径无效。");
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    if(entry.Name.Length==0)continue;
                    using(var src=entry.Open())
                    using(var dst=new FileStream(file,FileMode.CreateNew,FileAccess.Write))src.CopyTo(dst);
                }
            }
            if(!Matches(Path.Combine(stage,EditorFile),ExeHash) || !Directory.Exists(Path.Combine(stage,"Data")))
                throw new InvalidDataException("无法验证 Sublime Text 便携版。");
        }

        static void Shortcut(Profile plan,bool fresh,bool restore=false)
        {
            string directory=plan.Programs;
            if(plan.Editor==null || (!fresh && !Directory.Exists(directory)))return;
            string target=restore ? plan.Editor : plan.LaunchPath;
            if(!fresh && target==plan.Editor && !restore)return;
            Type type=Type.GetTypeFromProgID("WScript.Shell",true);
            var shell=Activator.CreateInstance(type);
            Directory.CreateDirectory(directory);
            string link=Path.Combine(directory,Profile.PortableName+".lnk");
            if(fresh){
                for(int i=2;File.Exists(link);i++)
                    link=Path.Combine(directory,Profile.PortableName+" ("+i+").lnk");
            }
            foreach(string file in fresh ? new[]{link} : Directory.GetFiles(directory,Profile.PortableName+"*.lnk")){
                if(!fresh && !System.Text.RegularExpressions.Regex.IsMatch(Path.GetFileName(file),
                    @"^Sublime Text \(Mirage\)( \([0-9]+\))?\.lnk$"))continue;
                var shortcut=type.InvokeMember("CreateShortcut",BindingFlags.InvokeMethod,null,shell,new object[]{file});
                var t=shortcut.GetType();
                if(!fresh){
                    string prior=(string)t.InvokeMember("TargetPath",BindingFlags.GetProperty,null,shortcut,null);
                    string args=(string)t.InvokeMember("Arguments",BindingFlags.GetProperty,null,shortcut,null);
                    if(!String.IsNullOrEmpty(args) || !String.Equals(prior,restore?plan.Starter:plan.Editor,StringComparison.OrdinalIgnoreCase))continue;
                }else{
                    t.InvokeMember("WorkingDirectory",BindingFlags.SetProperty,null,shortcut,new object[]{Path.GetDirectoryName(plan.Editor)});
                }
                // Follow our launcher on install and the editor on restore. Keep custom icons.
                string icon=(string)t.InvokeMember("IconLocation",BindingFlags.GetProperty,null,shortcut,null);
                if(fresh || String.IsNullOrEmpty(icon) || icon==",0" ||
                    String.Equals(icon,(restore?plan.Starter:plan.Editor)+",0",StringComparison.OrdinalIgnoreCase))
                    t.InvokeMember("IconLocation",BindingFlags.SetProperty,null,shortcut,new object[]{target+",0"});
                t.InvokeMember("TargetPath",BindingFlags.SetProperty,null,shortcut,new object[]{target});
                t.InvokeMember("Save",BindingFlags.InvokeMethod,null,shortcut,null);
            }
        }

        internal static void StartEditor(Profile plan)
        {
            string exe=plan.Editor;
            if(!File.Exists(exe) || !Matches(exe,ExeHash))
                throw new InvalidOperationException("请手动打开现有版本的 Sublime Text，让插件继续安装。");
            Process.Start(new ProcessStartInfo(plan.LaunchPath){UseShellExecute=false,WorkingDirectory=Path.GetDirectoryName(exe)});
        }

        static void Clean(string path)
        {
            try{if(Directory.Exists(path))Directory.Delete(path,true);}
            catch(IOException){}
            catch(UnauthorizedAccessException){}
        }

        // Stage a new portable installation next to its destination. Only a fully
        // configured directory is published. Existing editor files stay in place.
        public static string Install(Profile plan,string mode,Action<int,string> progress)
        {
            if(mode=="uninstall"){
                if(File.Exists(plan.Starter))Shortcut(plan,false,true);
                return Engine.Run(plan.Root,mode,progress);
            }
            if(!plan.CanProceed)throw new InvalidOperationException("请重新检测安装环境。");
            bool fresh=plan.Need==Requirement.Editor;
            bool manager=fresh || plan.MissingManager;
            string folder=plan.PortableDir;
            string temp=Path.Combine(Path.GetTempPath(),"MirageDownloads-"+Guid.NewGuid().ToString("N"));
            string stage=null,added=null;
            int offset=0;
            string root=plan.Root;
            Directory.CreateDirectory(temp);
            try{
                string editorZip=Path.Combine(temp,"editor.zip");
                string pc=Path.Combine(temp,"manager.zip");
                if(fresh){
                    if(Directory.Exists(folder) || File.Exists(folder))throw new IOException("目标目录已存在，不会覆盖。\n"+folder);
                    // Check write access on the chosen drive before downloading.
                    try{
                        string parent=Directory.CreateDirectory(Path.GetDirectoryName(folder)).FullName;
                        stage=Directory.CreateDirectory(Path.Combine(parent,"mirage-"+Guid.NewGuid().ToString("N"))).FullName;
                    }catch(UnauthorizedAccessException){
                        throw new IOException("无法写入所选位置，请更改为有写入权限的文件夹。\n"+folder);
                    }
                    Download(EditorUrl,EditorHash,editorZip,40000000,"Sublime Text 4",0,37,progress);
                    offset=37;
                }
                if(manager){
                    Download(ManagerUrl,ManagerHash,pc,2000000,"Package Control",offset,offset+10,progress);
                    offset+=10;
                }
                if(fresh){
                    progress(offset,"正在安装 Sublime Text 便携版");
                    ExtractEditor(editorZip,stage);
                    root=Path.Combine(stage,"Data");
                    offset+=4;
                }
                if(plan.IsRunning())throw new InvalidOperationException("请保存文件并退出 Sublime Text 后重试。");
                Directory.CreateDirectory(Path.Combine(root,"Packages"));
                if(manager){
                    progress(offset,"正在安装 Package Control");
                    var target=Path.Combine(root,ManagerFile);
                    var parent=Directory.CreateDirectory(Path.GetDirectoryName(target));
                    if((parent.Attributes & FileAttributes.ReparsePoint)!=0 ||
                        Directory.Exists(Path.Combine(root,@"Packages\Package Control")))
                        throw new IOException("插件目录已变化，请重新检测。");
                    string partial=Path.Combine(parent.FullName,Path.GetRandomFileName());
                    try{
                        File.Copy(pc,partial,false);
                        if(!Matches(partial,ManagerHash))throw new InvalidDataException("Package Control 校验失败。");
                        File.Move(partial,target);
                        added=target;
                    }finally{if(File.Exists(partial))File.Delete(partial);}
                    offset+=2;
                }
                plan.StarterHash=null;
                var note=Engine.Run(root,mode,(n,t)=>progress(offset+(97-offset)*n/100,t),plan);
                if(fresh){
                    // Build 4215 creates its native menu before plugins can run.
                    // Seed only the first, empty window in a new portable install.
                    if(plan.StarterHash!=null){
                        string local=Directory.CreateDirectory(Path.Combine(root,"Local")).FullName;
                        string session=Path.Combine(local,"Session.sublime_session");
                        if(!File.Exists(session)){
                            using(var file=new FileStream(session,FileMode.CreateNew,FileAccess.Write))
                            using(var writer=new StreamWriter(file))
                                writer.Write(@"{""windows"":[{""menu_visible"":false,""show_minimap"":false,""status_bar_visible"":false}]}");
                        }
                    }
                    progress(98,"正在创建开始菜单快捷方式");
                    Directory.Move(stage,folder);
                    stage=null;
                    plan.Editor=Path.Combine(folder,EditorFile);
                    try{plan.RememberInstall();}
                    catch(IOException){note+=" 无法记录安装位置，下次请手动选择 Data 目录。";}
                    catch(UnauthorizedAccessException){note+=" 无法记录安装位置，下次请手动选择 Data 目录。";}
                }
                try{Shortcut(plan,fresh);}
                catch(Exception){note+=" 未能设置快捷方式，可从安装目录启动编辑器。";}
                added=null;
                progress(100,"配置已就绪");
                return note;
            }catch{
                if(added!=null && File.Exists(added) && Matches(added,ManagerHash))File.Delete(added);
                throw;
            }finally{
                if(stage!=null)Clean(stage);
                Clean(temp);
            }
        }
    }
}
