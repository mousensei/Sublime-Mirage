using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace MirageSetup
{
    internal sealed class ToolInfo
    {
        static readonly Dictionary<string,string> LanguagesById=new Dictionary<string,string>{
            {"ruff","Python"},{"biome","JavaScript、TypeScript、CSS"},{"clang-format","C、C++、Java"},
            {"prettier","HTML"},{"sql-formatter","SQL"},{"prettier-xml","XML"}
        };
        internal static bool ValidId(string id){return id!=null && LanguagesById.ContainsKey(id);}
        internal readonly string Id,Name,Version,Status,Size,Source;
        internal string Languages {get {return LanguagesById[Id];}}
        internal string Dependencies {get {
            return Id=="prettier" || Id=="prettier-xml" || Id=="sql-formatter"?
                "需要 Node.js 18+（PATH）":"无需额外运行环境";
        }}
        internal bool CanInstall {get {return Status!="external";}}
        internal bool CanRemove {get {return Status=="managed" || Status=="update";}}
        internal string State {get {
            return Status=="external"?"外部工具":Status=="managed"?"已安装":Status=="update"?"可更新":"未安装";
        }}
        ToolInfo(string[] fields)
        {
            Id=fields[0]; Name=fields[1]; Version=fields[2]; Status=fields[3]; Size=fields[4]; Source=fields[5];
        }

        internal static ToolInfo[] Parse(string output)
        {
            var result=new List<ToolInfo>();
            var seen=new HashSet<string>();
            foreach(string line in output.Split(new[]{'\r','\n'},StringSplitOptions.RemoveEmptyEntries)){
                var fields=line.Split('\t');
                if(fields.Length!=6 || !ValidId(fields[0]) || !seen.Add(fields[0]) ||
                    (fields[3]!="external" && fields[3]!="managed" && fields[3]!="missing" && fields[3]!="update"))
                    throw new InvalidDataException("无法识别格式化工具清单，请重新检测。");
                result.Add(new ToolInfo(fields));
            }
            return result.ToArray();
        }
    }

    internal sealed class ComponentPrompt : MirageDialog
    {
        readonly string heading,summary,source,detail,note;

        internal ComponentPrompt(ToolInfo tool,float scale) : base("格式化工具",552,296,scale)
        {
            heading=tool.Name+"  ·  "+tool.State;
            string size=tool.Size.Contains("下载")?tool.Size:"下载 "+tool.Size;
            summary=tool.CanInstall?"版本 "+tool.Version+"    /    "+size:
                "由外部提供，Mirage 不会安装、更新或移除这份工具。";
            Uri url;
            if(Uri.TryCreate(tool.Source,UriKind.Absolute,out url) && url.Scheme=="https")
                source=tool.CanInstall?"下载来源    "+url.Host:"来源    系统 PATH";
            else source="来源    "+tool.Source;
            detail=(tool.CanRemove?"移除将影响    ":"适用语言    ")+tool.Languages+
                (tool.CanInstall?"    /    "+tool.Dependencies:"");
            note=tool.CanInstall?"安装时联网下载并校验。仅管理 Mirage 私有副本，不修改系统 PATH。":"";
            AddActions(tool.CanRemove,!tool.CanInstall?null:
                tool.Status=="update"?"下载更新":tool.CanRemove?"重新安装":"下载并安装");
        }

        internal ComponentPrompt(bool enabled,float scale) : base("语言服务",552,296,scale)
        {
            heading=enabled?"禁用 LSP？":"启用 LSP？";
            summary=enabled?"将关闭 Mirage 管理的语言服务和开发环境检测。":
                "启用后，Mirage 会按需检测 Windows 和 WSL 开发环境。";
            source=enabled?"保留原有个人配置和第三方插件。":"下次启动编辑器时，Package Control 将联网下载相关插件。";
            detail="独立格式化和基础补全无需 LSP。";
            note="更改将保留首次安装前的配置备份。";
            AddActions(false,enabled?"禁用 LSP":"启用 LSP");
        }

        void AddActions(bool remove,string action)
        {
            AccessibleName=heading;
            AccessibleDescription=String.Join("  ",summary,source,detail,note);
            AcceptButton=CancelButton=ButtonAt("back",action==null?"关闭":"取消",action==null?428:290,230,100,42,
                ()=>DialogResult=DialogResult.Cancel);
            if(remove)ButtonAt("restore","移除副本",24,230,126,42,()=>DialogResult=DialogResult.No);
            if(action!=null)ButtonAt("primary",action,402,230,126,42,()=>DialogResult=DialogResult.OK);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            var g=e.Graphics;
            Art.Init(g,factor);
            Art.Label(g,heading,24,15,506,40,21,Art.Text,true);
            Art.Label(g,summary,24,56,506,32,14,Art.Dim);
            Art.Box(g,24,94,504,52,7,Art.Panel,Art.Stroke);
            Art.Label(g,source,36,96,480,48,13,Art.Blue,false,false,true);
            Art.Label(g,detail,24,152,506,32,14,Art.Gold);
            Art.Label(g,note,24,182,506,32,13,Art.Dim);
        }
    }

    internal sealed partial class Setup
    {
        readonly List<Choice> componentRows=new List<Choice>();
        bool componentBusy;

        internal void ShowComponents(ToolInfo[] tools)
        {
            foreach(var row in componentRows)row.Dispose();
            componentRows.Clear();
            AddRow("LSP",profile.HasLsp?"已启用":"未启用",profile.HasLsp,null);
            foreach(var tool in tools)AddRow(tool.Name,tool.State,tool.CanRemove,tool);
            SetPage(ScreenMode.Components);
        }

        void AddRow(string name,string status,bool active,ToolInfo tool)
        {
            var row=Add("component",name,status,322,100+componentRows.Count*46,500,42,()=>ChangeComponent(tool));
            row.Subtitle=tool==null?"语言服务":tool.Languages;
            row.AccessibleDescription=row.Subtitle+"，"+status;
            row.Selected=active;
            componentRows.Add(row);
        }

        void OpenComponents(){ManageComponents("tools",null);}

        void ChangeComponent(ToolInfo tool)
        {
            using(var dialog=tool==null?new ComponentPrompt(profile.HasLsp,scale):new ComponentPrompt(tool,scale)){
                var result=dialog.ShowDialog(this);
                if(result==DialogResult.OK){
                    if(tool==null)ManageComponents(profile.LspAction,null);
                    else if(tool.CanInstall)ManageComponents("tool-install",tool);
                }else if(result==DialogResult.No && tool!=null && tool.CanRemove)
                    ManageComponents("tool-remove",tool);
            }
        }

        async void ManageComponents(string mode,ToolInfo tool)
        {
            if(componentBusy || !profile.CanManageComponents)return;
            try{
                string root=profile.Root, editor=profile.Editor;
                bool enabled=profile.HasLsp;
                profile.Scan();
                if(root!=profile.Root || editor!=profile.Editor || enabled!=profile.HasLsp || !profile.CanManageComponents){
                    RefreshStatus();return;
                }
                componentBusy=true;percent=0;
                stage=mode=="tools"?"正在读取组件清单":tool==null?"正在更新语言服务":
                    (mode=="tool-remove"?"正在移除 ":"正在下载并校验 ")+tool.Name;
                SetPage(ScreenMode.Progress);
                IProgress<int> progress=new Progress<int>(value=>{
                    if(componentBusy){percent=value;Invalidate();}
                });
                string warning="";
                if(mode!="tools"){
                    warning=await Task.Run(()=>Engine.Run(root,mode,(n,t)=>progress.Report(n*8/10),profile,
                        tool==null?null:tool.Id));
                    profile.Scan();
                    if(!profile.CanManageComponents || profile.Root!=root){RefreshStatus();return;}
                }
                stage="正在读取组件清单";Invalidate();
                int start=mode=="tools"?0:80;
                string rows=await Task.Run(()=>Engine.Run(root,"tools",(n,t)=>progress.Report(start+n*(100-start)/100)));
                ShowComponents(ToolInfo.Parse(rows));
                if(warning!="")using(var notice=new Notice("已更新组件",warning,scale))notice.ShowDialog(this);
            }catch(Exception ex){Failure(ex);}
            finally{componentBusy=false;}
        }
    }
}
