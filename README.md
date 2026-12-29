![Sublime Mirage](docs/mirage-banner.svg)

<p align="center"><strong>打开即读，随手可改。</strong><br>
专为阅读单个文件设计的 Sublime Text 4 中文预设，适用于 Windows 11。</p>

<p align="center">
  <strong><a href="https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe">下载 Windows x64 版</a></strong> ·
  <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest">版本说明</a> ·
  <a href="docs/GUIDE.md">使用指南</a> ·
  <a href="README.en.md">English</a>
</p>

![轻量体验下打开 sunset.py，只有一个标签和代码正文。第 12 行调用了第 4 行定义的 golden_hour。](docs/preview-editor.png)

## 只想看懂这一个文件

从资源管理器打开一份脚本，直接看正文。文件树、状态栏和缩略图默认收起。再打开一个文件，就多一个标签。阅读无需创建项目，也不用安装对应语言的开发环境。

图中 `sunset.py` 的第 12 行调用了 `golden_hour`，它是怎么算出拍摄时间的？

1. 把光标放在 `golden_hour` 上，按 **F12** 跳到第 4 行。第 7 行把日落时间往前推了 45 分钟。
2. 按 **Ctrl + Alt + ←** 回到调用处，接着读筛选城市的条件。
3. 想看全貌，按 **Ctrl + R** 列出当前文件的函数和其他符号。

代码和正文默认随窗口宽度换行，续行保留缩进。日志、CSV 和 TSV 默认保持一行一条，方便对照。按 **Alt + Z** 随时切换，不会改动文件内容。

## 一行 JSON，展开再读

脚本用到的日落数据挤在一行里。按 **Ctrl + Alt + L** 就能把它展开，JSON 格式化已内置。

![格式化前，京都和大理的日落时间与云量挤在同一行，编辑器自动折行显示。](docs/json-before.png)

![格式化后，两个城市的字段分层排列，标签上的黄点表示改动还没保存。](docs/json-after.png)

标签上的黄点表示**还没保存**。只想看一眼，按 **Ctrl + Z** 就能恢复原文。需要保留排版，再按 **Ctrl + S**。

另外 10 种语言共用这个快捷键。首次格式化时优先使用已有工具，缺少时先询问再下载。HTML、SQL、XML 格式化还需要 Windows 上的 Node.js 18+。[查看各语言的工具和限制](docs/GUIDE.md#格式化和可选组件)

## 安装时怎么选

保存工作并退出 Sublime Text，运行 [Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)。安装器可下载缺少的编辑器和 Package Control。中文菜单和文件图标可能在首次启动后才加载。

| 你的使用习惯 | 建议选择 |
| --- | --- |
| 经常双击打开单个文件，看完就关 | **轻量体验**。关闭最后一个标签时关窗，普通重开从首行开始。未保存的修改会提示处理。 |
| 已有一套顺手的快捷键、插件和会话设置 | **仅外观**。使用 Ayu Mirage 配色和紧凑标签栏，沿用原有编辑习惯。 |

轻量体验默认关闭自动补全弹窗，按 **Alt + /** 手动补全。需要跨文件查找引用等功能时，再从安装器的「可选组件」启用语言服务（LSP）。从 1.9「完整体验」升级时，Mirage 会默认停用它添加的 LSP 组件。

安装器保留 Windows 默认应用选择。双击仍用其他程序打开时，请在资源管理器中选择「打开方式」。Sublime Text 可免费评估，持续使用需[购买许可](https://www.sublimetext.com/buy)。

[安装与首次启动](docs/GUIDE.md#安装与首次启动) · [全部快捷键](docs/GUIDE.md#阅读与快捷键) · [更新与还原](docs/GUIDE.md#更新与还原) · [构建与测试](docs/RELEASE.md)

Sublime Mirage 是独立的第三方预设和安装工具。[项目采用 MIT 许可](LICENSE) · [第三方组件与致谢](NOTICE.md)
