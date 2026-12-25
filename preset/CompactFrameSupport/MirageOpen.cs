using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
[assembly: System.Reflection.AssemblyTitle("Sublime Mirage")]
[assembly: System.Reflection.AssemblyDescription("Sublime Mirage file launcher")]
class MirageOpen {
    const string Editor = @"__MIRAGE_EDITOR__";
    const string Digest = "__MIRAGE_SHA256__";

    // An alternate path must contain the same editor build the user enabled.
    static bool SameEditor(string path) {
        if(!File.Exists(path))return false;
        using(var input=File.OpenRead(path))
        using(var sha=SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(input)).Replace("-","")
                .Equals(Digest,StringComparison.OrdinalIgnoreCase);
    }
    static string FindEditor() {
        var data=Directory.GetParent(Application.StartupPath);
        if(data!=null && data.Parent!=null && data.Name.Equals("Data",StringComparison.OrdinalIgnoreCase)){
            string adjacent=Path.Combine(data.Parent.FullName,"sublime_text.exe");
            if(!adjacent.Equals(Editor,StringComparison.OrdinalIgnoreCase) && SameEditor(adjacent))
                return adjacent;
        }
        if(File.Exists(Editor))return Editor;
        string record=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Sublime Mirage","portable.txt");
        if(File.Exists(record)){
            string folder=File.ReadAllText(record).Trim();
            if(folder.Length>3 && folder[1]==':' && folder[2]=='\\'){
                string candidate=Path.Combine(folder,"sublime_text.exe");
                if(SameEditor(candidate))return candidate;
            }
        }
        throw new FileNotFoundException("找不到原来的 Sublime Text。请重新运行 Sublime Mirage 安装程序，选择当前编辑器的 Data 目录并修复双击打开。");
    }
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr FindWindowEx(IntPtr parent,IntPtr after,string cls,string title);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w,out int id);
    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr w,int what);
    [DllImport("user32.dll")] static extern int GetWindowLongW(IntPtr w,int field);
    [DllImport("user32.dll")] static extern IntPtr GetMenu(IntPtr w);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
    [DllImport("user32.dll",SetLastError=true)] static extern int SetWindowLongW(IntPtr w,int field,int value);
    [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr w,uint key,byte alpha,uint flags);
    [DllImport("user32.dll")] static extern bool RedrawWindow(IntPtr w,IntPtr rect,IntPtr region,uint flags);
    [DllImport("dwmapi.dll")] static extern int DwmSetWindowAttribute(IntPtr w,int key,ref int value,int size);
    [DllImport("dwmapi.dll")] static extern int DwmFlush();
    const string Ready="SublimeMirage.FrameReady.v1";
    const int TimeoutMs=3800;
    const int NoTransitions=3, NonClientRendering=2;
    const string Starting="SublimeMirage.Starting.v1";
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool SetProp(IntPtr w,string name,IntPtr value);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr GetProp(IntPtr w,string name);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr RemoveProp(IntPtr w,string name);
    const int Layered=0x80000, ExStyle=-20;
    static bool Own(IntPtr w, int pid) {
        int id;
        return GetWindowThreadProcessId(w,out id)!=0 && id==pid;
    }
    static IntPtr FindEditor(int pid) {
        IntPtr w=IntPtr.Zero;
        while((w=FindWindowEx(IntPtr.Zero,w,"PX_WINDOW_CLASS",null))!=IntPtr.Zero){
            if(Own(w,pid) && GetWindow(w,4)==IntPtr.Zero && (GetWindowLongW(w,-16)&0x40000)!=0)
                return w;
        }
        return IntPtr.Zero;
    }
    // Zero means no new window yet. -1 stops the optional splash thread.
    static IntPtr coverTarget;
    static Thread coverThread;
    static void PrepareCover(Stopwatch clock) {
        coverThread=new Thread(()=>StartupCover.Run(()=>Volatile.Read(ref coverTarget),clock,TimeoutMs));
        coverThread.IsBackground=true;
        coverThread.SetApartmentState(ApartmentState.STA);
        coverThread.Start();
    }

    // Only the new process can be masked. A warm launch forwards its
    // arguments and exits without creating a new editor window.
    static void WaitForFrame(Process child, Stopwatch clock) {
        int pid=child.Id;
        IntPtr w=IntPtr.Zero;
        while(clock.ElapsedMilliseconds<TimeoutMs) {
            w=FindEditor(pid);
            if(w!=IntPtr.Zero)break;
            if(child.WaitForExit(1))return;
        }
        if(w==IntPtr.Zero || !Own(w,pid))return;
        int ex=GetWindowLongW(w,ExStyle);
        if((ex&Layered)!=0 || !SetProp(w,Starting,new IntPtr(2)))return;
        try {
            // DWM can replay the original title bar during its opening
            // transition even after the editor becomes fully transparent.
            int disable=1;
            DwmSetWindowAttribute(w,NoTransitions,ref disable,4);
            DwmSetWindowAttribute(w,NonClientRendering,ref disable,4);
            Interlocked.Exchange(ref coverTarget,w);
            SetWindowLongW(w,ExStyle,ex|Layered);
            if((GetWindowLongW(w,ExStyle)&Layered)==0 || !SetLayeredWindowAttributes(w,0,0,2))return;
            if(coverThread==null)PrepareCover(clock);
            while(clock.ElapsedMilliseconds<TimeoutMs && Own(w,pid)) {
                if(GetProp(w,Starting)==IntPtr.Zero)break;
                // 1 = native caption removed, 2 = controls positioned and painted.
                if(GetProp(w,Ready)==new IntPtr(2) && IsWindowVisible(w) &&
                    (GetWindowLongW(w,-16)&0xC00000)==0 && GetMenu(w)==IntPtr.Zero)break;
                Thread.Sleep(5);
            }
        } finally {
            if(Own(w,pid) && GetProp(w,Starting)!=IntPtr.Zero) {
                int normal=0;
                DwmSetWindowAttribute(w,NonClientRendering,ref normal,4);
                if(GetProp(w,Ready)!=IntPtr.Zero && clock.ElapsedMilliseconds<TimeoutMs)
                    RedrawWindow(w,IntPtr.Zero,IntPtr.Zero,0x581);
                int style=GetWindowLongW(w,ExStyle);
                if((style&Layered)!=0) {
                    SetLayeredWindowAttributes(w,0,255,2);
                    SetWindowLongW(w,ExStyle,style&~Layered);
                }
                DwmSetWindowAttribute(w,NoTransitions,ref normal,4);
                RemoveProp(w,Starting);
                RemoveProp(w,Ready);
                RedrawWindow(w,IntPtr.Zero,IntPtr.Zero,0x481);
                if(clock.ElapsedMilliseconds<TimeoutMs)DwmFlush();
            }
        }
    }
    [STAThread] static int Main(string[] args) {
        var clock=Stopwatch.StartNew();
        string files="";
        foreach(string arg in args) {
            if(arg.IndexOf('"')>=0) return 2;
            files+=" \""+arg+"\"";
        }
        try {
            Process child;
            try {
                string path=FindEditor();
                // Preload the hidden form before the first native frame. A
                // forwarding process never shows a cover or changes an existing window.
                if(FindWindowEx(IntPtr.Zero,IntPtr.Zero,"PX_WINDOW_CLASS",null)==IntPtr.Zero)
                    PrepareCover(clock);
                child=Process.Start(new ProcessStartInfo(path,files) {UseShellExecute=false});
            } catch(Exception ex) {
                MessageBox.Show(ex.Message,"Sublime Mirage",MessageBoxButtons.OK,MessageBoxIcon.Error);
                return 1;
            }
            using(child) {
                try { WaitForFrame(child,clock); } catch(SystemException) { /* Restore in finally. */ }
            }
        } finally {
            Interlocked.Exchange(ref coverTarget,new IntPtr(-1));
            if(coverThread!=null && coverThread.IsAlive)coverThread.Join(60);
        }
        return 0;
    }
}
