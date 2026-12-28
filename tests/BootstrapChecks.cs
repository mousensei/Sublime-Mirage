using System;
using System.Diagnostics;
using System.IO;
using Microsoft.Win32;
using MirageSetup;

// Optional integration checks use real HTTPS downloads in a private data root.
// No editor is launched, and no shortcut or configuration leaves this directory.
internal static class BootstrapChecks
{
    static void Assert(bool value,string name){if(!value)throw new Exception(name);}
    static string Command(string path){return "\""+path+"\" \"%1\"";}
    static string Quote(string value){return "\""+value.Replace("\\","\\\\").Replace("\"","\\\"")+"\"";}
    static void FileOpeningChecks(string temp,string editor)
    {
        // Simulate Explorer under an isolated registry key, never the real Classes hive.
        string key=@"Software\SublimeMirageTest-"+Guid.NewGuid().ToString("N");
        string missing=Path.Combine(temp,@"old\sublime_text.exe");
        int notifications=0;
        var repair=new FileOpening{
            UserKey=key+@"\command", Extensions=key+@"\extensions",
            Legacy=Path.Combine(temp,"MirageOpen.exe"),SystemCommand=()=>null,Notify=()=>notifications++
        };
        using(var sandbox=Registry.CurrentUser.CreateSubKey(key)){}
        try{
            Assert(repair.Offer(editor)==null,"no previous choice");
            using(var choice=Registry.CurrentUser.CreateSubKey(repair.Extensions+@"\.java\UserChoice"))
            using(var command=Registry.CurrentUser.CreateSubKey(repair.UserKey)){
                choice.SetValue("ProgId","Applications\\other.exe");
                Assert(repair.Offer(editor)==null,"unrelated app");
                choice.SetValue("ProgId","Applications\\sublime_text.exe");
                Action offer=repair.Offer(editor);
                Assert(offer!=null && command.GetValue("")==null,"skip leaves the registry untouched");
                offer();
                Assert((string)command.GetValue("")==Command(editor) && notifications==1,"orphaned choice repaired");
                Assert((string)choice.GetValue("ProgId")=="Applications\\sublime_text.exe","preserve choice");
                Assert(repair.Offer(editor)==null,"working registration");
                repair.SystemCommand=()=>(string)command.GetValue("");
                Assert(repair.CanEnableLauncher(editor),"allow launcher for current editor");
                foreach(string custom in new[]{Command(missing)+" -n",Command(Path.Combine(temp,"other.exe")),
                    Command(Path.Combine(temp,@"unrelated\MirageOpen.exe"))}){
                    command.SetValue("",custom);
                    Assert(repair.Offer(editor)==null,"preserve custom command");
                    Assert(!repair.CanEnableLauncher(editor),"skip launcher for custom command");
                }
                command.SetValue("",Command(missing));
                offer=repair.Offer(editor);
                command.SetValue("","updated");
                bool stopped=false;
                try{offer();}catch(InvalidOperationException){stopped=true;}
                Assert(stopped && (string)command.GetValue("")=="updated","concurrent edit");
                string launcher=Path.Combine(temp,@"old\Data\MirageLauncher\MirageOpen.exe");
                command.SetValue("",Command(launcher));
                Assert(repair.Offer(editor)!=null,"missing per-profile launcher");
                string location=Path.GetDirectoryName(launcher);
                Directory.CreateDirectory(location);
                File.WriteAllText(launcher,"placeholder");
                File.WriteAllText(Path.Combine(location,"state.json"),"{\"before\":"+Quote(Command(missing))+
                    ",\"command\":"+Quote(Command(launcher))+"}");
                Assert(repair.Offer(editor)!=null,"existing launcher pointing to a missing editor");
                command.SetValue("",Command(repair.Legacy));
                Assert(repair.Offer(editor)!=null,"missing legacy launcher");
                File.WriteAllText(repair.Legacy,"placeholder");
                string source=Path.ChangeExtension(repair.Legacy,".cs");
                File.WriteAllText(source,"    const string Editor = @\""+editor+"\";");
                Assert(repair.Offer(editor)==null,"working legacy launcher");
                File.WriteAllText(source,"    const string Editor = @\""+missing+"\";");
                repair.Offer(editor)();
                Assert((string)command.GetValue("")==Command(editor) && notifications==2,"legacy editor moved");
            }
        }finally{Registry.CurrentUser.DeleteSubKeyTree(key);}
        Console.WriteLine("File opening checks passed");
    }
    internal static void Run(string directory)
    {
        string temp=Directory.CreateDirectory(Path.Combine(directory,"fresh-"+Path.GetRandomFileName())).FullName;
        var profile=new Profile{
            LocationFile=Path.Combine(temp,"settings","portable.txt"),
            Programs=Path.Combine(temp,"Shortcuts"),
            IsRunning=()=>false
        };
        profile.SelectInstall(Path.Combine(temp,"便携版 Sublime Text"));
        profile.Scan();
        Assert(profile.Need==Requirement.Editor,"missing editor");
        int last=0;
        Bootstrap.Install(profile,"appearance",(n,t)=>{
            Assert(n>=last,"progress");
            if(n/10>last/10)Console.WriteLine(n+"%");
            last=n;
        });
        string pc=Path.Combine(profile.Root,Bootstrap.ManagerFile);
        Assert(last==100 && File.Exists(profile.Editor),"editor");
        FileOpeningChecks(temp,profile.Editor);
        Assert(Bootstrap.Matches(pc,Bootstrap.ManagerHash),"Package Control");
        string link=Path.Combine(profile.Programs,"Sublime Text (Mirage).lnk");
        Assert(File.Exists(link) && File.Exists(profile.Starter) && profile.LaunchPath==profile.Starter,"startup helper");
        Type shell=Type.GetTypeFromProgID("WScript.Shell",true);
        Func<string,string> linkProperty=property=>{
            var shortcut=shell.InvokeMember("CreateShortcut",System.Reflection.BindingFlags.InvokeMethod,null,Activator.CreateInstance(shell),new object[]{link});
            return (string)shortcut.GetType().InvokeMember(property,System.Reflection.BindingFlags.GetProperty,null,shortcut,null);
        };
        Func<string> target=()=>linkProperty("TargetPath");
        Assert(target()==profile.Starter,"shortcut waits for the frame");
        Assert(linkProperty("IconLocation")==profile.Starter+",0","shortcut uses Mirage icon");
        string session=Path.Combine(profile.Root,@"Local\Session.sublime_session");
        Assert(File.ReadAllText(session).Contains(@"""menu_visible"":false"),"first window skips native menu");
        Assert(!Bootstrap.Matches(pc,Bootstrap.EditorHash),"negative digest check");
        var reopened=new Profile{LocationFile=profile.LocationFile,IsRunning=()=>false};
        reopened.Scan();
        Assert(reopened.Installed && reopened.Root==profile.Root && reopened.Editor==profile.Editor,"rediscovery");
        profile=reopened;
        profile.Programs=Path.Combine(temp,"Shortcuts");
        Assert(profile.Installed && !profile.MissingManager,"installed");
        Bootstrap.Install(profile,"update-full",(n,t)=>{});
        profile.Scan();
        Assert(profile.SameVersion && !profile.IsAppearance && target()==profile.Starter,"switch to full");
        Assert(Bootstrap.Matches(profile.Starter,profile.StarterHash),"rebuilt launcher");
        Bootstrap.Install(profile,"uninstall",(n,t)=>{});
        Assert(target()==profile.Editor && !File.Exists(profile.Starter),"shortcut restored");
        Assert(linkProperty("IconLocation")==profile.Editor+",0","shortcut icon restored");
        Assert(File.Exists(pc) && File.Exists(profile.Editor),"preserve editor and manager");
        profile.Scan();
        Assert(!profile.Installed && profile.Need==Requirement.Ready && profile.Root==Path.GetDirectoryName(Path.GetDirectoryName(pc)),"reuse after restore");

        string other=Directory.CreateDirectory(Path.Combine(temp,"existing")).FullName;
        var existing=new Profile{Root=other,IsRunning=()=>false,Programs=profile.Programs,
            PortableDir=Path.Combine(temp,"should-not-exist")};
        string oldSession=Path.Combine(Directory.CreateDirectory(Path.Combine(other,"Local")).FullName,
            "Session.sublime_session");
        File.WriteAllText(oldSession,"existing session");
        existing.Evaluate(22621,false,true);
        Assert(existing.Need==Requirement.Packages,"editor exists");
        Bootstrap.Install(existing,"full",(n,t)=>{});
        Assert(File.ReadAllText(oldSession)=="existing session","preserve existing session");
        Assert(!Directory.Exists(existing.PortableDir),"duplicate editor");
        Assert(Bootstrap.Matches(Path.Combine(other,Bootstrap.ManagerFile),Bootstrap.ManagerHash),"manager only");
        Bootstrap.Install(existing,"uninstall",(n,t)=>{});
        string conflict=Path.Combine(temp,"conflict");
        string custom=Path.Combine(conflict,"Packages","User","CompactWindowFrame.py");
        Directory.CreateDirectory(Path.GetDirectoryName(custom));
        File.WriteAllText(custom,"custom");
        existing.Root=conflict;
        existing.Evaluate(22621,false,true);
        bool stopped=false;
        try{Bootstrap.Install(existing,"appearance",(n,t)=>{});}
        catch(InvalidOperationException){stopped=true;}
        Assert(stopped && File.ReadAllText(custom)=="custom" &&
            !File.Exists(Path.Combine(conflict,Bootstrap.ManagerFile)),"failed setup rollback");
        profile.Evaluate(22621,false,true);
        var timestamp=File.GetLastWriteTimeUtc(pc);
        Bootstrap.Install(profile,"appearance",(n,t)=>{});
        Assert(timestamp==File.GetLastWriteTimeUtc(pc),"existing manager changed");
        Assert(target()==profile.Starter && profile.LaunchPath==profile.Starter,"shortcut on reinstall");
        Assert(linkProperty("IconLocation")==profile.Starter+",0","shortcut icon on reinstall");
        Console.WriteLine("Fresh, restore, manager-only and reuse passed: "+profile.Editor);
    }
}
