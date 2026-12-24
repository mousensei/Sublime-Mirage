# Sublime Mirage

**[⬇ 下载 Windows 一键安装程序（推荐）](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** · [发布说明与校验值](https://github.com/mousensei/Sublime-Mirage/releases/latest)

Windows 11 x64 · Sublime Text 4 · 自动备份原配置 · 支持一键还原

[English](README.en.md) · [MIT](LICENSE)

把菜单和窗口按钮收进文件标签栏，保留 Windows 任务栏。用 Ayu Mirage 配色、简体中文菜单和按层级着色的括号，给代码留出更多空间。

![窗口布局与括号配色示意图](docs/preview.svg)

*效果示意。字体、缩放和语言插件会影响实际显示。*

## 第一次安装

1. 下载并双击 **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**。新电脑无需提前安装编辑器、Package Control 或 Python。已打开 Sublime Text 时，请保存文件并退出所有窗口。
2. 选择 **完整同款** 或 **仅外观**。全新安装时，点 **更改位置**，选择磁盘或已有文件夹，填写新文件夹名，点 **确认位置**。例如选 D 盘并保留默认名称，就会安装到 `D:\Sublime Text (Mirage)`。
3. 核对安装路径，点击 **下载并安装**。组件齐全时按钮显示 **开始安装**。
4. 在「Ayu Mirage 主题已就绪」提示中点 **启动编辑器**。Windows 安装包已内置主题。中文菜单、文件图标和所选语言插件仍需联网下载，短暂显示英文菜单或原生标题栏时请稍候，无需重装。

以后建议从开始菜单的 **Sublime Text (Mirage)** 启动。安装器创建的快捷方式会等紧凑标题栏就绪后再显示窗口。状态栏和右侧代码缩略图默认隐藏，可在 **视图** 菜单中重新开启，之后新建窗口和重启时沿用你的选择。

| 当前电脑 | 安装器会做什么 |
| --- | --- |
| 没有检测到 Sublime Text 4 | 从[官网](https://www.sublimetext.com/download)下载 Windows x64 便携版 Build 4215，在所选位置安装，创建开始菜单快捷方式，并安装 Package Control |
| 有编辑器，缺少 Package Control | 从 [Sublime HQ](https://github.com/sublimehq/package_control/releases/tag/4.2.8) 下载安装 Package Control 4.2.8，保留原编辑器 |
| 已有两个组件 | 直接备份和应用预设，跳过组件下载 |

- 默认安装到 `%LOCALAPPDATA%\Programs\Sublime Text (Mirage)`。点 **更改位置** 可查看盘符和可用空间。请选择可写的本地磁盘，目标文件夹由安装程序新建，遇到同名文件或文件夹会提示改名。
- 安装程序在 `%LOCALAPPDATA%\Sublime Mirage\portable.txt` 记录最近一次成功安装的便携版位置，用于再次检测和还原。还原会保留编辑器和这个位置记录。
- 已有便携版时，点 **更改目录** 选择它的 `Data` 文件夹。若首页显示 **更改位置**，在位置选择框左下角点 **使用已有配置**。反过来，也可以在配置目录选择框点 **全新安装到其他位置**。
- 自动启动仅适用于通过校验的 Build 4215，其他版本请手动打开。Sublime Text 可免费评估，持续使用需[购买许可](https://www.sublimetext.com/download)。不会自动购买或更改默认应用。
- 下载后会核对 SHA-256。请确保可以访问 Sublime Text 官网、GitHub 和 Package Control。完整模式下，部分语言工具可能另有安装提示。
- 可选字体为 [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases)。未检测到时保留原字体，两种模式都使用 16 号字号。

![Ayu Mirage 中文安装界面](docs/installer.png)

## Windows 浅色模式下的显示

Windows 可以继续用浅色。安装器、目录选择框和启动提示保持深色。点击 **更改目录** 后，可以逐级打开文件夹，也可以粘贴完整路径，再点 **选择此目录**。

使用 Ayu Mirage 时，分栏或手动恢复的原生标题栏仍为深色。预设也会为 Sublime 界面线程上的标准对话框设置深色标题栏。切换主题或卸载时会撤销覆盖，系统高对比度模式下会暂停标题栏配色。

单个已修改文件的 **Save Changes?** 确认框使用深色背景和暖黄色焦点按钮。保存、放弃、取消仍由原生对话框处理。高对比度模式、未识别的布局或绘制失败时保留原生界面。“打开”“另存为”和其他确认框内部仍可能是浅色。预设不会改变 Windows 个性化设置、任务栏、权限提示或其他应用。

| 功能 | 完整同款 | 仅外观 |
| --- | :---: | :---: |
| Ayu Mirage、A File Icon、中文菜单 | ✓ | ✓ |
| 紧凑标签栏、深色菜单、彩虹括号 | ✓ | ✓ |
| 默认隐藏底部状态栏和右侧代码缩略图 | ✓ | ✓ |
| 圆角光标、多选区光标、深色保存确认框 | ✓ | ✓ |
| 关闭最后一个标签时关窗，正常退出后不恢复上次的标签 | ✓ | ✓ |
| 按窗口宽度自动换行、ConvertToUTF8 | ✓ | 保留原设置 |
| Java、Python、JS/TS、HTML、CSS、JSON 补全 | ✓ | 保留原设置 |
| 按 **Ctrl + Alt + L** 格式化当前文件，Python 使用 Ruff | ✓ | 保留原设置 |
| 隐藏 LSP 诊断、悬停、参数提示，关闭自动格式化 | ✓ | 保留原设置 |

**已有开发环境建议选择「仅外观」。** 完整预设会更改全局 LSP 设置，并关闭所列语言的重命名、跳转定义、查找引用等能力。语言服务器仍可能在后台分析文件。Java 需另备适用于 [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls) 的 JDK，部分服务器会提示安装 Node.js。

## 平时怎么用

- 关闭最后一个标签时，当前窗口会一起关闭，即使侧边栏打开了文件夹。点击右上角 **×** 会关闭当前窗口的所有标签，其他窗口不受影响。
- 有未保存的修改时，按提示选择保存、放弃或取消。两种模式都关闭了热退出，正常重启不会自动恢复上次的标签。升级前请先保存需要保留的内容。
- 完整模式下，输入字母时不自动弹出候选列表。按 **Alt + /** 手动补全，按 **Esc** 收起。若已有补全绑定或快捷键冲突，保留原绑定。仅外观模式不修改补全。
- 圆角光标会淡入淡出，支持行中、行尾、多光标和反向选择。覆盖输入、只读视图或绘制失败时使用原生光标。可在用户设置里把 `mirage_round_end` 或 `mirage_save_prompt` 设为 `false`，分别停用圆角光标或深色保存提示。

- **Ctrl + Alt + L** 格式化整个文件。若用户快捷键已占用或已绑定格式化命令，安装器会保留原绑定。也可以按 **Ctrl + Shift + P** 运行 `LSP: Format File`。只想整理选中部分时，在支持选区格式化的语言中运行 `LSP: Format Selection`。
- Python 补全由 Pyright 提供。[LSP-ruff](https://packagecontrol.io/packages/LSP-ruff) 首次启动时需要联网安装 Ruff，只用于手动格式化。预设关闭 Ruff 检查、快速修复和导入排序，保存、粘贴或输入时不会自动格式化。

- 拖动标签栏空白处移动窗口，双击空白处最大化或还原。左侧菜单按钮展开下拉菜单，编辑区和标签支持深色右键菜单。
- **Ctrl + Alt + Shift + T** 切换系统标题栏。快捷键冲突时保留原绑定，在命令面板搜索 **Toggle Title Bar**。
- 分栏时所有窗口暂用原生标题栏。全部回到单栏后自动恢复。切换到其他主题时也会停用紧凑布局。
- 圆括号、方括号、花括号分别按嵌套深度循环使用六种颜色。忽略字符串和注释，不加左侧标记。超过 4,194,304 个字符或 50,000 个括号候选时跳过着色。
- 若助手异常退出，原生窗口会恢复。排查后关闭再开启紧凑模式，或重启编辑器。个别第三方动态菜单项可能只在原生菜单可用。

## 双击文件找不到程序怎么办

换盘或重装后，如果 Windows 还在调用已删除的编辑器或旧版 Mirage 启动器，安装完成时会提示 **修复双击打开**。确认路径后点 **修复打开命令**，也可以跳过。已有安装可重新运行新版安装程序，在「卸载并还原」页面点 **修复双击打开**，无需先卸载。若移动过便携版，请先用 **更改目录** 选中当前的 `Data`。

修复会把当前用户的 Sublime Text 打开命令直接指向所选编辑器，适用于所有已使用该命令的文件。它保留 Windows 的默认应用选择和自定义命令。还原预设会保留可用的编辑器和已修复的直接打开命令。若文件从未关联过 Sublime Text，请在资源管理器中右键选择 **打开方式**。

## 可选的双击启动器

若安装后检测到当前编辑器的标准打开命令，可以勾选 **双击文件时也等紧凑标题栏就绪后再显示窗口** 并确认。也可按 **Ctrl + Shift + P**，搜索 **Toggle File Launcher**，确认后启用。再次运行可停用。两种模式默认都不会修改文件关联。

- 仅适用于已经通过标准打开命令关联到当前 Sublime Text 的文件。已有自定义命令或其他编辑器关联时会跳过。保留 Windows 默认应用选择。
- 启用时，使用 Windows 自带的 .NET Framework 编译器在本机生成启动器，读取本机编辑器的原始多尺寸图标，在数据目录的 `MirageLauncher` 中记录原命令，并设置当前用户的打开命令。停用或卸载时移除本工具的覆盖，保留后来更改的命令。
- 冷启动时，启动器等待紧凑标题栏就绪，约 4 秒超时后显示原生窗口。直接运行 sublime_text.exe 或指向它的旧快捷方式会绕过等待。启动器可识别随便携目录一起移动的同一版本编辑器。原程序丢失时，也会检查最近一次安装记录并校验文件。若 Windows 已找不到启动器本身，请按上面的步骤修复。

## 撤销与升级

退出 Sublime Text，再次运行 **Sublime-Mirage-Setup.exe**。选中原数据目录，点击 **卸载并还原**。同样支持 v1.0.0 脚本创建的备份。切换模式前先还原，再重新打开安装程序。

从旧版升级时，先用新版安装器还原，再重新运行并选择所需模式。还原会保留编辑器、开始菜单快捷方式和 Package Control。仅 EXE 支持自动补齐组件，脚本 ZIP 仍需提前安装编辑器和 Package Control。

- 常规安装的数据目录是 `%APPDATA%\Sublime Text`，便携版使用程序旁的 `Data`。安装前的配置和撤销记录存放在该目录的 `Sublime-Mirage-Backup`，撤销后添加时间戳保留。备份仅供本机使用。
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
