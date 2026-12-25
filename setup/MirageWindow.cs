using System;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace MirageSetup
{
    internal class MirageWindow : Form
    {
        [DllImport("dwmapi.dll")]
        static extern int DwmSetWindowAttribute(IntPtr h,int attribute,ref int value,int size);

        internal bool FrameApplied {get; private set;}

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            ApplyFrame();
        }

        protected override void WndProc(ref Message m)
        {
            base.WndProc(ref m);
            // WM_THEMECHANGED or WM_SETTINGCHANGE, including high contrast.
            if((m.Msg==0x031A || m.Msg==0x001A) && IsHandleCreated) ApplyFrame();
        }

        void ApplyFrame()
        {
            bool contrast=SystemInformation.HighContrast;
            int dark=contrast?0:1, border=contrast?-1:ColorTranslator.ToWin32(Art.Stroke),
                caption=contrast?-1:ColorTranslator.ToWin32(Art.Panel),
                ink=contrast?-1:ColorTranslator.ToWin32(Art.Text);
            FrameApplied=(DwmSetWindowAttribute(Handle,20,ref dark,4)==0)
                & (DwmSetWindowAttribute(Handle,34,ref border,4)==0)
                & (DwmSetWindowAttribute(Handle,35,ref caption,4)==0)
                & (DwmSetWindowAttribute(Handle,36,ref ink,4)==0);
        }
    }

    internal class MirageDialog : MirageWindow
    {
        protected readonly float factor;
        protected int Px(int n){return (int)Math.Round(factor*n);}
        protected MirageDialog(string title,int width,int height,float scale)
        {
            factor=scale;
            Text=title;
            AutoScaleMode=AutoScaleMode.None;
            FormBorderStyle=FormBorderStyle.FixedDialog;
            ShowInTaskbar=ShowIcon=MaximizeBox=MinimizeBox=false;
            StartPosition=FormStartPosition.CenterParent;
            BackColor=Art.Bg;
            ForeColor=Art.Text;
            DoubleBuffered=true;
            ClientSize=new Size(Px(width),Px(height));
        }

        protected Choice ButtonAt(string kind,string name,int x,int y,int width,int height,Action run)
        {
            var b=new Choice(kind,name,"",factor);
            b.SetBounds(Px(x),Px(y),Px(width),Px(height));
            b.Click+=(s,e)=>run();
            Controls.Add(b);
            return b;
        }
    }

    internal sealed class RepairPrompt : MirageDialog
    {
        readonly string editor;
        internal RepairPrompt(string path,float scale) : base("Sublime Mirage",538,280,scale)
        {
            editor=path;
            AccessibleName="修复双击打开";
            AccessibleDescription="将 Sublime Text 的文件打开命令指向 "+path;
            CancelButton=ButtonAt("back","跳过",280,214,98,42,()=>DialogResult=DialogResult.Cancel);
            ButtonAt("primary","修复打开命令",390,214,124,42,()=>DialogResult=DialogResult.OK);
        }
        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            Art.Init(g,factor);
            Art.Label(g,"修复双击打开？",24,15,484,40,21,Art.Text,true);
            Art.Label(g,"原来的 Sublime Text 打开命令已失效。修复后，已关联的文件将使用下面的编辑器打开。",24,57,488,52,14,Art.Dim,false,false,true);
            Art.Box(g,24,115,490,52,7,Art.Panel,Art.Stroke);
            Art.Label(g,editor,36,117,465,48,13,Art.Gold,false,false,true,"Segoe UI");
            Art.Label(g,"保留各类文件的默认应用。跳过不影响使用编辑器。",24,171,490,30,13,Art.Dim);
        }
    }

    internal sealed class FirstRunPrompt : MirageDialog
    {
        readonly Choice files;
        internal bool EnableLauncher {
            get {return files!=null && files.Selected && (DialogResult==DialogResult.OK || DialogResult==DialogResult.No);}
        }
        void ToggleFiles()
        {
            files.Selected=!files.Selected;
            files.AccessibleName=files.Text+(files.Selected?"，已选":"，未选");
            files.Invalidate();
        }
        internal const string Tip="首次启动时，中文菜单和文件图标会自动联网下载。\n若暂时看到英文菜单或原生标题栏，请稍候，无需重装。";

        internal FirstRunPrompt(bool canEnable,bool launch,float scale)
            : base("Sublime Mirage",538,canEnable?284:204,scale)
        {
            AccessibleName="Ayu Mirage 主题已就绪";
            AccessibleDescription=Tip;
            if(canEnable){
                files=ButtonAt("check","双击文件时也等紧凑标题栏就绪后再显示窗口",22,115,490,40,ToggleFiles);
                files.AccessibleRole=AccessibleRole.CheckButton;
                files.AccessibleDescription="更新当前用户的 Sublime Text 打开命令，保留默认应用。";
                ToggleFiles();
            }
            int y=canEnable?218:138;
            // Defer launching while saving the checkbox. X and Escape dismiss without applying it.
            if(launch)ButtonAt("back","稍后启动",277,y,98,42,()=>DialogResult=DialogResult.No);
            KeyPreview=true;
            KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Escape){e.SuppressKeyPress=true;DialogResult=DialogResult.Cancel;}};
            AcceptButton=ButtonAt("primary",launch?"启动编辑器":"完成",387,y,127,42,()=>DialogResult=DialogResult.OK);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            Art.Init(g,factor);
            Art.Label(g,AccessibleName,24,15,488,40,21,Art.Gold,true);
            Art.Label(g,Tip,24,54,490,60,14,Art.Text,false,false,true);
            if(files!=null)Art.Label(g,files.AccessibleDescription,50,154,464,42,13,Art.Dim,false,false,true);
        }
    }

    internal sealed class Notice : MirageDialog
    {
        readonly string heading,body;
        internal Notice(string title,string message,float scale) : base("Sublime Mirage",464,214,scale)
        {
            heading=title; body=message;
            AccessibleName=title; AccessibleDescription=message;
            StartPosition=FormStartPosition.CenterScreen;
            ShowInTaskbar=true;
            AcceptButton=CancelButton=ButtonAt("primary","确定",332,150,104,40,()=>DialogResult=DialogResult.OK);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            Art.Init(g,factor);
            Art.Label(g,heading,26,22,412,34,19,Art.Gold,true);
            Art.Label(g,body,26,60,412,70,14,Art.Text,false,false,true);
        }

        internal static void Display(string title,string message)
        {
            using(var g=Graphics.FromHwnd(IntPtr.Zero))
            using(var dialog=new Notice(title,message,Math.Min(g.DpiX/96f,
                (Screen.PrimaryScreen.WorkingArea.Width-32)/464f))) dialog.ShowDialog();
        }
    }
}
