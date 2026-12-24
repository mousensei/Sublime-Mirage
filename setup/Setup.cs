using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

[assembly:AssemblyTitle("Sublime Mirage 安装程序")]
[assembly:AssemblyProduct("Sublime Mirage")]
[assembly:AssemblyVersion("1.1.0.0")]
[assembly:AssemblyFileVersion("1.1.0.0")]

namespace MirageSetup
{
    internal enum ScreenMode { Select, Restore, Progress, Done, Error, Help }

    internal sealed partial class Setup : Form
    {
        [DllImport("dwmapi.dll")]
        static extern int DwmSetWindowAttribute(IntPtr h,int attribute,ref int value,int size);
        readonly Profile profile;
        readonly float scale;
        readonly ToolTip tips=new ToolTip();
        internal Choice full,theme,primary,back,change,help;
        internal ScreenMode page;
        internal bool appearance,restoring;
        internal string message="",stage="";
        internal int percent;
        string status, action;

        int Px(int n){return (int)Math.Round(n*scale);}
        internal Setup(Profile data,float factor)
        {
            profile=data;
            scale=factor;
            AutoScaleMode=AutoScaleMode.None;
            Text="Sublime Mirage 安装程序";
            Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            StartPosition=FormStartPosition.CenterScreen;
            FormBorderStyle=FormBorderStyle.FixedSingle;
            MaximizeBox=false; DoubleBuffered=true;
            ClientSize=new Size(Px(860),Px(536));
            BackColor=Art.Bg;
            full=Add("mode","完整同款","外观、自动换行、编码转换和代码补全",322,105,500,82,()=>Choose(false));
            theme=Add("theme","仅外观","中文菜单、紧凑标签栏和彩虹括号，保留原有补全设置",322,198,500,82,()=>Choose(true));
            help=Add("link","","",701,332,121,32,HelpClick);
            change=Add("link","更改目录","",728,376,94,32,ChangeFolder);
            back=Add("back","取消","",558,461,100,43,GoBack);
            primary=Add("primary","开始安装","",670,461,152,43,Next);
            AcceptButton=primary;
            KeyPreview=true;
            KeyDown+=(s,e)=>{
                if(e.KeyCode==Keys.Escape){GoBack();e.Handled=true;}
            };
            FormClosing+=(s,e)=>{if(page==ScreenMode.Progress && e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
            FormClosed+=(s,e)=>tips.Dispose();
            Choose(false);
            RefreshStatus();
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            int dark=1,caption=0x2c1f19,ink=0xdfe8eb;
            DwmSetWindowAttribute(Handle,20,ref dark,4);
            DwmSetWindowAttribute(Handle,35,ref caption,4);
            DwmSetWindowAttribute(Handle,36,ref ink,4);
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
            full.Selected=!value; theme.Selected=value;
            full.AccessibleName="完整同款"+(!value?"，已选":"");
            theme.AccessibleName="仅外观"+(value?"，已选":"");
            Invalidate(true);
        }

        internal void RefreshStatus()
        {
            switch(profile.Need){
                case Requirement.Editor:status="未检测到 Sublime Text 4"; action="前往官网下载";break;
                case Requirement.Profile:status="请先打开一次 Sublime Text 4，再退出";action="查看步骤";break;
                case Requirement.Packages:status="未检测到 Package Control";action="安装指引";break;
                case Requirement.Windows:status="此版本需要 Windows 11 x64"; action="";break;
                case Requirement.Incomplete:status="现有备份缺失清单，请检查备份目录";action="";break;
                case Requirement.Running:status="请保存文件并退出所有 Sublime Text 窗口";action="";break;
                default:status=profile.Installed?"已找到安装记录和配置备份":"Sublime Text 配置和 Package Control 已就绪";action="";break;
            }
            tips.SetToolTip(change,profile.Root);
            SetPage(profile.Installed?ScreenMode.Restore:ScreenMode.Select);
        }

        internal void SetPage(ScreenMode next)
        {
            page=next;
            bool home=page==ScreenMode.Select || page==ScreenMode.Restore;
            full.Visible=theme.Visible=page==ScreenMode.Select;
            change.Visible=home;
            help.Visible=home && action!="";
            help.Text=help.AccessibleName=action;
            back.Visible=home || page==ScreenMode.Error || page==ScreenMode.Help;
            primary.Visible=page!=ScreenMode.Progress;
            string label="完成";
            if(home) label=profile.Need!=Requirement.Ready?"重新检测":profile.Installed?"卸载并还原":"开始安装";
            if(page==ScreenMode.Error || page==ScreenMode.Help)label="返回并检测";
            primary.Text=primary.AccessibleName=label;
            if(primary.Visible)primary.Focus();
            Invalidate(true);
        }

        void Rescan()
        {
            try{profile.Scan();RefreshStatus();}
            catch(Exception ex){Failure(ex);}
        }

        void GoBack()
        {
            if(page==ScreenMode.Progress)return;
            if(page==ScreenMode.Help || page==ScreenMode.Error){ Rescan();return; }
            Close();
        }

        void HelpClick()
        {
            try {
                if(profile.Need==Requirement.Editor)
                    Process.Start(new ProcessStartInfo("https://www.sublimetext.com/download"){UseShellExecute=true});
                else SetPage(ScreenMode.Help);
            }catch(Exception ex){ Failure(ex); }
        }

        void ChangeFolder()
        {
            using(var browse=new FolderBrowserDialog()){
                browse.Description="选择 Sublime Text 数据目录，其中应包含 Packages 文件夹。";
                browse.SelectedPath=profile.Root;
                browse.ShowNewFolderButton=false;
                if(browse.ShowDialog(this)==DialogResult.OK){
                    if(!Directory.Exists(Path.Combine(browse.SelectedPath,"Packages"))){
                        message="请选择包含 Packages 的数据目录。便携版通常使用安装目录下的 Data 文件夹。";
                        SetPage(ScreenMode.Error);return;
                    }
                    profile.Root=browse.SelectedPath;
                    Rescan();
                }
            }
        }

        void Failure(Exception error)
        {
            message=error.Message;
            SetPage(ScreenMode.Error);
        }

        async void Next()
        {
            if(page==ScreenMode.Progress)return;
            if(page==ScreenMode.Done){ Close();return; }
            bool installPage=page==ScreenMode.Select || page==ScreenMode.Restore;
            var old=profile.Need;
            bool wasInstalled=profile.Installed;
            try{
                profile.Scan();
                if(!installPage || wasInstalled!=profile.Installed || old!=Requirement.Ready || profile.Need!=Requirement.Ready){
                    RefreshStatus();return;
                }
                restoring=profile.Installed;
                string mode=restoring?"uninstall":appearance?"appearance":"full";
                stage="正在准备安装文件";percent=0;
                SetPage(ScreenMode.Progress);
                IProgress<Tuple<int,string>> notify=new Progress<Tuple<int,string>>(v=>{
                    if(page!=ScreenMode.Progress)return;
                    percent=v.Item1;stage=v.Item2;Invalidate();
                });
                message=await Task.Run(()=>Engine.Run(profile.Root,mode,(n,t)=>notify.Report(Tuple.Create(n,t))));
                SetPage(ScreenMode.Done);
            }catch(Exception ex){Failure(ex);}
        }
    }

    internal static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            bool created;
            using(var mutex=new Mutex(true,@"Local\SublimeMirageSetup",out created)){
                if(!created){MessageBox.Show("安装程序已打开，请切换回原窗口。","Sublime Mirage");return;}
                try{
                    var data=new Profile();data.Scan();
                    float dpi;
                    using(var graphics=Graphics.FromHwnd(IntPtr.Zero))dpi=graphics.DpiX/96f;
                    var work=Screen.PrimaryScreen.WorkingArea;
                    float scale=Math.Min(dpi,Math.Min((work.Width-32)/860f,(work.Height-85)/536f));
                    Application.Run(new Setup(data,scale));
                }catch(Exception ex){MessageBox.Show("无法启动安装程序。\n"+ex.Message,"Sublime Mirage");}
            }
        }
    }
}
