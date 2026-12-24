using System;
using System.Drawing;
using System.IO;
using System.Text.RegularExpressions;
using System.Windows.Forms;

namespace MirageSetup
{
    // A local folder browser for the preset. No changes to Windows personalization.
    internal sealed class DirectoryPicker : MirageDialog
    {
        internal readonly TextBox address=new TextBox();
        internal readonly TextBox folderName=new TextBox();
        readonly bool install;
        readonly ContextMenuStrip editMenu=new ContextMenuStrip();
        internal readonly Choice[] rows;
        readonly Choice up,prev,next;
        string current="",error="";
        string[] entries=new string[0];
        int first;
        internal string SelectedPath {get; private set;}

        internal DirectoryPicker(string initial,float scale,bool install=false) : base("Sublime Mirage",604,488,scale)
        {
            this.install=install;
            rows=new Choice[install?5:6];
            address.AccessibleName=install?"安装位置的父目录":"数据目录路径";
            address.BorderStyle=BorderStyle.None;
            address.BackColor=Art.Panel; address.ForeColor=Art.Text;
            address.Font=new Font("Microsoft YaHei UI",14*scale,GraphicsUnit.Pixel);
            editMenu.ShowImageMargin=false;
            editMenu.Renderer=new ToolStripProfessionalRenderer(new MenuColors()){RoundedEdges=false};
            editMenu.BackColor=Art.Panel;
            editMenu.ForeColor=Art.Text;
            editMenu.Items.Add("剪切",null,(s,e)=>address.Cut());
            editMenu.Items.Add("复制",null,(s,e)=>address.Copy());
            editMenu.Items.Add("粘贴",null,(s,e)=>address.Paste());
            editMenu.Items.Add("全选",null,(s,e)=>address.SelectAll());
            editMenu.Opening+=(s,e)=>editMenu.Items[0].Enabled=editMenu.Items[1].Enabled=address.SelectionLength>0;
            address.ContextMenuStrip=editMenu;
            address.SetBounds(Px(38),Px(81),Px(442),Px(24));
            address.TextChanged+=(s,e)=>{error="";Invalidate();};
            address.KeyDown+=(s,e)=>{
                if(e.KeyCode==Keys.Enter){e.SuppressKeyPress=true;Navigate(address.Text);}
            };
            Controls.Add(address);
            ButtonAt("back","前往",502,70,76,41,()=>Navigate(address.Text));
            ButtonAt("link","此电脑",18,118,72,30,()=>Navigate(""));
            up=ButtonAt("link","上一级",94,118,76,30,ParentFolder);
            prev=ButtonAt("link","上一页",426,118,72,30,()=>Turn(-1));
            next=ButtonAt("link","下一页",506,118,72,30,()=>Turn(1));
            for(int i=0;i<rows.Length;i++){
                int index=i;
                rows[i]=ButtonAt("folder","",26,154+36*i,552,36,()=>Navigate(entries[first+index]));
            }
            CancelButton=ButtonAt("back","取消",350,422,92,42,()=>DialogResult=DialogResult.Cancel);
            AcceptButton=ButtonAt("primary",install?"确认位置":"选择此目录",454,422,124,42,Confirm);
            ButtonAt("link",install?"使用已有配置":"全新安装到其他位置",16,422,install?112:154,42,
                ()=>DialogResult=DialogResult.Retry);
            MouseWheel+=(s,e)=>Turn(-Math.Sign(e.Delta));
            if(install){
                folderName.AccessibleName="新文件夹名称";
                folderName.BorderStyle=BorderStyle.None;
                folderName.BackColor=Art.Panel; folderName.ForeColor=Art.Text;
                folderName.Font=address.Font;
                folderName.SetBounds(Px(122),Px(349),Px(444),Px(24));
                folderName.Text=Path.GetFileName(initial);
                folderName.TextChanged+=(s,e)=>{error="";Invalidate();};
                Controls.Add(folderName);
                Navigate("");
                return;
            }
            var dir=new DirectoryInfo(initial);
            while(dir!=null && !dir.Exists)dir=dir.Parent;
            Navigate(dir==null?"":dir.FullName);
        }

        sealed class MenuColors : ProfessionalColorTable
        {
            public override Color ToolStripDropDownBackground {get{return Art.Panel;}}
            public override Color MenuBorder {get{return Art.Stroke;}}
            public override Color MenuItemBorder {get{return Art.Stroke;}}
            public override Color MenuItemSelected {get{return Art.Stroke;}}
        }

        protected override void Dispose(bool disposing)
        {
            if(disposing)editMenu.Dispose();
            base.Dispose(disposing);
        }

        void ParentFolder()
        {
            if(current=="")return;
            var parent=Directory.GetParent(current);
            Navigate(parent==null?"":parent.FullName);
        }

        static string Resolve(string input)
        {
            string path=Environment.ExpandEnvironmentVariables(input.Trim().Trim('"'));
            if(!Path.IsPathRooted(path) || Path.GetPathRoot(path).Length<3 || !Directory.Exists(path))
                throw new IOException("请选择一个已存在的目录，或粘贴完整路径。");
            var full=Path.GetFullPath(path);
            return Path.GetPathRoot(full)==full?full:full.TrimEnd('\\','/');
        }

        internal void Navigate(string input)
        {
            try{
                string path=input==""?"":Resolve(input);
                SetListing(path,path==""?Directory.GetLogicalDrives():Directory.GetDirectories(path));
            }catch(Exception ex){ShowError(ex);}
        }

        internal void SetListing(string path,string[] folders)
        {
            Array.Sort(folders,StringComparer.CurrentCultureIgnoreCase);
            entries=folders;
            current=address.Text=path;
            address.SelectionStart=address.Text.Length;
            address.ScrollToCaret();
            first=0;
            error="";
            Turn(0);
        }

        static string DriveDetail(string path)
        {
            try{
                var disk=new DriveInfo(path);
                if(disk.DriveType==DriveType.Network)return "网络驱动器";
                if(!disk.IsReady)return "未就绪";
                double space=disk.AvailableFreeSpace/1073741824.0;
                return space>=1024?String.Format("可用 {0:0.#} TB",space/1024):
                    space>=1?String.Format("可用 {0:0.#} GB",space):String.Format("可用 {0:0} MB",space*1024);
            }catch(IOException){return "暂时无法读取";}
            catch(UnauthorizedAccessException){return "无访问权限";}
        }

        internal void Turn(int offset)
        {
            int last=Math.Max(0,(entries.Length-1)/rows.Length)*rows.Length;
            first=Math.Max(0,Math.Min(last,first+offset*rows.Length));
            prev.Enabled=first>0; next.Enabled=first<last; up.Enabled=current!="";
            for(int i=0;i<rows.Length;i++){
                bool show=first+i<entries.Length;
                rows[i].Visible=show;
                if(!show){rows[i].Text="";continue;}
                var path=entries[first+i];
                rows[i].Text=rows[i].AccessibleName=current==""?path:Path.GetFileName(path);
                rows[i].Description=rows[i].AccessibleDescription=current==""?DriveDetail(path):"";
                rows[i].Invalidate();
            }
            Invalidate();
        }

        internal void Confirm()
        {
            try{
                string path=Resolve(address.Text);
                if(install){
                    string name=folderName.Text.Trim();
                    if(name=="" || name.EndsWith(".") || name.IndexOfAny(Path.GetInvalidFileNameChars())>=0 ||
                        Regex.IsMatch(name,@"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])\s*(\.|$)",RegexOptions.IgnoreCase)){
                        error="请填写有效的文件夹名称，不要包含盘符或路径分隔符。";
                        folderName.Focus();Invalidate();return;
                    }
                    var type=path[1]==':'?new DriveInfo(Path.GetPathRoot(path)).DriveType:DriveType.Unknown;
                    if(type!=DriveType.Fixed && type!=DriveType.Removable && type!=DriveType.Ram){
                        error="请选择可写入的本地磁盘。";Invalidate();return;
                    }
                    path=Path.Combine(path,name);
                    if(Directory.Exists(path) || File.Exists(path)){
                        error="该名称已被占用，请换个名称。已有便携版可点左下角“使用已有配置”。";
                        folderName.Focus();Invalidate();return;
                    }
                }
                SelectedPath=path;
                DialogResult=DialogResult.OK;
            }catch(Exception ex){ShowError(ex);}
        }

        void ShowError(Exception ex)
        {
            error=ex is UnauthorizedAccessException?"无法访问此目录，请选择有权限读取的文件夹。":
                "无法打开此目录，请检查路径或选择其他文件夹。";
            address.Focus();
            Invalidate();
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            Art.Init(g,factor);
            Art.Label(g,install?"选择安装位置":"选择数据目录",24,18,222,38,20,Art.Text,true);
            Art.Label(g,install?"选择磁盘或父目录，在下方填写新文件夹名":"选择含有 Packages 的目录，或直接粘贴路径",272,22,316,32,13,Art.Dim);
            Art.Box(g,26,70,466,41,7,Art.Panel,Art.Stroke);
            string count=entries.Length==0?"此目录为空":String.Format("{0} – {1}  /  {2}",
                first+1,Math.Min(entries.Length,first+rows.Length),entries.Length);
            Art.Label(g,count,176,118,244,30,13,Art.Soft,false,true);
            string hint="单击文件夹进入，确认后选择当前路径。";
            if(install){
                Art.Label(g,"文件夹名",26,342,80,34,14,Art.Dim);
                Art.Box(g,110,340,468,36,6,Art.Panel,Art.Stroke);
                string path=address.Text.Trim().Trim('"').TrimEnd('\\','/');
                hint=path==""?"请选择磁盘，或在上方粘贴已有文件夹的路径。":
                    "安装到   "+path+"\\"+folderName.Text.Trim();
            }
            Art.Label(g,error==""?hint:error,
                26,374,550,30,13,error==""?Art.Dim:Art.Gold);
            Art.Line(g,Art.Stroke,1,26,408,578,408);
        }
    }
}
