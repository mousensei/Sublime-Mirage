<div align="center">
  <img src="docs/sublime-mirage-brand.svg" alt="Sublime Mirage" height="80" />

  <p><strong>打开即读，随手可改。适用于 Windows 11 x64 的 Sublime Text 4 中文阅读预设。</strong></p>

  <p>
    <img src="https://img.shields.io/badge/version-v2.0.0-CA8600?style=flat-square" alt="version" />
    <img src="https://img.shields.io/badge/platform-Windows%2011%20x64-0EA5E9?style=flat-square" alt="platform" />
    <img src="https://img.shields.io/badge/target-Sublime%20Text%204-D97706?style=flat-square" alt="target" />
    <img src="https://img.shields.io/badge/license-MIT-64748B?style=flat-square" alt="license" />
  </p>

  <p>
    <strong>
      <a href="#快速开始">快速开始</a> ·
      <a href="#核心特性">核心特性</a> ·
      <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe">下载安装程序</a> ·
      <a href="README.en.md">English</a>
    </strong>
  </p>
</div>

<p align="center">
  <img src="docs/preview-editor.png" alt="Sublime Mirage 紧凑标签栏、深色菜单与彩虹括号效果示意" width="900" />
  <br />
  <sub><em>布局与括号配色示意；字体、系统缩放与语言插件会影响实际渲染效果。</em></sub>
</p>

本分支为 2.0 开发版。[产品需求与验收](docs/PRD.md) · [阅读样式预览](docs/Mirage.html)。下方发布页指向最新已发布版本，版本号请以下载页为准。

## 为什么选择 Sublime Mirage

| 常见痛点 | Sublime Mirage 解法 |
| --- | --- |
| 新电脑从零配置 Sublime Text 4、Package Control、主题与中文菜单步骤繁琐 | 一个图形化安装程序全自动补齐缺失组件，并内置 Ayu 6.2.1，首次启动即现深色主题 |
| 原生标题栏与菜单栏占用大量纵向空间，代码视野受限 | 将菜单入口与窗口按钮收进文件标签栏，同时完整保留 Windows 任务栏 |
| Windows 浅色模式下，编辑器标题栏、右键菜单与保存弹窗仍刺眼发白 | 浅色系统下也保持深色标题栏、深色菜单与暖黄焦点保存确认框，不改动系统主题 |
| 只想看一个文件 | 无需配置项目或语言服务器。按 Ctrl+R 查看文件大纲，F12 跳转到文件内定义 |
| 套用第三方配置后难回滚，担心覆盖原有插件和个人习惯 | 安装前备份受管变更，支持还原并保留原有编辑器与第三方包 |

## 核心特性

- **紧凑标签栏与深色菜单**：把下拉菜单和最小化/最大化/关闭按钮融入标签行，默认隐藏底部状态栏和右侧代码缩略图（在「视图」中重新开启后会自动记住偏好）。
- **预装 Ayu Mirage 与彩虹括号**：Windows 安装包内置 Ayu 6.2.1 主题，免去首次等待；圆括号、方括号、花括号按嵌套深度各自循环六种配色，自动跳过字符串和注释。
- **Windows 浅色模式深度适配**：无需切换系统深色模式，安装器、目录选择框、分栏时的原生标题栏、标准对话框标题栏、单文件 **Save Changes?** 确认框和标准单按钮提示框均保持深色视觉。
- **圆角光标与克制的编辑体验**：支持行中、行尾、多光标与反向选择的淡入淡出圆角光标。轻量体验会在关闭最后一个标签时关窗，仅外观沿用原有退出和会话恢复设置。
- **安全合并与一键还原**：智能合并设置、插件清单与快捷键，遇到同名自定义文件主动中止防覆盖；所有改动均可从安装程序一键还原。

## 轻量体验和仅外观

**轻量体验**默认推荐。资源管理器双击打开散文件，保留原生多标签操作。文件树、状态栏和缩略图默认收起。重新打开已关闭的普通文件从首行开始，跳转和返回仍保留目标位置。源码和正文按窗口软换行，日志、CSV、TSV 默认不换行。Sublime 在 UTF 检测失败时尝试 GB18030，覆盖常见 GBK 文件。编码识别有误时，先保存或备份改动，再用「文件 → 使用编码重新打开」。

**仅外观**应用主题、中文菜单、字号、缩进线和括号增强。保留原本的会话、换行、导航和格式化习惯。已有的插件可能继续运行。

### 独立格式化

按 **Ctrl+Alt+L** 处理当前缓冲区，按 **Ctrl+Z** 一次撤销。不会自动保存或另开预览。等待期间关闭、改名或继续编辑会丢弃过期结果。超过 4,194,304 字符的输入跳过格式化。请在保存前检查结果。

| 文件 | 工具 | 适用范围 |
|---|---|---|
| JSON | 内置 | 严格 JSON，保留重复键、转义、数字原文和字段顺序 |
| Python | Ruff | 仅格式化，无需 Pyright |
| JavaScript、TypeScript、CSS | Biome | 共用一个可执行文件 |
| Java、C、C++ | clang-format | 共用一个可执行文件，无需 JDK。复杂条件编译可能触发括号保护 |
| HTML | Prettier | 需 Windows PATH 中的 Node.js 18+ |
| SQL | sql-formatter | 同上，仅处理单条标准 SELECT 或 WITH 查询 |
| XML | Prettier + XML 插件 | 同上，严格保留内容空白，跳过 DOCTYPE |

首次请求会优先复用已有工具。确认后从 PyPI 或 npm 下载固定版本并核对 SHA-256，放在数据目录的 `Mirage Tools` 下。代码仅在本地处理。保存工作，退出编辑器，再从安装器的「可选组件」查看、更新或移除私有副本。外部工具只读。需要清理私有工具时请在卸载预设前移除，否则保留供重装复用。

![可选组件管理示意](docs/components.png)

可在 `Packages/User/MirageEnvironment.sublime-settings` 的 `formatters` 对象中按工具 ID 指定受信任的绝对路径，例如 `{"formatters":{"ruff":"D:/Tools/ruff.exe"}}`。Ruff、Biome 和 clang-format 可按环境策略查找运行中的 WSL 发行版。设 `"policy":"windows_only"` 可限制为 Windows。仅格式化当前文本，不执行项目脚本或加载项目中的格式化插件。

### 可选语言服务

轻量体验默认不安装 LSP。需要语义能力时，在安装器的「可选组件」启用 LSP。此操作会应用全局 LSP 偏好，安装语言适配器并开启开发环境检测。已启用的服务可以在后台分析文件。禁用后独立格式化仍可用。

**开发环境检测**　按 **Ctrl + Shift + P** 搜索「开发环境检测」，可查看当前窗口各语言的选择结果，切换自动、优先 Windows、优先 WSL 或仅 Windows。首次打开对应文件时才检测。补装工具或启动 WSL 后，运行「重新检测语言服务」即可在当前窗口重试。

- 自动模式优先沿用有效的显式配置。普通文件先查 Windows，找不到再查运行中的 WSL。通过 `\\wsl.localhost\发行版\` 或 `\\wsl$\发行版\` 打开的文件优先使用对应发行版。默认不唤醒已停止的 WSL。建议不同发行版的项目分窗口打开。
- 两边都缺少兼容环境时，该服务在当前窗口暂停，保留语法高亮和基础编辑，不弹出缺少运行环境的对话框。检测仅针对语言服务，不会切换构建命令、终端或系统 `PATH`。第三方插件依然可能下载自身依赖，或报告其他错误。
- 当前 Java 服务需要 JDK 25 或更新版本。Windows 会检查 JDK 设置、`JAVA_HOME`、`PATH` 和常用安装目录，包括带编译器的 IDEA 运行时。WSL 可用现有的 `jdtls`，或复用 LSP-jdtls 的 Linux 启动文件。插件下载过程中，遇到连接中断、超时或文件不完整时最多重试两次，保持证书校验开启。
- WSL 需要 `/usr/bin/python3`、默认的 `/mnt` 盘符挂载和对应服务命令。支持 `PATH` 和 mise，检测不加载交互式 shell 配置。Pyright、TypeScript、HTML、CSS、JSON 分别需要 Node.js 和 `pyright-langserver`、`typescript-language-server`、`vscode-html-language-server`、`vscode-css-language-server`、`vscode-json-language-server`。Python 格式化单独检测 `ruff`，项目解释器优先选择 `.venv/bin/python`。

## 快速开始

1. 下载并运行 **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**（[查看发布说明与 SHA-256 校验值](https://github.com/mousensei/Sublime-Mirage/releases/latest)）。新电脑无需预先安装 Sublime Text、Package Control 或 Python；若编辑器正在运行，请先保存文件并退出所有窗口。
2. 选择 **轻量体验**（推荐）或 **仅外观**。全新安装时可点 **更改位置** 选择磁盘或已有文件夹并填写新文件夹名（例如选 D 盘并保留默认名称，将安装到 `D:\Sublime Text (Mirage)`）。
3. 核对路径后点击 **下载并安装**（组件齐全时显示 **开始安装**）。
4. 在「Ayu Mirage 主题已就绪」提示中点击 **启动编辑器**。检测到当前编辑器的标准打开命令时，双击启动器默认勾选，点 **稍后启动** 也会保存选择。中文菜单、文件图标与所选语言插件仍需联网下载，首次打开时可能短暂显示英文。

> 全新便携安装会为首个空窗口预设隐藏菜单栏、缩略图和状态栏。已有会话保持不变。以后建议通过开始菜单中的 **Sublime Text (Mirage)** 启动，它会等待紧凑标题栏就绪后再显示窗口。

<p align="center">
  <img src="docs/installer.png" alt="Sublime Mirage Ayu Mirage 配色中文安装界面" width="760" />
</p>

### 安装程序如何处理当前环境

| 当前电脑状态 | 安装程序行为 |
| --- | --- |
| 未检测到 Sublime Text 4 | 从[官网](https://www.sublimetext.com/download)下载 Windows x64 便携版 Build 4215，在所选位置安装，创建开始菜单快捷方式并安装 Package Control |
| 已有编辑器，缺少 Package Control | 从 [Sublime HQ](https://github.com/sublimehq/package_control/releases/tag/4.2.8) 下载安装 Package Control 4.2.8，保留原编辑器 |
| 两个组件均已存在 | 跳过组件下载，直接备份原配置并应用预设 |

- **安装路径与便携版切换**：默认安装到 `%LOCALAPPDATA%\Programs\Sublime Text (Mirage)`，目标文件夹由安装程序新建（遇到同名文件或文件夹会提示改名），并在 `%LOCALAPPDATA%\Sublime Mirage\portable.txt` 记录最近一次便携版路径用于检测与还原。已有便携版可点 **更改目录** 选中其 `Data` 文件夹，也可在路径选择器左下角互切「使用已有配置」与「全新安装到其他位置」。
- **下载校验与许可说明**：所有联网下载均先校验 SHA-256，请确保可访问 Sublime Text 官网、GitHub 与 Package Control。自动启动仅适用于通过校验的 Build 4215，其他版本请手动打开。Sublime Text 可免费评估，持续使用需[购买许可](https://www.sublimetext.com/download)，安装程序不会自动购买或更改默认应用。
- **可选字体**：推荐 [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases)；未安装时保留原字体，两种模式统一使用 16 号字号。

## 日常操作与快捷键

| 操作 / 快捷键 | 说明与规则 |
| --- | --- |
| 拖动 / 双击标签栏空白处 | 移动窗口 / 最大化或还原窗口；点击左侧按钮展开下拉菜单，编辑区与标签支持深色右键菜单 |
| **Ctrl + Alt + Shift + T** | 切换系统原生标题栏；若快捷键冲突则保留原绑定，可在命令面板搜索 **Toggle Title Bar** |
| **Alt + /** 与 **Esc** | 轻量体验下手动唤出 / 收起代码补全（不自动弹出）；若已有补全绑定则保留原绑定，仅外观模式不修改补全 |
| **Ctrl + Alt + L** | 原地格式化当前文件，也可从命令面板搜索「格式化当前文件」 |
| **Ctrl + R**、**Ctrl + G** | 打开文件大纲、跳转到行 |
| **Ctrl + B**、**F12**、**Ctrl + 左键** | 查找文件内定义。同名时选择目标。Ctrl+B 和 Ctrl+左键分别替代原生构建和添加光标，可在个人键位与鼠标映射中改回 |
| **Ctrl + Alt + ← / →**、鼠标侧键 | 在跳转记录中后退或前进 |
| **Alt + Z** | 切换当前文件软换行 |
| **Ctrl + Shift + P** → **LSP: Goto Definition** / **LSP: Find References** | 启用可选 LSP 后，光标放在符号上，选择跳转定义或查找引用。可用性取决于语言服务器与项目索引 |
| 关闭最后一个标签 | 轻量体验同时关闭当前窗口（即使打开了文件夹）。仅外观保留原设置 |
| `mirage_round_end` / `mirage_save_prompt` | 在用户设置中将前者设为 `false` 可关闭圆角光标，将后者设为 `false` 可关闭保存确认框和单按钮提示框的深色样式 |

- **分栏与回退机制**：任意窗口分栏时会暂时恢复原生标题栏，全部回到单栏后自动切回紧凑模式；切换其他主题或窗口助手异常退出时也会自动恢复原生窗口。个别第三方动态菜单项可能仅在原生菜单可用。
- **大文件与光标保护**：彩虹括号超过 `4,194,304` 个字符或 `50,000` 个括号候选时自动跳过着色；覆盖输入、只读视图或绘制失败时自动回退原生光标。

## 双击启动器与打开修复

### 修复双击文件找不到程序

换盘或重装后，若 Windows 仍指向已删除的编辑器或旧版 Mirage 启动器，安装完成时会自动弹出 **修复双击打开** 提示，确认路径后点 **修复打开命令** 即可（也可跳过）。已有安装可直接运行新版安装程序，在「管理 Sublime Mirage」页面点 **修复双击打开**，无需先卸载；移动过便携版请先用 **更改目录** 选中当前 `Data`。

该修复会将当前用户的 Sublime Text 打开命令直接指向所选编辑器，保留 Windows 默认应用选择与自定义命令，还原预设后也会保留已修复的直接打开命令。从未关联过 Sublime Text 的文件请在资源管理器中右键选择 **打开方式**。

### 双击启动器（默认启用）

图形安装程序的两种模式都会在检测到当前编辑器的标准打开命令时，默认勾选 **双击文件时也等紧凑标题栏就绪后再显示窗口**。点击 **启动编辑器**、**稍后启动** 或 **完成** 即可应用选择。取消勾选或直接关闭提示框可保留原打开命令。安装后可按 **Ctrl + Shift + P** 运行 **Toggle File Launcher** 随时切换。

- 仅作用于已通过标准命令关联到当前 Sublime Text 的文件，跳过自定义命令及其他编辑器，保留 Windows 默认应用选择。
- 启用时调用 Windows 自带 .NET Framework 编译器生成启动器，在数据目录 `MirageLauncher` 中记录原命令并写入当前用户覆盖。停用或卸载时移除覆盖并保留后续更改。
- Mirage 启动器、开始菜单快捷方式和使用启动器图标的关联文件采用金色双山峰。启用 Mirage 主题时，编辑器窗口也使用该图标。原版 `sublime_text.exe` 的图标与数字签名保持不变。
- 通过开始菜单或已启用的双击启动器冷启动时，窗口会显示落日山景和金色加载细线。启动器接管新窗口后，大小两种金色图标准备好就会通知 Windows 显示任务栏按钮。紧凑标题栏和窗口按钮绘制完成后，编辑器即可显示，无需等待任务栏动画。编辑器已打开时，向现有窗口传入文件不会重复显示山景。
- 启动器检测到故障或等待达到约 3.8 秒时会解除遮挡。电脑负载、编辑器自身启动时间和第三方插件仍会影响实际用时。直接运行 `sublime_text.exe` 或指向它的旧快捷方式会绕过加载画面。
- 启动器可随便携目录一起移动并识别同版本编辑器，原程序丢失时也会核对最近安装记录。

## 规则、边界、撤销与升级

- **Windows 浅色模式边界**：单文件 **Save Changes?** 确认框和 Sublime Text 标准单按钮提示框（包括 LSP 报错）的深色内容随窗口一起移动。原生对话框继续处理点击、键盘输入与保存。高对比度模式、未识别布局或绘制失败时保留原生控件。「打开」「另存为」与其他确认框内部仍可能呈浅色。预设不会修改 Windows 个性化、任务栏、权限提示或其他应用。
- **备份与合并规则**：常规安装的数据目录为 `%APPDATA%\Sublime Text`，便携版为程序旁的 `Data`。原配置与撤销记录保存在该目录下的 `Sublime-Mirage-Backup`（撤销后附加时间戳保留，仅供本机使用）。修改的 JSON 设置会重新排版，原注释保留在备份中；若检测到内容不同的同名自定义主题或代码，安装会主动停止以便人工处理。
- **退出行为**：轻量体验关闭热退出，正常重启不恢复上次标签，未保存修改会提示保存、放弃或取消。仅外观保留原有设置，从旧版仅外观更新时会撤销旧预设写入的退出设置，尽量保留后续个人修改。

### 更新、切换模式与还原

保存文件并退出所有 Sublime Text 窗口，运行新版 **Sublime-Mirage-Setup.exe**，核对配置目录。旧版没有独立的版本记录，界面会显示「旧版」，并从备份清单识别原模式。

<p align="center"><img src="docs/manage.png" alt="管理已安装的 Sublime Mirage" width="760" /></p>

- **立即更新** 将旧版完整体验切换到轻量体验，默认关闭 Mirage 管理的 LSP。仅外观继续沿用。相同版本可修复安装并保留组件选择。
- **切换安装模式** 先选择另一种模式，核对变化后确认。旧版在切换时一并更新。手改过的插件或窗口组件与预设冲突时会中止操作。
- **卸载并还原** 需再点 **确认还原**。未改动的受管配置按原始字节还原，后续个人改动尽量保留。编辑器、开始菜单快捷方式、Package Control、第三方包和字体仍保留。
- 更新时会暂存本次写入前的文件，写入失败时尝试回滚。每次成功更新会把旧备份归档至带时间戳的目录。回滚未完成时请保留数据目录内的 `Sublime-Mirage-Backup-pending-*` 并检查错误信息。
- **包体与安全校验**：仅 EXE 支持自动补齐组件，脚本 ZIP 需提前安装编辑器与 Package Control。发行包未做代码签名，请从本仓库获取并对照发布页 `SHA256SUMS.txt` 核对，或审计源码后自行构建。

## 源码运行与测试

Windows 一键安装版已内置窗口助手所需的私有 Python 运行环境；直接运行源码需准备 Windows x64 Python 3.10+ 与 Tk。已在 **Windows 11 · Sublime Text Build 4215 · Ayu 6.2.1 · Python 3.12** 上验证。便携版请附加 `--data "D:\Sublime Text\Data"`（指向包含 `Packages` 的目录），运行前请关闭对应实例。

```powershell
# 安装使用 light 或 appearance，启用 LSP 用 full，撤销用 uninstall
# 源码切换可用 update-light、update-appearance、update-full。带运行时的版本使用 EXE。
py -3 -I -B mirage.py light

# 运行单元测试
py -3 -I -B -m unittest discover -s tests -v
```

- [构建 Windows 发行包指南](docs/RELEASE.md)

## 致谢与版权声明

Sublime Mirage 是一个独立的第三方配置预设与安装辅助工具，与 Sublime HQ 及各上游项目无任何官方隶属或背书关系。衷心感谢以下优秀开源与软件项目的原作者与维护者：

- **[Sublime Text](https://www.sublimetext.com/) & [Package Control](https://github.com/sublimehq/package_control)**（Sublime HQ）：提供核心编辑器与包管理生态。Sublime Text 为商业软件（可免费评估，持续使用请从官网购买正版许可）；本项目发行包不包含编辑器本体，安装时直接从官方渠道下载。
- **[Ayu Theme](https://github.com/dempfi/ayu)**（[@dempfi](https://github.com/dempfi)，MIT License）：提供出色的 Ayu Mirage 主题与配色基础。Windows 安装包内置 `ayu` v6.2.1 并完整保留其原始 MIT 版权与 `LICENSE` 文件。
- **社区插件生态**：感谢 [A File Icon](https://packagecontrol.io/packages/A%20File%20Icon)、[LocalizedMenu](https://packagecontrol.io/packages/LocalizedMenu)、[Sublime LSP](https://packagecontrol.io/packages/LSP)、[LSP-ruff](https://github.com/sublimelsp/LSP-ruff)、[LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls) 及 [Ruff](https://github.com/astral-sh/ruff) 等各语言插件原作者的贡献。
- **[Maple Mono NF CN](https://github.com/subframe7536/maple-font)**（[@subframe7536](https://github.com/subframe7536)）：可选推荐编程字体，由用户按需自行安装。

- 完整第三方组件与运行时许可声明请见：[NOTICE.md](NOTICE.md) 及 [notices/](notices/)
- 本项目自研代码、配置模板、文档与自定义控件图标采用 [MIT License](LICENSE)；所有上游软件、主题、图标、字体及插件均保留其各自原作者的商标、版权与开源许可。
- 语言：[English](README.en.md)
