# Sublime Mirage

**[⬇ 下载 Windows 一键安装版（推荐）](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Windows-x64.zip)** · [发布说明与校验值](https://github.com/mousensei/Sublime-Mirage/releases/latest)

Windows 11 x64 · Sublime Text 4 · 自动备份原配置 · 支持一键还原

[English](README.en.md) · [MIT](LICENSE)

把菜单和窗口按钮收进文件标签栏，保留 Windows 任务栏。用 Ayu Mirage 配色、简体中文菜单和按层级着色的括号，给代码留出更多空间。

![窗口布局与括号配色示意图](docs/preview.svg)

*效果示意。字体、缩放和语言插件会影响实际显示。*

## 第一次安装

1. 安装并启动 [Sublime Text 4](https://www.sublimetext.com/download)。按 **Ctrl + Shift + P**，运行 **Install Package Control**。已经安装的用户可跳过。[官方安装说明](https://packagecontrol.io/installation)
2. 下载 [Windows 一键安装版](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Windows-x64.zip)，将 ZIP 文件完整解压。**Code → Download ZIP** 提供给需要修改代码的开发者。
3. 可选：先安装 [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases)。安装器检测到它会设为 16 号字体，缺少时保留原字体并使用 16 号字号。
4. 保存工作，退出所有 Sublime Text 窗口。双击 **install.cmd**，选择 **1** 或 **2**。使用普通用户权限即可。
5. 启动 Sublime Text，保持联网，等 [Package Control](https://packagecontrol.io/docs/syncing) 安装插件。Ayu 和文件图标就绪后自动切换。首次完成后重启一次。

| 功能 | 1 · 完整同款 | 2 · 仅外观 |
| --- | :---: | :---: |
| Ayu Mirage、A File Icon、中文菜单 | ✓ | ✓ |
| 紧凑标签栏、深色菜单、彩虹括号 | ✓ | ✓ |
| 按窗口宽度自动换行、ConvertToUTF8 | ✓ | 保留原设置 |
| Java、Python、JS/TS、HTML、CSS、JSON 补全 | ✓ | 保留原设置 |
| 隐藏 LSP 诊断、悬停、参数提示，关闭自动格式化 | ✓ | 保留原设置 |

**已有开发环境建议从 2 开始。** 完整预设会更改全局 LSP 设置，并关闭所列语言的重命名、跳转定义、查找引用等能力。语言服务器仍可能在后台分析文件。Java 需另备适用于 [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls) 的 JDK，部分服务器会提示安装 Node.js。

## 平时怎么用

- 拖动标签栏空白处移动窗口，双击空白处最大化或还原。左侧菜单按钮展开下拉菜单，编辑区和标签支持深色右键菜单。
- **Ctrl + Alt + Shift + T** 切换系统标题栏。快捷键冲突时保留原绑定，在命令面板搜索 **Toggle Title Bar**。
- 分栏时所有窗口暂用原生标题栏。全部回到单栏后自动恢复。切换到其他主题时也会停用紧凑布局。
- 圆括号、方括号、花括号分别按嵌套深度循环使用六种颜色。忽略字符串和注释，不加左侧标记。超过 4,194,304 个字符或 50,000 个括号候选时跳过着色。
- 若助手异常退出，原生窗口会恢复。排查后关闭再开启紧凑模式，或重启编辑器。个别第三方动态菜单项可能只在原生菜单可用。

## 撤销与升级

退出 Sublime Text，双击 **uninstall.cmd**，按 **Y**。切换安装模式或升级前先撤销旧版。请保留解压目录。

- 默认数据路径为 `%APPDATA%\Sublime Text`。安装前的配置和撤销记录存放在该目录的 `Sublime-Mirage-Backup`，撤销后添加时间戳保留。备份仅供本机使用。
- 脚本合并设置、Package Control 插件清单、快捷键和标签右键菜单。修改的设置文件会重新排版，原注释留在备份里。若检测到不同内容的同名自定义主题或代码，安装将停止，先自行备份并处理冲突。
- 未改动的文件按原始字节还原。安装后另行调整的设置尽量保留，手改过的插件文件会提示并保留。脚本不会直接删除第三方插件、字体或开发环境。插件自身生成的数据可能保留。
- 发行包未签名。请从可信仓库获取，按发布页提供的 SHA-256 校验。也可检查源码后按下方步骤自行构建。

## 源码与验证

Windows 一键安装版已包含窗口助手所需的 Python 运行环境。源码版需要自行安装 Windows x64 Python 3.10+ 和 Tk。已测试 Sublime Text 4215、Ayu 6.2.1、Python 3.12、Windows 11。自定义路径可加 `--data "D:\Sublime Text\Data"`，指向含 `Packages` 的目录，运行前请关闭对应实例。

```powershell
py -3 -I -B mirage.py appearance
# 完整模式用 full，撤销用 uninstall
py -3 -I -B -m unittest discover -s tests -v
```

[构建 Windows 发行包](docs/RELEASE.md) · [第三方组件](NOTICE.md) · [English](README.en.md)
