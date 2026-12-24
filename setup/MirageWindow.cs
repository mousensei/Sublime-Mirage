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
