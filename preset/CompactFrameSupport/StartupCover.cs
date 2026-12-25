using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

// A temporary, non-activating window owned by this launch's editor. Never
// make it desktop-topmost: switching apps must also hide the loading screen.
sealed class StartupCover : Form {
    sealed class EditorWindow : IWin32Window {
        public IntPtr Handle { get; private set; }
        public EditorWindow(IntPtr handle) { Handle=handle; }
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Rect { public int Left,Top,Right,Bottom; }
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr w,out Rect bounds);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr w);
    [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr w);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr w,int key,ref int value,int size);

    readonly Bitmap sunset;
    RectangleF image,track;
    float offset;

    StartupCover() {
        using(Stream stream=typeof(StartupCover).Assembly.GetManifestResourceStream("Mirage.Sunset"))
        using(Image source=Image.FromStream(stream))
            sunset=new Bitmap(source);
        StartPosition=FormStartPosition.Manual;
        FormBorderStyle=FormBorderStyle.None;
        AutoScaleMode=AutoScaleMode.None;
        ShowInTaskbar=false;
        DoubleBuffered=true;
        ResizeRedraw=true;
        BackColor=Color.FromArgb(31,36,48);
        Text="Sublime Mirage";
        int disabled=1;
        DwmSetWindowAttribute(Handle,3,ref disabled,4);
    }

    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get {
            var cp=base.CreateParams;
            cp.ExStyle|=0x08000080; // WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
            return cp;
        }
    }

    // Keep the sun circular and the title visible at different aspect ratios.
    // Mirror just the outer edges for unusually wide or narrow windows.
    protected override void OnClientSizeChanged(EventArgs e) {
        base.OnClientSizeChanged(e);
        float w=ClientSize.Width,h=ClientSize.Height;
        float scale=Math.Min(Math.Max(w/1120f,h/700f),Math.Min(w/320f,h/540f));
        image=new RectangleF((w-1120*scale)/2,(h-700*scale)/2,1120*scale,700*scale);
        track=new RectangleF(image.X+460*scale,image.Y+252*scale,200*scale,Math.Max(2,3*scale));
    }

    protected override void OnPaint(PaintEventArgs e) {
        if(image.Width<=0 || image.Height<=0)return;
        if(e.ClipRectangle!=Rectangle.Ceiling(track)) {
            using(var sky=new TextureBrush(sunset,WrapMode.TileFlipXY)) {
                sky.TranslateTransform(image.X,image.Y);
                sky.ScaleTransform(image.Width/sunset.Width,image.Height/sunset.Height);
                e.Graphics.FillRectangle(sky,ClientRectangle);
            }
        }
        using(var rail=new SolidBrush(Color.FromArgb(55,63,80)))
        using(var gold=new SolidBrush(Color.FromArgb(255,204,102))) {
            e.Graphics.FillRectangle(rail,track);
            e.Graphics.FillRectangle(gold,track.X+offset*track.Width,track.Y,track.Width*.38f,track.Height);
        }
    }

    void Tick(IntPtr editor,long elapsed) {
        if(IsDisposed)return;
        Rect r;
        if(IsIconic(editor) || !GetWindowRect(editor,out r) || r.Right<=r.Left || r.Bottom<=r.Top) {
            if(Visible)Hide();
            return;
        }
        var bounds=Rectangle.FromLTRB(r.Left,r.Top,r.Right,r.Bottom);
        // A maximized tool window may include the taskbar until the compact
        // frame corrects its bounds. Keep the artwork inside the work area.
        if(IsZoomed(editor))bounds.Intersect(Screen.FromHandle(editor).WorkingArea);
        if(bounds.Width<=0 || bounds.Height<=0)return;
        if(bounds!=Bounds)Bounds=bounds;
        if(!Visible)Show(new EditorWindow(editor));
        offset=.31f*(1-(float)Math.Cos(elapsed*Math.PI/880));
        Invalidate(Rectangle.Ceiling(track));
        Update();
    }

    // Decode the embedded picture concurrently with editor startup. Keep
    // painting independent of the editor's synchronous window messages.
    public static void Run(Func<IntPtr> target,Stopwatch clock,int timeout) {
        try {
            SetThreadDpiAwarenessContext(new IntPtr(-4));
            Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException,true);
            using(var cover=new StartupCover())
            using(var timer=new System.Windows.Forms.Timer { Interval=16 }) {
                timer.Tick+=delegate {
                    IntPtr editor=target();
                    if(editor==new IntPtr(-1) || clock.ElapsedMilliseconds>=timeout || cover.IsDisposed) {
                        Application.ExitThread();
                        return;
                    }
                    if(editor!=IntPtr.Zero)cover.Tick(editor,clock.ElapsedMilliseconds);
                };
                timer.Start();
                Application.Run();
            }
        } catch(SystemException) {
            // Losing the optional cover must not prevent editor startup.
        }
    }

    protected override void Dispose(bool disposing) {
        if(disposing && sunset!=null)sunset.Dispose();
        base.Dispose(disposing);
    }
}
