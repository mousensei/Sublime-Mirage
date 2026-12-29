<div align="center">

<img alt="Sublime Mirage" src="./docs/mirage-logo.svg" width="368" />

**介于记事本与 IDE 之间，以代码阅读为核心、兼顾轻量编辑**

[![Version](https://img.shields.io/badge/version-v2.0.0-111827?style=flat-square)](https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0)
[![Platform](https://img.shields.io/badge/platform-Windows%2011%20x64-2563EB?style=flat-square)](#开箱即用随时可逆)
[![Engine](https://img.shields.io/badge/based%20on-Sublime%20Text%204-D97706?style=flat-square)](#开箱即用随时可逆)
[![License](https://img.shields.io/badge/license-MIT-7C3AED?style=flat-square)](./LICENSE)

**[⬇️ 下载安装程序 (`Setup.exe`)](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** · **[📖 使用指南](./docs/GUIDE.md)** · **[📋 发布说明](https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0)** · **[English](./README.en.md)**

</div>

<p align="center">
  <img src="./docs/ui-editor.png" alt="在 Sublime Mirage 轻量体验下打开单个 Python 文件 sunset.py" width="860" />
  <br />
  <sub><em>双击一份脚本，即刻进入正文：紧凑标签栏、当前层缩进高亮、彩虹括号，免建项目直接读代码。</em></sub>
</p>

---

不是每一份文件都值得启动一个 IDE，也不是每一次看代码都能忍受记事本的简陋。

在资源管理器双击一份脚本、日志或压缩 JSON——窗口即刻出现，没有工作区向导、没有后台索引，也没有弹窗打扰。看清函数结构，跳到定义再原路返回；顺手按一下快捷键展开排版、改几行字，关掉就走。

**Sublime Mirage** 是一款介于记事本与 IDE 之间、以代码阅读为核心、兼顾轻量编辑的 Windows 11 工具。它基于 Sublime Text 4 打造，中文安装器会自动补齐全部运行环境，即使从未用过 Sublime Text 也能开箱即用。

---

## 为阅读留出整块画布

- **安静、克制的单文件窗口**：菜单与窗口按钮融入紧凑标签栏，默认收起文件树、状态栏与缩略图；即便在 Windows 浅色模式下，标题栏、右键菜单与保存确认框也保持统一深色。
- **久读不累的视觉细节**：内置 Ayu Mirage 配色与舒适字号行距（优先选用已安装的 [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases)），缩进线只点亮当前嵌套层，六色彩虹括号与清晰正体注释让代码层次一目了然。
- **不建项目，也能顺着代码走**：**`Ctrl + R`** 浏览符号大纲，**`F12`** / **`Ctrl + 左键`** 文件内跳转定义，**`Ctrl + Alt + ←`** 或鼠标侧键原路返回；源码智能软换行，日志与 CSV / TSV 默认不折行，中文编码自动兼容 GB18030。

> 完整快捷键、自定义键位规则与编码处理见 [阅读与快捷键](./docs/GUIDE.md#阅读与快捷键)。

---

## 想改几行，随手就好

遇上挤成一行的 JSON 或零散代码，按 **`Ctrl + Alt + L`** 即可在当前标签原地格式化。结果不会自动保存——只想看一眼，按 **`Ctrl + Z`** 一次还原；需要留下来，再按 **`Ctrl + S`**。

JSON 格式化开箱内置，同一快捷键还按需覆盖 Python、JavaScript / TypeScript / CSS、Java、C / C++、HTML、SQL、XML 等共 **11 种语言**。缺少工具时先经你确认再下载并校验 SHA-256，全部在本地离线执行。需要补全时按 **`Alt + /`** 手动唤出，平时不弹窗打扰。

| 格式化前（单行压缩） | 格式化后（原地展开，未自动保存） |
| :---: | :---: |
| ![格式化前，单行压缩的 JSON 内容](./docs/ui-json-before.png) | ![格式化后，字段分层展开，标签黄点提示未保存](./docs/ui-json-after.png) |

> 各语言工具范围、自定义路径与可选 LSP 语言服务见 [格式化和可选组件](./docs/GUIDE.md#格式化和可选组件)。

---

## 开箱即用，随时可逆

1. 下载并运行 **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**（[版本说明与 SHA-256 校验](https://github.com/mousensei/Sublime-Mirage/releases/latest)）；若已打开 Sublime Text，请先保存并退出。
2. 全新环境直接选择默认的 **轻量体验**，安装器会自动下载并校验缺失的 Sublime Text 4 便携版与 Package Control；已有个人配置的用户可选 **仅外观**，保留原有编辑习惯。
3. 安装前自动完整备份原配置。日后随时可重运行安装程序进行原地更新、切换模式、管理可选组件，或 **一键无损还原**。

| 中文图形安装向导 | 可选组件管理（格式化工具与 LSP） |
| :---: | :---: |
| ![Sublime Mirage 中文安装向导界面](./docs/ui-installer.png) | ![可选组件管理界面，独立管理格式化工具与可选 LSP](./docs/ui-components.png) |

> 两种安装模式差异、双击启动器、从旧版升级与还原细则见 [安装与首次启动](./docs/GUIDE.md#安装与首次启动) · [更新与还原](./docs/GUIDE.md#更新与还原)。

---

## 边界、信任与许可

- **克制的边界**：不做常驻项目树、不扫描父目录、不静默保存或未经确认下载工具，也不改动 Windows 主题与默认应用；大文件自动触发性能保护。
- **校验与独立声明**：发行包未做代码签名，请仅从本仓库 [Releases](https://github.com/mousensei/Sublime-Mirage/releases) 下载并核对 `SHA256SUMS.txt`，或查阅 [源码构建与测试](./docs/RELEASE.md) 自行构建。Sublime Mirage 为独立第三方预设与安装工具，与 Sublime HQ 无官方隶属关系；Sublime Text 可免费评估，持续使用需 [购买正版许可](https://www.sublimetext.com/buy)。
- **致谢与协议**：感谢 Sublime Text、Package Control、[Ayu Theme](https://github.com/dempfi/ayu) 及各上游插件与格式化工具作者（完整清单见 [NOTICE.md](./NOTICE.md) 与 [致谢与版权声明](./docs/GUIDE.md#致谢与版权声明)）。本项目自研代码与配置采用 [MIT License](./LICENSE)。
