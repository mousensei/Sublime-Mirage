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
    static void Frame(MirageWindow window)
    {
        Check(window.Handle!=IntPtr.Zero && window.FrameApplied,"Windows rejected title bar colors");
    }
    static void DialogPicture(MirageDialog dialog,string name)
    {
        Frame(dialog);
        using(var bmp=new Bitmap(dialog.ClientSize.Width,dialog.ClientSize.Height))
        using(var g=Graphics.FromImage(bmp)){
            g.Clear(dialog.BackColor);
            var paint=dialog.GetType().GetMethod("OnPaint",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            paint.Invoke(dialog,new object[]{new PaintEventArgs(g,dialog.ClientRectangle)});
            g.ResetTransform();
            foreach(Control child in dialog.Controls){
                var button=child as Choice;
                if(button!=null && button.Kind=="folder" && button.Text=="")continue;
                child.DrawToBitmap(bmp,child.Bounds);
            }
            bmp.Save(Path.Combine(Out,name+".png"),ImageFormat.Png);
        }
    }
    static void Click(FirstRunPrompt prompt,string kind)
    {
        // PerformClick skips hidden controls. Invoke their real handlers off-screen.
        foreach(Choice button in prompt.Controls){
            if(button.Kind!=kind)continue;
            var method=typeof(Choice).GetMethod("OnClick",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            method.Invoke(button,new object[]{EventArgs.Empty});
            return;
        }
        throw new Exception("missing first-run button: "+kind);
    }
    static void DialogChecks(float scale,string suffix)
    {
        var fixture=Directory.CreateDirectory(Path.Combine(Out,"picker")).FullName;
        foreach(var name in new[]{"Cache","Installed Packages","Lib","Local","Log","Packages","测试目录"})
            Directory.CreateDirectory(Path.Combine(fixture,name));
        using(var picker=new DirectoryPicker(fixture,scale)){
            Check(picker.rows[0].Text=="Cache","first folder");
            picker.address.Text=@"D:\Sublime Text\Data";
            DialogPicture(picker,"picker"+suffix);
            picker.Turn(1);
            Check(picker.rows[0].Text=="测试目录","paging");
            picker.address.Text=Path.Combine(fixture,"missing");
            picker.Confirm();
            Check(picker.DialogResult==DialogResult.None,"invalid path");
            picker.Navigate("");
            Check(picker.rows[0].Text.EndsWith(@":\"),"drives");
            picker.address.Text="\""+fixture+"\\\"";
            picker.Confirm();
            Check(picker.SelectedPath==fixture && picker.DialogResult==DialogResult.OK,"quoted path");
        }
        using(var picker=new DirectoryPicker(Path.Combine(fixture,Profile.PortableName),scale,true)){
            Check(picker.rows[0].Text.EndsWith(@":\"),"install drive list");
            Check(!String.IsNullOrEmpty(picker.rows[0].Description),"drive space or status");
            DialogPicture(picker,"drives"+suffix);
            picker.SetListing("",new[]{@"C:\",@"D:\",@"E:\",@"F:\",@"G:\",@"H:\",@"I:\"});
            picker.Turn(1);
            Check(picker.rows[0].Text==@"H:\" && picker.rows[1].Text==@"I:\" &&
                picker.rows[2].Text=="","multiple drive pages");
            picker.Turn(-1);
            Check(picker.rows[0].Text==@"C:\","first drive page");
            picker.address.Text=Path.GetPathRoot(fixture);
            picker.folderName.Text="Mirage-"+Path.GetRandomFileName();
            picker.Confirm();
            Check(picker.SelectedPath==Path.Combine(Path.GetPathRoot(fixture),picker.folderName.Text),
                "install at drive root");
        }
        using(var picker=new DirectoryPicker(Path.Combine(fixture,Profile.PortableName),scale,true)){
            picker.Navigate(fixture);
            foreach(var name in new[]{"..","Packages","bad:name","NUL","name.",@"a\b"}){
                picker.folderName.Text=name;
                picker.Confirm();
                Check(picker.DialogResult==DialogResult.None,"reject folder "+name);
            }
            picker.folderName.Text="我的编辑器 4";
            picker.Confirm();
            Check(picker.SelectedPath==Path.Combine(fixture,"我的编辑器 4") &&
                picker.DialogResult==DialogResult.OK && !Directory.Exists(picker.SelectedPath),"new folder");
        }
        using(var notice=new Notice("安装程序已打开","请切换回原窗口继续操作。",scale))
            DialogPicture(notice,"notice"+suffix);
        using(var prompt=new RepairPrompt(@"D:\Sublime Text\Sublime Text (Mirage)\sublime_text.exe",scale))
            DialogPicture(prompt,"repair"+suffix);
        using(var prompt=new FirstRunPrompt(true,true,scale)){
            DialogPicture(prompt,"first-run"+suffix);
            Click(prompt,"primary");
            Check(prompt.DialogResult==DialogResult.OK && prompt.EnableLauncher,"launch with file launcher by default");
        }
        using(var prompt=new FirstRunPrompt(true,false,scale)){
            Click(prompt,"primary");
            Check(prompt.EnableLauncher,"finish without starting editor still enables file launcher");
        }
        using(var prompt=new FirstRunPrompt(true,true,scale)){
            Click(prompt,"back");
            Check(prompt.DialogResult==DialogResult.No && prompt.EnableLauncher,"start later saves the default");
        }
        foreach(string action in new[]{"primary","back"}){
            using(var prompt=new FirstRunPrompt(true,true,scale)){
                Click(prompt,"check");
                Click(prompt,action);
                Check(!prompt.EnableLauncher,"respect file launcher opt-out");
            }
        }
        using(var prompt=new FirstRunPrompt(true,true,scale)){
            prompt.DialogResult=DialogResult.Cancel;
            Check(!prompt.EnableLauncher,"dismissal does not change the open command");
        }
        using(var prompt=new FirstRunPrompt(false,true,scale)){
            DialogPicture(prompt,"first-run-simple"+suffix);
            Click(prompt,"primary");
            Check(!prompt.EnableLauncher,"skip unsupported commands");
        }
    }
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
                    (c==form.repair && form.page!=ScreenMode.Restore) ||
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
        DialogChecks(1f,"");
        DialogChecks(1.5f,"-large");
        var data=new Profile{Need=Requirement.Ready};
        using(var win=new Setup(data,1f)){
            Frame(win);
            Picture(win,"configured");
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
        using(var win=new Setup(data,1f))Picture(win,"installer");
        using(var win=new Setup(data,1.5f)){
            Frame(win);
            Check(win.primary.Text=="下载并安装" && win.launch.Selected,"one-click UI");
            Check(win.change.Text=="更改位置","fresh install picker");
            Picture(win,"large");
            string destination=Path.Combine(Out,"新的目录 "+Path.GetRandomFileName());
            data.SelectInstall(destination);
            data.IsRunning=()=>false;
            data.Scan();
            win.RefreshStatus();
            Check(data.Need==Requirement.Editor && data.Root==Path.Combine(destination,"Data"),
                "manual destination survives scan");
            Picture(win,"custom");
            Directory.CreateDirectory(data.PortableDir);
            data.Scan();
            Check(!data.CanProceed && data.Need==Requirement.Occupied,"destination appeared after selection");
            Directory.Delete(data.PortableDir);
            data.Scan();
            win.SetPage(ScreenMode.Help);Picture(win,"details");
        }
        data=new Profile();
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
            if(data.Installed){
                string settings=File.ReadAllText(prefs);
                Check(settings.Contains("\"theme\": \"ayu-mirage.sublime-theme\"") &&
                    settings.Contains("\"color_scheme\": \"ayu-mirage.sublime-color-scheme\""),"offline theme settings");
                string ui=File.ReadAllText(Path.Combine(Path.GetDirectoryName(prefs),"MirageWindow.sublime-settings"));
                Check(ui.Contains("\"status_bar\": false") && ui.Contains("\"minimap\": false"),"minimal window");
                using(var stream=File.OpenRead(Path.Combine(folder,@"Installed Packages\ayu.sublime-package")))
                using(var zip=new System.IO.Compression.ZipArchive(stream))
                    Check(zip.GetEntry("ayu-mirage.sublime-theme")!=null && zip.GetEntry("LICENSE")!=null &&
                        zip.GetEntry("ayu-mirage.sublime-color-scheme")!=null,"Ayu theme and license");
                Check(settings.Contains("\"close_windows_when_empty\": true"),"last tab closes window");
                Check(settings.Contains("\"hot_exit\": \"disabled\""),"no session restore");
                Check(settings.Contains("\"hot_exit_projects\": false"),"prompt for project changes");
            }
            Check(step==100 && events>30,"progress");
            Check(File.Exists(Path.Combine(folder,"Packages","User","LSP.sublime-settings"))==(mode=="full"),"preset");
            string userDir=Path.GetDirectoryName(prefs);
            Check(File.Exists(Path.Combine(userDir,"LSP-ruff.sublime-settings"))==(mode=="full"),"Ruff profile");
            string keymap=Path.Combine(userDir,"Default (Windows).sublime-keymap");
            Check((File.Exists(keymap) && File.ReadAllText(keymap).Contains("ctrl+alt+l"))==(mode=="full"),"format key");
            Check((File.Exists(keymap) && File.ReadAllText(keymap).Contains("alt+/"))==(mode=="full"),"completion key");
            foreach (string plugin in new[]{"MirageRoundEnd.py","MirageSavePrompt.py","MirageLauncher.py",
                                            @"CompactFrameSupport\MirageOpen.cs",@"CompactFrameSupport\launcher.py",
                                            @"CompactFrameSupport\Mirage.ico"})
                Check(File.Exists(Path.Combine(userDir,plugin))==data.Installed,plugin);
            if(!data.Installed)Check(File.ReadAllText(prefs)==original,"rollback");
            Console.WriteLine("Passed "+mode+" with "+events+" progress reports");
        }
    }
}
