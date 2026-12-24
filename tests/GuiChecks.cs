using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Windows.Forms;
using MirageSetup;

class GuiChecks
{
    static string Out;
    static void Check(bool value,string note) { if(!value)throw new Exception(note); }
    static void Picture(Setup form,string file)
    {
        // Render the actual client and controls without displaying a window.
        using(var bmp=new Bitmap(form.ClientSize.Width,form.ClientSize.Height))
        using(var g=Graphics.FromImage(bmp)){
            var method=typeof(Setup).GetMethod("OnPaint",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            method.Invoke(form,new object[]{new PaintEventArgs(g,form.ClientRectangle)});
            g.ResetTransform();
            foreach(Control c in form.Controls){
                bool hidden = form.page==ScreenMode.Progress ||
                    ((c==form.full || c==form.theme) && form.page!=ScreenMode.Select) ||
                    (c==form.help && (form.help.Text=="" || form.page==ScreenMode.Help)) ||
                    (c==form.launch && form.page!=ScreenMode.Select) ||
                    (c==form.change && form.page!=ScreenMode.Select && form.page!=ScreenMode.Restore) ||
                    (c==form.back && form.page==ScreenMode.Done);
                if(!hidden)c.DrawToBitmap(bmp,c.Bounds);
            }
            bmp.Save(Path.Combine(Out,file+".png"),ImageFormat.Png);
        }
    }
    [STAThread]
    static void Main(string[] args){
        System.Net.ServicePointManager.SecurityProtocol=System.Net.SecurityProtocolType.Tls12;
        Out=args[0];
        Application.EnableVisualStyles();
        var data=new Profile{Need=Requirement.Ready};
        using(var win=new Setup(data,1f)){
            Picture(win,"installer");
            win.Choose(true);
            data.Need=Requirement.Packages;data.MissingManager=true;win.RefreshStatus();
            Check(win.primary.Text=="下载并安装","manager-only UI");
            Picture(win,"need");
            win.SetPage(ScreenMode.Help);Picture(win,"guide");
            data.Need=Requirement.Ready;data.MissingManager=false;data.Installed=true;win.RefreshStatus();Picture(win,"restore");
            win.SetPage(ScreenMode.Progress);win.percent=63;win.stage="正在安装主题和窗口助手";Picture(win,"progress");
            win.SetPage(ScreenMode.Done);Picture(win,"done");
        }
        data.Installed=false;
        data.Need=Requirement.Editor;data.MissingManager=true;data.Root=Path.Combine(data.PortableDir,"Data");
        using(var win=new Setup(data,1.5f)){
            Check(win.primary.Text=="下载并安装" && win.launch.Selected,"one-click UI");
            Picture(win,"large");
            win.SetPage(ScreenMode.Help);Picture(win,"details");
        }
        data.Scan();Console.WriteLine("Local check only: "+data.Need);
        if(args.Length<2)return;
        if(args[1]=="network"){BootstrapChecks.Run(Out);return;}
        var folder=Directory.CreateDirectory(Path.Combine(Out,"测试 "+Guid.NewGuid().ToString("N"))).FullName;
        data.PortableDir=Path.Combine(folder,"Empty");data.Root=folder;data.Evaluate(22621,false,false);Check(data.Need==Requirement.Editor,"no editor");
        Directory.CreateDirectory(Path.Combine(folder,"Packages","User"));
        data.Evaluate(22621,false,true);Check(data.Need==Requirement.Packages,"need PC");
        Directory.CreateDirectory(Path.Combine(folder,"Packages","Package Control"));
        data.Evaluate(22621,true,true);Check(data.Need==Requirement.Running,"running");
        data.Evaluate(22621,false,true);Check(data.Need==Requirement.Ready,"ready");
        string prefs=Path.Combine(folder,"Packages","User","Preferences.sublime-settings");
        string original="{/* test */\"font_size\":12,}";
        File.WriteAllText(prefs,original);
        foreach(var mode in new[]{"full","uninstall","appearance","uninstall"}){
            int step=0,events=0;
            Engine.Run(folder,mode,(n,t)=>{Check(n>=step,"regression "+n);step=n;events++;});
            data.Evaluate(22621,false,true);
            Check(data.Installed==(mode!="uninstall"),"backup");
            Check(step==100 && events>30,"progress");
            Check(File.Exists(Path.Combine(folder,"Packages","User","LSP.sublime-settings"))==(mode=="full"),"preset");
            if(!data.Installed)Check(File.ReadAllText(prefs)==original,"rollback");
            Console.WriteLine("Passed "+mode+" with "+events+" progress reports");
        }
    }
}
