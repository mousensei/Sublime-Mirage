<div align="center">
  <img src="docs/mirage-banner.svg" alt="Sublime Mirage" width="840" />

  <p><strong>打开即读，随手可改 —— Windows 11 上专为阅读单个文件打造的 Sublime Text 4 轻量中文预设</strong></p>

  <p>
    <a href="https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0"><img src="https://img.shields.io/badge/version-v2.0.0-CA8600?style=flat-square" alt="version" /></a>
    <a href="#安装模式与快速开始"><img src="https://img.shields.io/badge/platform-Windows%2011%20x64-0EA5E9?style=flat-square" alt="platform" /></a>
    <a href="#核心特性"><img src="https://img.shields.io/badge/target-Sublime%20Text%204-D97706?style=flat-square" alt="target" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-64748B?style=flat-square" alt="license" /></a>
  </p>

  <p>
    <strong>
      <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe">下载 Windows x64 安装程序</a> ·
      <a href="docs/GUIDE.md">使用指南</a> ·
      <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest">版本说明</a> ·
      <a href="README.en.md">English</a>
    </strong>
  </p>
</div>

<p align="center">
  <img src="docs/preview-editor.png" alt="轻量体验下打开 sunset.py，只有一个标签和代码正文，第 12 行调用第 4 行定义的 golden_hour" width="840" />
  <br />
  <sub><em>轻量体验下打开单个 Python 文件：紧凑标签栏、彩虹括号、注释高亮，免建项目直接读代码。</em></sub>
</p>

## 为什么选择 Sublime Mirage

| 常见痛点 | Sublime Mirage 解法 |
| --- | --- |
| 从资源管理器双击一份脚本或配置，重型 IDE 启动慢还要建项目；原生 Sublime Text 4 从零配主题与中文菜单太繁琐 | 中文图形安装器自动补齐编辑器、Package Control 并内置 **Ayu 6.2.1**；默认「轻量体验」免建项目、不启 LSP，打开即读 |
| 原生标题栏、菜单栏、底部状态栏与缩略图挤占纵向视野 | 将下拉菜单与窗口按钮融入**紧凑标签栏**，默认收起文件树、状态栏与缩略图，正文专注无干扰 |
| Windows 浅色模式下，编辑器标题栏、右键菜单与保存提示刺眼发白 | 不改动系统主题也能保持深色标题栏、深色菜单与深色 **Save Changes?** 确认框 |
| 挤成一行的 JSON 或零散代码难读，为格式化装整套语言服务又过重 | 按 **Ctrl + Alt + L** 原地按需格式化（内置 JSON + 10 种语言独立工具），不自动保存、**Ctrl + Z** 一次撤销 |
| 套用第三方预设怕覆盖原有插件和个人习惯，升级或回滚麻烦 | 安装前自动完整备份，支持原地更新、模式切换与一键无损还原；已有环境可选「仅外观」 |

## 打开即读，随手可改

### 沿着单个文件读下去

从资源管理器打开一份脚本，直接看正文；再打开一份文件，就多一个标签。阅读无需创建项目，也不必安装对应语言的开发环境。以上方 `sunset.py` 为例：

1. 把光标放在第 12 行的 `golden_hour` 上，按 **F12**（或 **Ctrl + B** / **Ctrl + 左键**）跳到第 4 行定义处。
2. 按 **Ctrl + Alt + ←**（或鼠标侧键）返回调用处，继续阅读筛选逻辑。
3. 按 **Ctrl + R** 列出当前文件的函数与其他符号，同名候选按行号选择。

源码和正文默认随窗口宽度软换行并保留续行缩进；日志、CSV、TSV 默认保持一行一条，按 **Alt + Z** 随时切换，不改动文件内容。UTF 检测失败时自动回退 **GB18030**，覆盖常见中文编码。

### 一行 JSON，展开再读

脚本用到的日落数据挤在一行里？按 **Ctrl + Alt + L** 直接在当前标签原地展开，**JSON 格式化已内置**。标签上的黄点表示**尚未保存**——只想看一眼，按 **Ctrl + Z** 一次恢复原文；需要保留排版，再按 **Ctrl + S**。

| 格式化前（单行压缩） | 格式化后（原地展开，未自动保存） |
| :---: | :---: |
| ![格式化前，京都和大理的日落时间与云量挤在同一行](docs/json-before.png) | ![格式化后，字段分层排列，标签黄点表示未保存](docs/json-after.png) |

### 11 种语言按需格式化

同一快捷键 **Ctrl + Alt + L** 覆盖 11 种常见语言。首次请求优先复用本机已有工具，缺少时展示版本、大小与来源，**经你确认后再下载并校验 SHA-256**，全部在本地离线处理：

| 语言 | 工具 | 说明与前提 |
| --- | --- | --- |
| **JSON** | 内置 | 严格 JSON，保留键顺序、重复键、转义与数字原文 |
| **Python** | Ruff | 仅格式化，无需 Pyright 或 Python 开发环境 |
| **JavaScript / TypeScript / CSS** | Biome | 共用单个独立可执行文件，免装 Node.js |
| **Java / C / C++** | clang-format | 共用单个独立可执行文件，Java 无需 JDK |
| **HTML / SQL / XML** | Prettier / sql-formatter / Prettier XML | 需要 Windows `PATH` 中已有 Node.js 18+（SQL 限单条标准 `SELECT`/`WITH` 查询，XML 跳过 `DOCTYPE`） |

> 查看各语言的详细范围、自定义工具路径与 WSL 策略：[格式化和可选组件](docs/GUIDE.md#格式化和可选组件)

## 核心特性

- **紧凑标签栏与 Windows 浅色模式深色适配**：菜单按钮与最小化/最大化/关闭按钮融入标签行；即使 Windows 使用浅色主题，安装器、标题栏、右键菜单与单文件 **Save Changes?** 确认框依然保持一致的深色视觉。
- **专注阅读的排版与高亮细节**：内置 Ayu Mirage 6.2.1，默认 16 号字号（优先采用已安装的 [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases)）与上下各 1 px 行距；低对比度缩进线仅突出当前嵌套层；六色彩虹括号跳过字符串与注释；正体提亮注释并突出 `TODO` / `FIXME` / `NOTE`；平滑淡入淡出的圆角光标。
- **落日山景启动与可选双击启动器**：通过开始菜单或双击启动器冷启动时，以金色双山峰图标与落日山景遮罩等待紧凑标题栏首绘（异常或约 3.8 秒自动回退），内置「修复双击打开」处理换盘或重装后的失效关联。
- **独立格式化与可选语言服务（LSP）**：轻量体验默认不装 LSP、不探测开发环境；需要跨文件跳转定义或查找引用时，可在安装器的「可选组件」随时启停 LSP，并自动探测 Windows 与运行中的 WSL 环境、缺失自动降级不弹窗。
- **安全合并、原地更新与一键无损还原**：智能合并配置、插件与键位，遇同名冲突主动中止；支持原地升级、切换模式与按原始字节无损还原。

## 安装模式与快速开始

### 两种安装模式对比

| 功能项 | 轻量体验（默认推荐） | 仅外观 |
| --- | :---: | :---: |
| Ayu Mirage 6.2.1、A File Icon、简体中文菜单 | ✓ | ✓ |
| 紧凑标签栏、深色菜单、深色保存确认框、圆角光标 | ✓ | ✓ |
| 16 号字号与行距、当前层高亮缩进线、六色彩虹括号 | ✓ | ✓ |
| 收起文件树 / 状态栏 / 缩略图，关闭最后标签关窗，重开回首行 | ✓ | 保留原设置 |
| 智能软换行（日志 / CSV / TSV 不换行）、GB18030 回退编码 | ✓ | 保留原设置 |
| 文件内定义跳转（`F12` / `Ctrl+B` / `Ctrl+左键`）与历史前进后退 | ✓ | 保留原设置 |
| `Alt + /` 手动补全、`Ctrl + Alt + L` 11 语言按需格式化（LSP 默认关闭） | ✓ | 保留原设置 |

### 30 秒快速开始

1. 保存正在编辑的文件并退出所有 Sublime Text 窗口，运行 **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**（[版本说明与 SHA-256 校验](https://github.com/mousensei/Sublime-Mirage/releases/latest)）。
2. 选择 **轻量体验**（推荐）或 **仅外观**；全新电脑无需预先安装 Sublime Text、Package Control 或 Python，安装器会自动下载官方便携版（Build 4215）与 Package Control（4.2.8）并校验 SHA-256。
3. 核对目录后点击 **下载并安装**（已有环境显示 **开始安装**）；从 v1.9「完整体验」升级时选 **立即更新**，将自动切换至轻量体验并默认停用 Mirage 添加的 LSP 组件。
4. 点击 **启动编辑器**。中文菜单、文件图标与可选插件需联网加载，首次打开短暂显示英文菜单属正常现象，稍候即可。

| 中文安装向导 | 可选组件管理（LSP 与格式化工具） |
| :---: | :---: |
| ![Sublime Mirage Ayu Mirage 配色中文安装界面](docs/installer.png) | ![可选组件管理界面，支持独立查看与管理 LSP 和格式化工具](docs/components.png) |

## 常用快捷键速查

| 操作 / 快捷键 | 说明 |
| --- | --- |
| **F12** / **Ctrl + B** / **Ctrl + 左键** | 轻量体验下查找当前文件内定义（同名时列出候选） |
| **Ctrl + Alt + ← / →** / 鼠标侧键 | 在跳转历史中后退或前进 |
| **Ctrl + R** / **Ctrl + G** | 打开当前文件符号大纲 / 跳转到指定行 |
| **Alt + Z** | 切换当前文件软换行（不修改文件内容） |
| **Ctrl + Alt + L** | 原地格式化当前文件（不自动保存，**Ctrl + Z** 一次撤销） |
| **Alt + /** / **Esc** | 轻量体验下手动唤出 / 收起代码补全（关闭自动弹窗） |
| **Ctrl + Alt + Shift + T** | 切换系统原生标题栏（命令面板：`Toggle Title Bar`） |
| 拖动 / 双击标签栏空白处 | 移动窗口 / 最大化或还原；左上角按钮展开下拉菜单 |

> 完整快捷键、自定义键位兼容与参数开关见 [阅读与快捷键](docs/GUIDE.md#阅读与快捷键)

## 规则、边界与还原

- **克制的边界**：不做常驻项目树、不自动扫描父目录、不静默保存格式化结果、不未经确认下载工具，也不修改 Windows 个性化主题或默认应用（需关联文件类型请在资源管理器右键「打开方式」）。
- **大文件与回退保护**：格式化与彩虹括号超过 `4,194,304` 字符自动跳过；文档达到 `16,777,216` 字符或单行 `65,536` 字符时暂停软换行、缩进线与匹配；分栏、切换主题或高对比度模式下自动恢复原生标题栏与原生控件。
- **备份与一键还原**：原配置与撤销记录存于数据目录的 `Sublime-Mirage-Backup`。退出编辑器后重新运行安装程序即可原地修复、切换模式或 **卸载并还原**，保留编辑器本体、开始菜单快捷方式、Package Control、第三方包与字体。
- **校验与软件许可**：发行包未做代码签名，请仅从本仓库 Releases 下载并核对 `SHA256SUMS.txt`，或审计源码自行构建。Sublime Text 可免费评估，持续使用需[购买正版许可](https://www.sublimetext.com/buy)。

**深入文档**：[安装与首次启动](docs/GUIDE.md#安装与首次启动) · [阅读与快捷键](docs/GUIDE.md#阅读与快捷键) · [格式化和可选组件](docs/GUIDE.md#格式化和可选组件) · [更新与还原](docs/GUIDE.md#更新与还原) · [源码构建与测试](docs/RELEASE.md)

## 致谢与许可

Sublime Mirage 是独立的第三方配置预设与安装工具，与 Sublime HQ 及各上游项目无官方隶属关系。衷心感谢以下项目的作者与维护者：

- **[Sublime Text](https://www.sublimetext.com/) & [Package Control](https://github.com/sublimehq/package_control)**（Sublime HQ）：核心编辑器与包管理生态；发行包不包含编辑器本体，安装时直接从官方渠道下载。
- **[Ayu Theme](https://github.com/dempfi/ayu)**（[@dempfi](https://github.com/dempfi)，MIT License）：Ayu Mirage 主题与配色基础；Windows 安装包内置 `ayu` v6.2.1 并完整保留其原始许可。
- **插件与格式化生态**：感谢 [A File Icon](https://packagecontrol.io/packages/A%20File%20Icon)、[LocalizedMenu](https://packagecontrol.io/packages/LocalizedMenu)、[Sublime LSP](https://packagecontrol.io/packages/LSP)、[Ruff](https://github.com/astral-sh/ruff)、[Biome](https://biomejs.dev/)、[clang-format](https://clang.llvm.org/docs/ClangFormat.html)、[Prettier](https://prettier.io/)、[sql-formatter](https://github.com/sql-formatter-org/sql-formatter) 与 [Maple Mono NF CN](https://github.com/subframe7536/maple-font)（可选字体）等上游项目。

- 项目自研代码、配置模板、文档与自定义控件图标采用 [MIT License](LICENSE)；第三方组件与运行时完整许可见 [NOTICE.md](NOTICE.md) 及 [notices/](notices/)。
- 语言：[English](README.en.md)
