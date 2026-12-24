using System;
using System.Diagnostics;
using System.IO;
using MirageSetup;

// Optional integration checks use real HTTPS downloads in a private data root.
// No editor is launched, and no shortcut or configuration leaves this directory.
internal static class BootstrapChecks
{
    static void Assert(bool value,string name){if(!value)throw new Exception(name);}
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
        Assert(Bootstrap.Matches(pc,Bootstrap.ManagerHash),"Package Control");
        Assert(File.Exists(Path.Combine(profile.Programs,"Sublime Text (Mirage).lnk")),"shortcut");
        Assert(!Bootstrap.Matches(pc,Bootstrap.EditorHash),"negative digest check");
        var reopened=new Profile{LocationFile=profile.LocationFile,IsRunning=()=>false};
        reopened.Scan();
        Assert(reopened.Installed && reopened.Root==profile.Root && reopened.Editor==profile.Editor,"rediscovery");
        profile=reopened;
        profile.Programs=Path.Combine(temp,"Shortcuts");
        Assert(profile.Installed && !profile.MissingManager,"installed");
        Bootstrap.Install(profile,"uninstall",(n,t)=>{});
        Assert(File.Exists(pc) && File.Exists(profile.Editor),"preserve editor and manager");
        profile.Scan();
        Assert(!profile.Installed && profile.Need==Requirement.Ready && profile.Root==Path.GetDirectoryName(Path.GetDirectoryName(pc)),"reuse after restore");

        string other=Directory.CreateDirectory(Path.Combine(temp,"existing")).FullName;
        var existing=new Profile{Root=other,IsRunning=()=>false,PortableDir=Path.Combine(temp,"should-not-exist")};
        existing.Evaluate(22621,false,true);
        Assert(existing.Need==Requirement.Packages,"editor exists");
        Bootstrap.Install(existing,"full",(n,t)=>{});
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
        Console.WriteLine("Fresh, restore, manager-only and reuse passed: "+profile.Editor);
    }
}
