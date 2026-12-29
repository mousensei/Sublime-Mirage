using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly:AssemblyTitle("Sublime Mirage 安装程序")]
[assembly:AssemblyProduct("Sublime Mirage")]
[assembly:AssemblyVersion("2.0.0.0")]
[assembly:AssemblyFileVersion("2.0.0.0")]

namespace MirageSetup
{
    internal enum ScreenMode { Select, Manage, Components, Restore, Progress, Done, Error, Help }

    internal sealed partial class Setup : MirageWindow
    {
        readonly Profile profile;
        readonly float scale;
        internal Choice light,theme,components,primary,back,change,help,launch,repair,switchMode,remove;
        internal ScreenMode page;
        internal bool appearance,restoring,started;
        internal string message="",stage="";
        internal int percent;
        string status, action, selectionRoot;
        bool maintaining;

        int Px(int n){return (int)Math.Round(n*scale);}
        internal Setup(Profile data,float factor)
        {
            profile=data;
            scale=factor;
            AutoScaleMode=AutoScaleMode.None;
            Text="Sublime Mirage 安装程序";
            // ExtractAssociatedIcon rejects UNC paths, including WSL shares.
            if(!new Uri(Application.ExecutablePath).IsUnc)
                Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            StartPosition=FormStartPosition.CenterScreen;
            FormBorderStyle=FormBorderStyle.FixedSingle;
            MaximizeBox=false; DoubleBuffered=true;
            ClientSize=new Size(Px(860),Px(536));
            BackColor=Art.Bg;
            light=Add("mode","轻量体验","",322,105,500,82,()=>Choose(false));
            theme=Add("theme","仅外观","应用全部外观美化，保留原有编辑习惯和语言服务设置",322,198,500,82,()=>Choose(true));
            help=Add("link","","",701,332,121,32,HelpClick);
            change=Add("link","更改目录","",728,376,94,32,ChangeFolder);
            switchMode=Add("switch","切换安装模式","",322,256,160,42,()=>{
                Choose(!profile.IsAppearance);
                SetPage(ScreenMode.Select);
            });
            components=Add("back","可选组件","管理格式化工具和 LSP",696,122,108,36,OpenComponents);
            repair=Add("repair","修复双击打开","",492,256,160,42,RepairOpening);
            remove=Add("restore","卸载并还原","",662,256,160,42,()=>SetPage(ScreenMode.Restore));
            launch=Add("check","完成后启动 Sublime Text","自动打开编辑器，联网安装插件",319,462,230,41,ToggleLaunch);
            launch.AccessibleRole=AccessibleRole.CheckButton;
            ToggleLaunch();
            back=Add("back","取消","",558,461,100,43,GoBack);
            primary=Add("primary","开始安装","",670,461,152,43,Next);
            AcceptButton=primary;
            KeyPreview=true;
            KeyDown+=(s,e)=>{
                if(e.KeyCode==Keys.Escape){GoBack();e.Handled=true;}
            };
            FormClosing+=(s,e)=>{if(page==ScreenMode.Progress && e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
            RefreshStatus();
        }

        Choice Add(string kind,string title,string description,int x,int y,int w,int h,Action run)
        {
            var b=new Choice(kind,title,description,scale);
            b.SetBounds(Px(x),Px(y),Px(w),Px(h));
            b.Click+=(s,e)=>run();
            Controls.Add(b);
            return b;
        }

        internal void Choose(bool value)
        {
            appearance=value;
            light.Selected=!value; theme.Selected=value;
            light.AccessibleName=light.Text+(!value?"，已选":"");
            theme.AccessibleName=theme.Text+(value?"，已选":"");
            if(profile.Installed && page==ScreenMode.Select)UpdatePrimary();
            Invalidate(true);
        }

        internal void ToggleLaunch()
        {
            launch.Selected=!launch.Selected;
            launch.AccessibleName=launch.Text+(launch.Selected?"，已选":"，未选");
            launch.Invalidate();
        }

        internal void RefreshStatus()
        {
            change.Text=change.AccessibleName=profile.ChoosingInstall?"更改位置":"更改目录";
            switch(profile.Need){
                case Requirement.Editor:status="将安装 Sublime Text 4 便携版和 Package Control"; action="安装详情";break;
                case Requirement.Profile:status="将初始化 Sublime Text 配置目录";action="";break;
                case Requirement.Packages:status="已找到编辑器，将自动安装 Package Control";action="安装详情";break;
                case Requirement.Occupied:status="安装目录已被占用，请更改位置或选择已有配置";action="";break;
                case Requirement.Windows:status="此版本需要 Windows 11 x64"; action="";break;
                case Requirement.Incomplete:status="安装记录不完整，请检查备份目录";action="";break;
                case Requirement.Running:status="请保存文件并退出所有 Sublime Text 窗口";action="";break;
                default:status=profile.Installed?"已找到安装记录和配置备份":"Sublime Text 配置和 Package Control 已就绪";action="";break;
            }
            light.Text=profile.Installed?(profile.IsAppearance?"轻量体验":profile.ModeLabel+"  ·  当前"):"轻量体验  ·  推荐";
            light.Description=light.AccessibleDescription=profile.HasLsp?
                "已启用语言服务。切换到仅外观时关闭 Mirage 管理的 LSP":"专注阅读、手动补全与格式化，默认不启用 LSP";
            theme.Text=profile.Installed && profile.IsAppearance?"仅外观  ·  当前":"仅外观";
            if(profile.Installed || selectionRoot!=profile.Root){
                selectionRoot=profile.Root;
                Choose(profile.Installed && profile.IsAppearance);
            }
            if(profile.Newer)status="已安装更高版本，请使用对应版本的安装程序。";
            SetPage(profile.Installed?ScreenMode.Manage:ScreenMode.Select);
        }

        internal void SetPage(ScreenMode next)
        {
            page=next;
            bool manage=page==ScreenMode.Manage;
            bool home=page==ScreenMode.Select || manage || page==ScreenMode.Restore;
            light.Visible=theme.Visible=page==ScreenMode.Select;
            change.Visible=home && (!profile.Installed || manage);
            bool canRepair=profile.Editor!=null;
            repair.Visible=manage && canRepair;
            components.Visible=manage && profile.SameVersion && !profile.IsAppearance;
            components.Enabled=profile.CanManageComponents;
            foreach(var row in componentRows)row.Visible=page==ScreenMode.Components;
            if(manage){
                switchMode.Width=Px(canRepair?160:245);
                remove.Width=switchMode.Width;
                remove.Left=Px(822)-remove.Width;
            }
            switchMode.Visible=remove.Visible=manage;
            switchMode.Enabled=remove.Enabled=repair.Enabled=profile.CanProceed && !profile.Newer;
            launch.Visible=page==ScreenMode.Select && !profile.Installed && (profile.Editor!=null || profile.Need==Requirement.Editor);
            help.Visible=home && action!="";
            help.Text=help.AccessibleName=action;
            back.Visible=home || page==ScreenMode.Error || page==ScreenMode.Help;
            back.Text=back.AccessibleName=profile.Installed && home && !manage?"返回":"取消";
            primary.Visible=page!=ScreenMode.Progress;
            UpdatePrimary();
            if(primary.Visible && primary.Enabled && page!=ScreenMode.Restore)primary.Focus();
            else if(back.Visible)back.Focus();
            AcceptButton=page==ScreenMode.Restore?back:primary;
            Invalidate(true);
        }

        void UpdatePrimary()
        {
            string label="完成";
            bool selecting=page==ScreenMode.Select && profile.Installed;
            primary.Enabled=true;
            if(page==ScreenMode.Select || page==ScreenMode.Restore || page==ScreenMode.Manage){
                if(!profile.CanProceed || profile.Newer)label="重新检测";
                else if(page==ScreenMode.Restore)label="确认还原";
                else if(selecting){
                    label=profile.SameVersion?"确认切换":"更新并切换";
                    primary.Enabled=appearance!=profile.IsAppearance;
                }else if(profile.Installed)label=profile.SameVersion?"修复安装":"立即更新";
                else label=profile.MissingManager?"下载并安装":"开始安装";
            }
            if(page==ScreenMode.Error || page==ScreenMode.Help)label="返回并检测";
            if(page==ScreenMode.Components)label="返回管理";
            primary.Text=primary.AccessibleName=label;
        }

        void Rescan()
        {
            try{profile.Scan();RefreshStatus();}
            catch(Exception ex){Failure(ex);}
        }

        void GoBack()
        {
            if(page==ScreenMode.Progress)return;
            if(page==ScreenMode.Help || page==ScreenMode.Error || page==ScreenMode.Components ||
                (profile.Installed && (page==ScreenMode.Select || page==ScreenMode.Restore))){ Rescan();return; }
            Close();
        }

        void HelpClick()
        {
            SetPage(ScreenMode.Help);
        }

        void ChangeFolder()
        {
            bool install=profile.ChoosingInstall;
            while(true){
                using(var browse=new DirectoryPicker(install?profile.PortableDir:profile.Root,scale,install)){
                    var result=browse.ShowDialog(this);
                    if(result==DialogResult.Retry){install=!install;continue;}
                    if(result!=DialogResult.OK)return;
                    string candidate=browse.SelectedPath;
                    if(install){
                        profile.SelectInstall(candidate);
                        Rescan();return;
                    }
                    if(File.Exists(Path.Combine(candidate,Bootstrap.EditorFile)))
                        candidate=Directory.Exists(Path.Combine(candidate,"Data")) ?
                            Path.Combine(candidate,"Data") : Profile.DefaultRoot;
                    bool portable=Path.GetFileName(candidate).Equals("Data",StringComparison.OrdinalIgnoreCase)
                        && File.Exists(Path.Combine(Path.GetDirectoryName(candidate) ?? candidate,Bootstrap.EditorFile));
                    if(!portable && !candidate.Equals(Profile.DefaultRoot,StringComparison.OrdinalIgnoreCase)
                            && !Directory.Exists(Path.Combine(candidate,"Packages"))){
                        message="请选择包含 Packages 的数据目录。便携版通常使用安装目录下的 Data 文件夹。";
                        SetPage(ScreenMode.Error);return;
                    }
                    profile.SelectProfile(candidate);
                    Rescan();return;
                }
            }
        }

        void Failure(Exception error)
        {
            message=error.Message;
            SetPage(ScreenMode.Error);
        }

        // A failed or declined repair must never invalidate a completed install.
        void RepairOpening()
        {
            bool standalone=page==ScreenMode.Manage;
            string result="";
            try{
                var apply=new FileOpening().Offer(profile.Editor);
                if(apply==null){
                    if(!standalone)return;
                    result="未检测到可修复的旧命令。若仍无法打开，请在 Windows 中选择“打开方式”并指定当前 Sublime Text。";
                }else{
                    using(var prompt=new RepairPrompt(profile.Editor,scale))
                        if(prompt.ShowDialog(this)!=DialogResult.OK)return;
                    apply();
                    result="已修复 Sublime Text 的双击打开命令。";
                }
            }catch(Exception){
                result="未能修复双击打开。请重新检测，或在 Windows 中选择“打开方式”。";
            }
            if(standalone){
                using(var notice=new Notice("双击打开",result,scale))notice.ShowDialog(this);
            }else message+=" "+result;
        }

        // Preserve an explicitly enabled 2.x LSP during repair. Pre-2.0 full installs migrate to light.
        internal string InstallMode {get {
            if(page==ScreenMode.Restore)return "uninstall";
            return (profile.Installed?"update-":"")+(appearance?"appearance":
                profile.HasLsp && profile.SameVersion?"full":"light");
        }}

        async void Next()
        {
            if(page==ScreenMode.Progress)return;
            if(page==ScreenMode.Done){ Close();return; }
            bool installPage=page==ScreenMode.Select || page==ScreenMode.Restore || page==ScreenMode.Manage;
            var old=profile.Need;
            string oldRoot=profile.Root, oldEditor=profile.Editor;
            bool wasInstalled=profile.Installed, oldMode=profile.IsAppearance, oldLsp=profile.HasLsp;
            var oldVersion=profile.InstalledVersion;
            try{
                profile.Scan();
                if(!installPage || profile.Newer || oldVersion!=profile.InstalledVersion || oldMode!=profile.IsAppearance || oldLsp!=profile.HasLsp ||
                    wasInstalled!=profile.Installed || old!=profile.Need || oldRoot!=profile.Root || oldEditor!=profile.Editor || !profile.CanProceed){
                    RefreshStatus();return;
                }
                restoring=page==ScreenMode.Restore;
                maintaining=wasInstalled && !restoring;
                string mode=InstallMode;
                bool autoStart=launch.Visible && launch.Selected;
                started=false;
                stage="正在准备安装文件";percent=0;
                SetPage(ScreenMode.Progress);
                IProgress<Tuple<int,string>> notify=new Progress<Tuple<int,string>>(v=>{
                    if(page!=ScreenMode.Progress)return;
                    percent=v.Item1;stage=v.Item2;Invalidate();
                });
                message=await Task.Run(()=>Bootstrap.Install(profile,mode,(n,t)=>notify.Report(Tuple.Create(n,t))));
                if(!wasInstalled && profile.Editor!=null){
                    RepairOpening();
                    bool offer=false;
                    try{offer=new FileOpening().CanEnableLauncher(profile.Editor);}
                    catch(Exception){message+=" 未能检测双击打开命令，已保留原设置。";}
                    if(autoStart || offer){
                        using(var prompt=new FirstRunPrompt(offer,autoStart,scale)){
                            var result=prompt.ShowDialog(this);
                            autoStart=autoStart && result==DialogResult.OK;
                            if(prompt.EnableLauncher){
                                stage="正在设置双击启动器";Invalidate();
                                try{await Task.Run(()=>Engine.Run(profile.Root,"launcher",(n,t)=>{},profile));}
                                catch(Exception){message+=" 未能启用双击启动器，可稍后在命令面板中重试。";}
                            }
                        }
                    }
                }
                if(!restoring && autoStart){
                    try{Bootstrap.StartEditor(profile);started=true;}
                    catch(Exception){message+=" 请手动打开 Sublime Text 完成插件安装。";}
                }
                SetPage(ScreenMode.Done);
            }catch(Exception ex){Failure(ex);}
        }
    }

    internal static class Program
    {
        [STAThread]
        static void Main()
        {
            System.Net.ServicePointManager.SecurityProtocol=System.Net.SecurityProtocolType.Tls12;
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            bool created;
            using(var mutex=new Mutex(true,@"Local\SublimeMirageSetup",out created)){
                if(!created){Notice.Display("安装程序已打开","请切换回原窗口继续操作。");return;}
                try{
                    var data=new Profile();data.Scan();
                    float dpi;
                    using(var graphics=Graphics.FromHwnd(IntPtr.Zero))dpi=graphics.DpiX/96f;
                    var work=Screen.PrimaryScreen.WorkingArea;
                    float scale=Math.Min(dpi,Math.Min((work.Width-32)/860f,(work.Height-85)/536f));
                    Application.Run(new Setup(data,scale));
                }catch(Exception ex){Notice.Display("无法启动安装程序",ex.Message);}
            }
        }
    }
}
