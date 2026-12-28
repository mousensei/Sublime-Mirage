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
    [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandleW(string name);
    [DllImport("user32.dll")] static extern IntPtr LoadImageW(IntPtr module,IntPtr name,uint kind,int cx,int cy,uint flags);
    [DllImport("user32.dll")] static extern IntPtr SendMessageTimeoutW(IntPtr w,uint msg,IntPtr kind,IntPtr icon,uint flags,uint timeout,out IntPtr result);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr w);
    [DllImport("user32.dll")] static extern int GetSystemMetricsForDpi(int metric,uint dpi);
    const uint GetIcon=0x7F, SetIcon=0x80;
    const string LaunchIcon="SublimeMirage.StartIcon.v1.";
    // The C# compiler embeds /win32icon as group 32512. These handles last
    // until the launcher exits. The theme supplies its own long-lived icons.
    static void StartupIcons(IntPtr w,bool restore) {
        for(int kind=1;kind>=0;kind--){
            string key=LaunchIcon+kind;
            IntPtr slot=new IntPtr(kind),current,unused;
            IntPtr icon=restore?RemoveProp(w,key):IntPtr.Zero;
            if(restore && icon==IntPtr.Zero)continue;
            if(SendMessageTimeoutW(w,GetIcon,slot,IntPtr.Zero,2,60,out current)==IntPtr.Zero || current!=icon)continue;
            if(!restore){
                int size=GetSystemMetricsForDpi(kind==1?11:49,GetDpiForWindow(w));
                icon=LoadImageW(GetModuleHandleW(null),new IntPtr(32512),1,size,size,0);
                if(icon==IntPtr.Zero || !SetProp(w,key,icon))continue;
            }
            SendMessageTimeoutW(w,SetIcon,slot,restore?IntPtr.Zero:icon,2,60,out unused);
        }
    }

    // Start Explorer's animation under the cover, once both theme icons are installed.
    const string IconsReady="SublimeMirage.IconsReady.v1";
    const int Layered=0x80000, ToolWindow=0x80, AppWindow=0x40000, ExStyle=-20;
    const string DeferredTab="SublimeMirage.DeferredTab.v1";
    [ComImport,Guid("56FDF344-FD6D-11d0-958A-006097C9A090")]
    class TaskbarList {}
    [ComImport,Guid("56FDF342-FD6D-11d0-958A-006097C9A090"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface ITaskbarList {
        void HrInit();
        void AddTab(IntPtr window);
    }
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr w,IntPtr after,int x,int y,int width,int height,uint flags);
    static void ShowTaskbarButton(IntPtr w,int pid) {
        if(!Own(w,pid) || !IsWindowVisible(w))return; // The next normal show creates the button.
        try {
            var taskbar=(ITaskbarList)new TaskbarList();
            taskbar.HrInit();
            if(Own(w,pid) && IsWindowVisible(w))taskbar.AddTab(w);
        } catch(SystemException) {
            // A shell without ITaskbarList needs a visibility transition.
            const uint keep=0x17; // NOMOVE | NOSIZE | NOZORDER | NOACTIVATE
            if(Own(w,pid) && IsWindowVisible(w) && SetWindowPos(w,IntPtr.Zero,0,0,0,0,keep|0x80))
                SetWindowPos(w,IntPtr.Zero,0,0,0,0,keep|0x40);
        }
    }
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
        bool deferred=false, published=false;
        try {
            // Mask the editor before DWM calls, which can block through the first paint.
            deferred=(ex&(ToolWindow|AppWindow))==0 && !IsWindowVisible(w)
                && SetProp(w,DeferredTab,new IntPtr(1));
            SetWindowLongW(w,ExStyle,ex|Layered|(deferred?ToolWindow:0));
            if((GetWindowLongW(w,ExStyle)&Layered)==0 || !SetLayeredWindowAttributes(w,0,0,2))return;
            // DWM can replay the original title bar during its opening
            // transition even after the editor becomes fully transparent.
            int disable=1;
            DwmSetWindowAttribute(w,NoTransitions,ref disable,4);
            DwmSetWindowAttribute(w,NonClientRendering,ref disable,4);
            Interlocked.Exchange(ref coverTarget,w);
            // A window that was already visible may already have a taskbar icon.
            if(!deferred)StartupIcons(w,false);
            if(coverThread==null)PrepareCover(clock);
            while(clock.ElapsedMilliseconds<TimeoutMs && Own(w,pid)) {
                if(GetProp(w,Starting)==IntPtr.Zero)break;
                if(deferred && !published && GetProp(w,IconsReady)!=IntPtr.Zero && IsWindowVisible(w)) {
                    int current=GetWindowLongW(w,ExStyle);
                    SetWindowLongW(w,ExStyle,current&~ToolWindow);
                    if((GetWindowLongW(w,ExStyle)&ToolWindow)==0) {
                        // Explorer's COM call must not hold up the first frame or its timeout.
                        var shell=new Thread(()=>ShowTaskbarButton(w,pid));
                        shell.SetApartmentState(ApartmentState.STA);
                        shell.Start();
                        published=true;
                        RemoveProp(w,DeferredTab);
                    }
                }
                // 1 = native caption removed, 2 = controls positioned and painted.
                if(GetProp(w,Ready)==new IntPtr(2) && IsWindowVisible(w) &&
                    (GetWindowLongW(w,-16)&0xC00000)==0 && GetMenu(w)==IntPtr.Zero)break;
                Thread.Sleep(5);
            }
        } finally {
            if(!deferred && Own(w,pid))StartupIcons(w,true);
            if(Own(w,pid) && GetProp(w,Starting)!=IntPtr.Zero) {
                int normal=0;
                DwmSetWindowAttribute(w,NonClientRendering,ref normal,4);
                if(GetProp(w,Ready)==new IntPtr(2) && clock.ElapsedMilliseconds<TimeoutMs){
                    // Commit the compact non-client area while the native frame is still hidden.
                    RedrawWindow(w,IntPtr.Zero,IntPtr.Zero,0x581);
                    DwmFlush();
                }
                int style=GetWindowLongW(w,ExStyle);
                if((style&Layered)!=0)SetLayeredWindowAttributes(w,0,255,2);
                SetWindowLongW(w,ExStyle,style&~(Layered|(deferred&&!published?ToolWindow:0)));
                DwmSetWindowAttribute(w,NoTransitions,ref normal,4);
                RemoveProp(w,Starting);
                RemoveProp(w,Ready);
                RedrawWindow(w,IntPtr.Zero,IntPtr.Zero,0x481);
                if(clock.ElapsedMilliseconds<TimeoutMs)DwmFlush();
                if(deferred && !published && RemoveProp(w,DeferredTab)!=IntPtr.Zero) {
                    Interlocked.Exchange(ref coverTarget,new IntPtr(-1));
                    ShowTaskbarButton(w,pid);
                }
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
