using System;
using System.Drawing;
using System.Windows.Forms;

namespace MirageSetup
{
    internal sealed partial class Setup
    {
        void Title(Graphics g,string heading,string desc)
        {
            Art.Label(g,heading,319,25,510,44,25,Art.Text,true);
            Art.Label(g,desc,320,65,510,25,14,Art.Dim);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            var g=e.Graphics;
            g.Clear(Art.Bg);
            Art.Init(g,scale);
            Art.Landscape(g);
            if(page==ScreenMode.Select || page==ScreenMode.Restore || page==ScreenMode.Manage){
                if(page==ScreenMode.Select){
                    Title(g,profile.Installed?"切换安装模式":"选择安装方式",profile.Installed?
                        (profile.SameVersion?"切换时保留个人设置和原始备份。":"切换时将一并更新到 v"+Profile.ReleaseVersion+"，保留原始备份。"):profile.Need==Requirement.Editor?
                        "将从官网下载评估版。持续使用 Sublime Text 需购买许可。":
                        "安装前自动备份配置，以后可用本程序还原。");
                    Art.Label(g,appearance?"保留会话恢复、关闭窗口、自动换行与代码补全设置。":"关闭最后一个标签时关窗，重启不恢复标签。",
                        322,286,510,28,13,appearance?Art.Dim:Art.Gold);
                }else if(page==ScreenMode.Manage){
                    Title(g,"管理 Sublime Mirage","已安装 "+profile.VersionLabel+"    /    当前模式为"+profile.ModeLabel);
                    Art.Box(g,322,110,500,123,10,Art.Panel,Art.Stroke);
                    string heading=profile.Newer?"当前版本较新":profile.SameVersion?"修复当前安装":"更新至 v"+Profile.ReleaseVersion;
                    Art.Label(g,heading,343,124,450,33,17,Art.Text,true);
                    string details=profile.Newer?"为保护现有配置，此安装程序不会降级。":
                        "保留个人设置和首次安装前的备份。\n"+(profile.IsAppearance?
                        "切换到轻量体验后，可按需安装格式化工具和 LSP。":
                        !profile.SameVersion?"升级为轻量体验，默认关闭 LSP，之后可在可选组件中启用。":
                        profile.HasLsp?"已启用 LSP，将按需检测 Windows 和 WSL 开发环境。":
                        "JSON 格式化已内置，其他格式化工具和 LSP 可单独选装。");
                    Art.Label(g,details,343,160,455,59,14,Art.Dim,false,false,true);
                }else{
                    Title(g,"卸载并还原","此目录已经安装过 Sublime Mirage。");
                    Art.Box(g,322,110,500,184,10,Art.Panel,Art.Stroke);
                    Art.Label(g,"将恢复安装前的配置",342,125,450,32,17,Art.Text,true);
                    Art.Label(g,"保留 Sublime Text、Package Control 和字体。\n安装后手动修改的设置会尽量保留。\n还原后，原备份仍保存在数据目录中。",
                        342,161,455,83,14,Art.Dim,false,false,true);
                    Art.Label(g,"如需更改编辑习惯，返回后选择“切换安装模式”即可。",342,246,459,32,13,Art.Gold);
                }
                Art.Line(g,Art.Stroke,1,322,321,822,321);
                bool ok=profile.Need==Requirement.Ready && !profile.Newer;
                var tint=ok?Art.Mint:Art.Gold;
                Art.Disc(g,tint,332,348,8);
                if(ok) Art.Line(g,Art.Panel,1.8f,328,348,331,351,336,345);
                else {Art.Line(g,Art.Panel,2,332,344,332,349);Art.Disc(g,Art.Panel,332,352,1);}
                Art.Label(g,status,347,332,action!=""?355:468,32,13.5f,tint);
                Art.Label(g,profile.ChoosingInstall?"安装目录":"配置目录",321,375,75,32,13,Art.Dim);
                string folder=profile.ChoosingInstall?profile.PortableDir:profile.Root;
                if(profile.IsPortable && profile.PortableDir==Profile.DefaultPortable)
                    folder=@"%LOCALAPPDATA%\Programs\Sublime Text (Mirage)"+(profile.ChoosingInstall?"":@"\Data");
                else if(folder==Profile.DefaultRoot)folder=@"%APPDATA%\Sublime Text";
                Art.Label(g,folder,397,371,323,41,13,Art.Dim,false,false,true,"Segoe UI");
            }else if(page==ScreenMode.Components){
                Title(g,"可选组件","点击查看版本、来源和大小。JSON 格式化已内置，外部工具仅供查看。");
            }else if(page==ScreenMode.Help){
                Title(g,"自动安装详情","仅下载缺少的组件，写入前校验文件。");
                var steps=new[]{
                    profile.Need==Requirement.Editor?
                        "从官网下载 Sublime Text Build 4215 便携版，安装到所选位置，并创建开始菜单快捷方式。":
                        "使用已有的 Sublime Text，保留现有程序文件。",
                    "安装包已包含 Ayu Mirage 主题。首次启动时，Package Control 会联网下载中文菜单、文件图标等插件。",
                    "还原时保留编辑器和 Package Control。不会更改默认应用或系统环境变量。"};
                for(int i=0;i<3;i++){
                    Art.Disc(g,Art.C(0x473e34),342,150+76*i,17);
                    Art.Label(g,(i+1).ToString(),325,133+76*i,34,34,15,Art.Gold,true,true);
                    Art.Label(g,steps[i],373,120+76*i,445,60,14,Art.Text,false,false,true);
                }
            }else if(page==ScreenMode.Progress){
                Title(g,componentBusy?"正在管理组件":restoring?"正在还原配置":maintaining?"正在更新配置":"正在安装","请保持此窗口打开，暂时不要启动 Sublime Text。");
                Art.Label(g,stage,322,200,375,36,16,Art.Text,true);
                Art.Label(g,percent+"%",737,200,84,36,20,Art.Gold,true,true);
                Art.Box(g,323,251,496,10,5,Art.Stroke,Color.Transparent);
                if(percent>0) Art.Box(g,323,251,Math.Max(10,496*percent/100),10,5,Art.Gold,Color.Transparent);
                if(!restoring && !maintaining && !componentBusy)Art.Label(g,FirstRunPrompt.Tip,322,288,498,70,14,Art.Dim,false,false,true);
            }else{
                bool ok=page==ScreenMode.Done;
                Color ink=ok?Art.Mint:Art.Gold;
                Art.Disc(g,Color.FromArgb(30,ink),353,72,31);
                if(ok)Art.Line(g,ink,3.5f,340,72,350,82,367,62);
                else Art.Label(g,"!",323,40,60,62,32,ink,true,true);
                Art.Label(g,ok?(restoring?"已还原原有配置":maintaining?"配置已更新":"配置安装完成"):"操作未完成",319,122,501,50,25,Art.Text,true);
                string desc=ok?(restoring?"现在可以重新打开 Sublime Text。备份已在数据目录中归档。":
                    maintaining?"当前模式为"+(appearance?"仅外观":InstallMode=="update-full"?"轻量体验 + LSP":"轻量体验")+"。请重新打开 Sublime Text。":(started?"已启动 Sublime Text。\n":"请打开 Sublime Text。\n")+FirstRunPrompt.Tip):message;
                Art.Label(g,desc,321,178,500,ok?86:203,15,Art.Dim,false,false,true);
                if(ok){
                    Art.Label(g,message,321,270,500,85,13,Art.Gold,false,false,true);
                    if(!restoring)Art.Label(g,"请保留此安装程序，日后再次打开即可卸载并还原。",321,365,500,36,13,Art.Dim);
                }
            }
            Art.Line(g,Art.Stroke,1,284,431,860,431);
        }
    }
}
