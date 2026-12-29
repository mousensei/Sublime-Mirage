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
    static void Click(MirageDialog prompt,string kind)
    {
        // PerformClick skips hidden controls. Invoke their real handlers off-screen.
        foreach(Choice button in prompt.Controls){
            if(button.Kind!=kind)continue;
            var method=typeof(Choice).GetMethod("OnClick",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
            method.Invoke(button,new object[]{EventArgs.Empty});
            return;
        }
        throw new Exception("missing dialog button: "+kind);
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
            // The build directory may be a WSL share. These picker checks only
            // validate a local selection and never create the chosen directory.
            picker.address.Text=Path.GetPathRoot(Environment.SystemDirectory);
            picker.folderName.Text="Mirage-"+Path.GetRandomFileName();
            picker.Confirm();
            Check(picker.SelectedPath==Path.Combine(Path.GetPathRoot(Environment.SystemDirectory),picker.folderName.Text),
                "install at drive root");
        }
        using(var picker=new DirectoryPicker(Path.Combine(fixture,Profile.PortableName),scale,true)){
            string local=Path.GetDirectoryName(Environment.SystemDirectory);
            picker.address.Text=local;
            foreach(var name in new[]{"..",Path.GetFileName(Environment.SystemDirectory),"bad:name","NUL","name.",@"a\b"}){
                picker.folderName.Text=name;
                picker.Confirm();
                Check(picker.DialogResult==DialogResult.None,"reject folder "+name);
            }
            picker.folderName.Text="我的编辑器 4";
            picker.Confirm();
            Check(picker.SelectedPath==Path.Combine(local,"我的编辑器 4") &&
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
                // Visible also depends on the hidden parent; inspect the control's own flag.
                var state=typeof(Control).GetMethod("GetState",System.Reflection.BindingFlags.Instance|
                    System.Reflection.BindingFlags.NonPublic);
                if((bool)state.Invoke(c,new object[]{2}))c.DrawToBitmap(bmp,c.Bounds);
            }
            bmp.Save(Path.Combine(Out,file+".png"),ImageFormat.Png);
        }
    }
    static void ComponentChecks(float scale,string suffix)
    {
        var folder=Directory.CreateDirectory(Path.Combine(Out,"component-profile"+suffix)).FullName;
        var backup=Directory.CreateDirectory(Path.Combine(folder,"Sublime-Mirage-Backup")).FullName;
        File.WriteAllText(Path.Combine(backup,"manifest.json"),"{}");
        var data=new Profile{Root=folder};
        Action<string> read=mode=>{
            File.WriteAllText(Path.Combine(backup,"profile.txt"),mode);
            data.Evaluate(22621,false,true);
        };
        read("1.9.0 full");
        using(var win=new Setup(data,scale)){
            Check(win.InstallMode=="update-light" && !win.components.Enabled,"migrate old full to light");
            Picture(win,"upgrade"+suffix);
            read(Profile.ReleaseVersion+" appearance");win.RefreshStatus();
            Check(!win.components.Enabled && win.InstallMode=="update-appearance","appearance owns no tools");
            read(Profile.ReleaseVersion+" full");win.RefreshStatus();
            Check(win.components.Enabled && data.HasLsp && win.InstallMode=="update-full","retain optional LSP");
            Check(data.LspAction=="update-light","disable optional LSP");
            read(Profile.ReleaseVersion+" light");win.RefreshStatus();
            Check(data.CanProceed && !data.HasLsp && win.components.Enabled &&
                win.InstallMode=="update-light" && data.LspAction=="update-full","light without LSP");
            data.Root=Profile.DefaultRoot;  // Keep the temporary test path out of documentation screenshots.
            Picture(win,"manage-light"+suffix);
            data.Root=folder;
            string rows="ruff\tRuff\t0.15.2\texternal\t-\tC:\\工具\\ruff.exe\n"+
                "biome\tBiome\t2.4.0 → 2.6.12\tupdate\t占用 104.8 MB，下载 34.2 MB\thttps://registry.npmjs.org/biome\n"+
                "clang-format\tclang-format\t23.1.8\tmanaged\t12.1 MB\thttps://pypi.org/\n"+
                "prettier\tPrettier\t3.10.3\tmissing\t3.2 MB\thttps://registry.npmjs.org/prettier\n"+
                "sql-formatter\tsql-formatter\t15.10.1\tmissing\t548 KB\thttps://registry.npmjs.org/sql-formatter\n"+
                "prettier-xml\tPrettier XML\t3.4.2\tmissing\t14 KB\thttps://registry.npmjs.org/@prettier/plugin-xml\n";
            var tools=ToolInfo.Parse(rows);
            win.ShowComponents(tools);
            Check(win.page==ScreenMode.Components && win.primary.Text=="返回管理","component page");
            int rowCount=0;
            foreach(Control child in win.Controls){
                var row=child as Choice;
                if(row!=null && row.Kind=="component"){
                    Check(row.Bottom<win.primary.Top && row.Width==win.light.Width,"row alignment");
                    rowCount++;
                }
            }
            Check(rowCount==7,"LSP and all six formatters");
            Picture(win,"components"+suffix);
            Check(tools.Length==6 && !tools[0].CanInstall && !tools[0].CanRemove,"external path is read-only");
            Check(tools[1].CanRemove && tools[1].CanInstall && tools[1].Languages.Contains("TypeScript"),"shared tool");
            Check(!tools[5].CanRemove && tools[5].Dependencies.Contains("Node.js 18"),"dependencies before download");
            using(var prompt=new ComponentPrompt(tools[1],scale)){
                Check(prompt.AcceptButton==prompt.CancelButton,"safe default");
                DialogPicture(prompt,"update-tool"+suffix);
                Click(prompt,"restore");
                Check(prompt.DialogResult==DialogResult.No,"explicit removal");
            }
            using(var prompt=new ComponentPrompt(tools[5],scale)){
                DialogPicture(prompt,"install-tool"+suffix);
                Click(prompt,"back");
                Check(prompt.DialogResult==DialogResult.Cancel,"cancel without download");
            }
            using(var prompt=new ComponentPrompt(tools[2],scale)){
                Click(prompt,"primary");
                Check(prompt.DialogResult==DialogResult.OK,"reinstall managed tool");
            }
            using(var prompt=new ComponentPrompt(tools[0],scale)){
                Check(prompt.Controls.Count==1,"external tools have no actions");
                DialogPicture(prompt,"external-tool"+suffix);
            }
            using(var prompt=new ComponentPrompt(false,scale)){
                DialogPicture(prompt,"enable-lsp"+suffix);
                Click(prompt,"primary");
                Check(prompt.DialogResult==DialogResult.OK,"enable LSP");
            }
            bool invalidId=false;
            try{Engine.Run(folder,"tool-install",(n,t)=>{},null,"ruff --data other");}
            catch(ArgumentException){invalidId=true;}
            Check(invalidId,"validate tool ID before running the installer");
            foreach(string invalid in new[]{"malformed","ruff --data other\tRuff\t1\tmissing\t10\tURL","ruff\tRuff\t1\tunknown\t10\tURL"}){
                bool stopped=false;
                try{ToolInfo.Parse(invalid);}catch(InvalidDataException){stopped=true;}
                Check(stopped,"invalid tool row");
            }
            read(Profile.ReleaseVersion+" bogus");
            Check(!data.CanProceed,"unknown installed mode");
        }
    }
    [STAThread]
    static void Main(string[] args){
        System.Net.ServicePointManager.SecurityProtocol=System.Net.SecurityProtocolType.Tls12;
        Out=args[0];
        Application.EnableVisualStyles();
        ComponentChecks(1f,"");
        ComponentChecks(1.5f,"-large");
        DialogChecks(1f,"");
        DialogChecks(1.5f,"-large");
        var data=new Profile{Need=Requirement.Ready};
        using(var win=new Setup(data,1f)){
            Frame(win);
            Check(win.InstallMode=="light" && win.light.Selected && win.light.Text.Contains("推荐"),"light default");
            Picture(win,"configured");
            win.Choose(true);
            data.Need=Requirement.Packages;data.MissingManager=true;win.RefreshStatus();
            Check(win.primary.Text=="下载并安装","manager-only UI");
            Picture(win,"need");
            win.SetPage(ScreenMode.Help);Picture(win,"guide");
            data.Need=Requirement.Ready;data.MissingManager=false;data.Installed=true;
            data.Editor="sublime_text.exe";
            win.RefreshStatus();
            Check(win.page==ScreenMode.Manage && win.primary.Text=="立即更新","legacy maintenance");
            Check(win.switchMode.Width==win.repair.Width && win.repair.Width==win.remove.Width &&
                win.repair.Left-win.switchMode.Right==win.remove.Left-win.repair.Right &&
                win.repair.Left>win.switchMode.Right,"even maintenance buttons");
            Picture(win,"manage");
            using(var large=new Setup(data,1.5f))Picture(large,"manage-large");
            data.Editor=null;
            win.RefreshStatus();
            Check(win.switchMode.Width==win.remove.Width && win.remove.Left-win.switchMode.Right==10 &&
                win.remove.Right==822,"two maintenance buttons");
            Picture(win,"manage-pair");
            data.Editor="sublime_text.exe";
            win.RefreshStatus();
            Check(win.switchMode.Width==win.repair.Width,"repair button restored");
            win.Choose(true);win.SetPage(ScreenMode.Select);Picture(win,"switch");
            Check(win.primary.Text=="更新并切换" && win.primary.Enabled,"switch");
            win.Choose(false);
            Check(!win.primary.Enabled,"no-op switch");
            win.SetPage(ScreenMode.Restore);Picture(win,"restore");
            Check(win.AcceptButton==win.back,"safe restore default");
            data.InstalledVersion=new Version(9,0,0);
            win.RefreshStatus();
            Check(win.primary.Text=="重新检测" && !win.switchMode.Enabled,"no downgrade");
            data.InstalledVersion=null;data.Editor=null;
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
        data.Evaluate(22621,false,true);
        using(var win=new Setup(data,1f)){
            Check(!win.appearance && win.light.Text.Contains("推荐"),"existing profile recommendation");
            Picture(win,"existing");
        }
        string backup=Path.Combine(folder,"Sublime-Mirage-Backup");
        foreach(var mode in new[]{"light","update-full","update-light","update-appearance","update-light","uninstall","full","uninstall","appearance","uninstall"}){
            bool full=mode.EndsWith("full"),reading=full || mode.EndsWith("light");
            int step=0,events=0;
            Engine.Run(folder,mode,(n,t)=>{Check(n>=step,"regression "+n);step=n;events++;});
            data.Evaluate(22621,false,true);
            Check(data.Installed==(mode!="uninstall"),"backup");
            if(mode=="light"){
                var tools=ToolInfo.Parse(Engine.Run(folder,"tools",(n,t)=>{}));
                Check(tools.Length==6,"bundled formatter catalog");
                string conflict=Path.Combine(Path.GetDirectoryName(prefs),"MirageEnvironment.py");
                File.WriteAllText(conflict,"# private override");
                string before=File.ReadAllText(prefs);
                bool stopped=false;
                try{Engine.Run(folder,"update-full",(n,t)=>{});}
                catch(InvalidOperationException ex){stopped=ex.Message.Contains("同名自定义文件");}
                Check(stopped && File.ReadAllText(conflict)=="# private override" &&
                    File.ReadAllText(prefs)==before,"failed LSP enable preserves personal files");
                File.Delete(conflict);
            }
            if(data.Installed){
                Check(data.SameVersion && data.IsAppearance==!reading && data.HasLsp==full,"profile info");
                using(var win=new Setup(data,1f)){
                    Check(win.primary.Text=="修复安装" && win.appearance==!reading,"repair");
                    if(full)Picture(win,"maintenance");
                }
                if(mode=="full" || mode=="appearance"){
                    // Legacy backups had no profile.txt. Detect the mode from managed files.
                    File.Delete(Path.Combine(backup,"profile.txt"));
                    data.Evaluate(22621,false,true);
                    Check(data.InstalledVersion==null && data.IsAppearance==!full,"legacy mode");
                }
                string settings=File.ReadAllText(prefs);
                Check(settings.Contains("\"theme\": \"ayu-mirage.sublime-theme\"") &&
                    settings.Contains("\"color_scheme\": \"ayu-mirage.sublime-color-scheme\""),"offline theme settings");
                string ui=File.ReadAllText(Path.Combine(Path.GetDirectoryName(prefs),"MirageWindow.sublime-settings"));
                Check(ui.Contains("\"status_bar\": false") && ui.Contains("\"minimap\": false"),"minimal window");
                using(var stream=File.OpenRead(Path.Combine(folder,@"Installed Packages\ayu.sublime-package")))
                using(var zip=new System.IO.Compression.ZipArchive(stream))
                    Check(zip.GetEntry("ayu-mirage.sublime-theme")!=null && zip.GetEntry("LICENSE")!=null &&
                        zip.GetEntry("ayu-mirage.sublime-color-scheme")!=null,"Ayu theme and license");
                Check(settings.Contains("\"close_windows_when_empty\": true")==reading,"last tab closes window");
                Check(settings.Contains("\"hot_exit\": \"disabled\"")==reading,"no session restore");
                Check(settings.Contains("\"hot_exit_projects\": false")==reading,"prompt for project changes");
            }
            Check(step==100 && events>30,"progress");
            Check(File.Exists(Path.Combine(folder,"Packages","User","LSP.sublime-settings"))==full,"preset");
            string userDir=Path.GetDirectoryName(prefs);
            Check(File.Exists(Path.Combine(userDir,"LSP-ruff.sublime-settings"))==full,"Ruff profile");
            string keymap=Path.Combine(userDir,"Default (Windows).sublime-keymap");
            Check((File.Exists(keymap) && File.ReadAllText(keymap).Contains("ctrl+alt+l"))==reading,"format key");
            Check((File.Exists(keymap) && File.ReadAllText(keymap).Contains("alt+/"))==reading,"completion key");
            foreach (string plugin in new[]{"MirageRoundEnd.py","MirageSavePrompt.py","MirageLauncher.py",
                                            @"CompactFrameSupport\MirageOpen.cs",@"CompactFrameSupport\launcher.py",
                                            @"CompactFrameSupport\Mirage.ico"})
                Check(File.Exists(Path.Combine(userDir,plugin))==data.Installed,plugin);
            foreach (string plugin in new[]{"MirageEnvironment.py","MirageEnvironment.sublime-commands",
                                            @"CompactFrameSupport\mirage_wsl.py",@"CompactFrameSupport\Main.sublime-menu"})
                Check(File.Exists(Path.Combine(userDir,plugin))==full,plugin);
            foreach(string plugin in new[]{"MirageFormat.py","MirageReading.py",@"CompactFrameSupport\mirage_tools.py"})
                Check(File.Exists(Path.Combine(userDir,plugin))==reading,plugin);
            if(reading)Check(File.ReadAllText(keymap).Contains("mirage_format"),"independent formatting");
            if(!data.Installed)Check(File.ReadAllText(prefs)==original,"rollback");
            Console.WriteLine("Passed "+mode+" with "+events+" progress reports");
        }
        string keys=Path.Combine(Path.GetDirectoryName(prefs),"Default (Windows).sublime-keymap");
        string personal=@"[{""keys"":[""ctrl+alt+l""],""command"":""my_command""}]";
        File.WriteAllText(keys,personal);
        var warnings=Engine.Run(folder,"light",(n,t)=>{});
        Check(warnings.Contains("保留原有快捷键") && File.ReadAllText(keys).Contains("my_command")
            && !File.ReadAllText(keys).Contains("mirage_format"),"shortcut conflict");
        Engine.Run(folder,"uninstall",(n,t)=>{});
        Check(File.ReadAllText(keys)==personal && File.ReadAllText(prefs)==original,"personal settings restored");
    }
}
