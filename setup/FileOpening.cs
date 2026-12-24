using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using Microsoft.Win32;

namespace MirageSetup
{
    // Only the application command is repairable. Never write extension defaults.
    internal sealed class FileOpening
    {
        const string App=@"Applications\sublime_text.exe";
        const string Open=App+@"\shell\open\command";
        internal string UserKey=@"Software\Classes\"+Open;
        internal string Extensions=@"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts";
        internal string Legacy=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Programs","Sublime Mirage","MirageOpen.exe");
        internal Func<string> SystemCommand=()=>Read(Registry.ClassesRoot,Open,"");
        internal Action Notify=()=>SHChangeNotify(0x08000000,0,IntPtr.Zero,IntPtr.Zero);

        [DllImport("shell32.dll")]
        static extern void SHChangeNotify(int evt,int flags,IntPtr first,IntPtr second);

        static string Read(RegistryKey hive,string path,string name)
        {
            using(var key=hive.OpenSubKey(path)){
                if(key==null)return null;
                object value=key.GetValue(name,null,RegistryValueOptions.DoNotExpandEnvironmentNames);
                return value==null?null:(value as string ?? "");
            }
        }

        bool HasChoice()
        {
            using(var keys=Registry.CurrentUser.OpenSubKey(Extensions)){
                if(keys==null)return false;
                foreach(var ext in keys.GetSubKeyNames())
                    if(String.Equals(Read(keys,ext+@"\UserChoice","ProgId"),App,StringComparison.OrdinalIgnoreCase))
                        return true;
            }
            return false;
        }

        static bool LocalPath(string path)
        {
            return path.Length>3 && Char.IsLetter(path[0]) && path[1]==':' && path[2]=='\\'
                && path.IndexOfAny(Path.GetInvalidPathChars())<0;
        }

        [DataContract]
        class State
        {
            [DataMember(Name="before")]public string Before {get;set;}
            [DataMember(Name="command")]public string Command {get;set;}
        }

        static string StandardPath(string command)
        {
            const string args=" \"%1\"";
            if(command==null || !command.EndsWith(args,StringComparison.Ordinal))return null;
            string path=command.Substring(0,command.Length-args.Length);
            if(path.Length>=2 && path[0]=='"' && path[path.Length-1]=='"')
                path=path.Substring(1,path.Length-2);
            else if(path.IndexOf(".exe ",StringComparison.OrdinalIgnoreCase)>=0)return null;
            return LocalPath(path)?path:null;
        }

        internal bool CanEnableLauncher(string editor)
        {
            if(!Profile.IsEditor(editor))return false;
            string active=SystemCommand();
            string prior=Read(Registry.CurrentUser,UserKey,"");
            return (prior==null || prior==active) &&
                String.Equals(StandardPath(active),editor,StringComparison.OrdinalIgnoreCase);
        }

        bool Broken(string command)
        {
            if(command==null)return HasChoice();
            string path=StandardPath(command);
            if(path==null)return false;
            if(Path.GetFileName(path).Equals(Bootstrap.EditorFile,StringComparison.OrdinalIgnoreCase))
                return !File.Exists(path);
            if(path.Equals(Legacy,StringComparison.OrdinalIgnoreCase)){
                if(!File.Exists(path))return true;
                // Early standalone launchers kept the compiled editor path in their sibling source.
                string source=Path.ChangeExtension(path,".cs");
                if(!File.Exists(source))return false;
                const string prefix="const string Editor = @\"";
                foreach(string line in File.ReadLines(source)){
                    string s=line.Trim();
                    if(s.StartsWith(prefix,StringComparison.Ordinal) && s.EndsWith("\";",StringComparison.Ordinal)){
                        string editor=s.Substring(prefix.Length,s.Length-prefix.Length-2);
                        return LocalPath(editor) && !File.Exists(editor);
                    }
                }
                return false;
            }
            if(!path.EndsWith(@"\MirageLauncher\MirageOpen.exe",StringComparison.OrdinalIgnoreCase))return false;
            if(!File.Exists(path))return true;
            string state=Path.Combine(Path.GetDirectoryName(path),"state.json");
            if(!File.Exists(state))return false;
            using(var stream=File.OpenRead(state)){
                if(stream.Length>65536)return false;
                var info=(State)new DataContractJsonSerializer(typeof(State)).ReadObject(stream);
                if(info==null || info.Command!=command)return false;
                string before=StandardPath(info.Before);
                return before!=null && before.EndsWith(@"\sublime_text.exe",StringComparison.OrdinalIgnoreCase)
                    && !File.Exists(before);
            }
        }

        // A null result means no offer. Re-read the same command after the dialog.
        internal Action Offer(string editor)
        {
            if(!Profile.IsEditor(editor))return null;
            string prior=Read(Registry.CurrentUser,UserKey,"");
            string effective=prior ?? SystemCommand();
            if(!Broken(effective))return null;
            return delegate{
                if(!Profile.IsEditor(editor) || Read(Registry.CurrentUser,UserKey,"")!=prior ||
                    (prior==null && SystemCommand()!=effective) || !Broken(effective))
                    throw new InvalidOperationException("打开命令已变化，请重新检测。");
                using(var key=Registry.CurrentUser.CreateSubKey(UserKey)){
                    key.SetValue("","\""+editor+"\" \"%1\"",RegistryValueKind.String);
                }
                Notify();
            };
        }
    }
}
