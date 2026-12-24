using System;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Runtime.InteropServices;
using System.Text;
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
    delegate bool Visitor(IntPtr w, IntPtr arg);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visitor visit,IntPtr arg);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w,out int id);
    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr w,int what);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr w,StringBuilder name,int max);
    [DllImport("user32.dll")] static extern int GetWindowLongW(IntPtr w,int field);
    [DllImport("user32.dll")] static extern IntPtr GetMenu(IntPtr w);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
    [DllImport("user32.dll",SetLastError=true)] static extern int SetWindowLongW(IntPtr w,int field,int value);
    [DllImport("user32.dll")] static extern bool SetLayeredWindowAttributes(IntPtr w,uint key,byte alpha,uint flags);
    [DllImport("user32.dll")] static extern bool RedrawWindow(IntPtr w,IntPtr rect,IntPtr region,uint flags);
    const string Starting="SublimeMirage.Starting.v1";
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool SetProp(IntPtr w,string name,IntPtr value);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern IntPtr RemoveProp(IntPtr w,string name);
    const int Layered=0x80000, ExStyle=-20;
    static bool Own(IntPtr w, int pid) {
        int id;
        return GetWindowThreadProcessId(w,out id)!=0 && id==pid;
    }
    static IntPtr FindEditor(int pid) {
        IntPtr found=IntPtr.Zero;
        EnumWindows(delegate(IntPtr w,IntPtr unused) {
            if(!Own(w,pid) || GetWindow(w,4)!=IntPtr.Zero || (GetWindowLongW(w,-16)&0x40000)==0) return true;
            StringBuilder name=new StringBuilder(64);
            if(GetClassName(w,name,64)>0 && name.ToString()=="PX_WINDOW_CLASS") {
                found=w;
                return false;
            }
            return true;
        },IntPtr.Zero);
        return found;
    }
    static readonly Stopwatch clock=Stopwatch.StartNew();
    // Only touch the new process. On a warm launch the forwarding process
    // exits without ever creating an editor window.
    static void WaitForFrame(Process child) {
        int pid=child.Id;
        IntPtr w=IntPtr.Zero;
        do {
            if(child.HasExited || clock.ElapsedMilliseconds>2200) return;
            w=FindEditor(pid);
            if(w==IntPtr.Zero) Thread.Sleep(2);
        } while(w==IntPtr.Zero);
        int ex=GetWindowLongW(w,ExStyle);
        if((ex&Layered)!=0 || IsWindowVisible(w)) return;
        if(!SetProp(w,Starting,new IntPtr(1))) return;
        try {
            SetWindowLongW(w,ExStyle,ex|Layered);
            if((GetWindowLongW(w,ExStyle)&Layered)==0 || !SetLayeredWindowAttributes(w,0,0,2)) return;
            long until=clock.ElapsedMilliseconds+2600;
            while(clock.ElapsedMilliseconds<until && Own(w,pid)) {
                if(IsWindowVisible(w) && (GetWindowLongW(w,-16)&0xC00000)==0 && GetMenu(w)==IntPtr.Zero) {
                    Thread.Sleep(80);
                    break;
                }
                Thread.Sleep(12);
            }
        } finally {
            if(Own(w,pid) && (GetWindowLongW(w,ExStyle)&Layered)!=0) {
                SetLayeredWindowAttributes(w,0,255,2);
                SetWindowLongW(w,ExStyle,GetWindowLongW(w,ExStyle)&~Layered);
                RedrawWindow(w,IntPtr.Zero,IntPtr.Zero,0x405);
            }
            if(Own(w,pid)) RemoveProp(w,Starting);
        }
    }
    [STAThread] static int Main(string[] args) {
        string files="";
        foreach(string arg in args) {
            if(arg.IndexOf('"')>=0) return 2;
            files+=" \""+arg+"\"";
        }
        Process child;
        try {
            child=Process.Start(new ProcessStartInfo(FindEditor(),files) {UseShellExecute=false});
        } catch(Exception ex) {
            MessageBox.Show(ex.Message,"Sublime Mirage",MessageBoxButtons.OK,MessageBoxIcon.Error);
            return 1;
        }
        using(child) {
            try { WaitForFrame(child); } catch(SystemException) { /* Editor started, leave its normal UI intact. */ }
        }
        return 0;
    }
}
