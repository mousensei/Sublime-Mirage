# 发布与验证 / Build and verify

使用 Windows 11 x64 和带 Tcl/Tk 8.6 的 64 位 Python 3.12。在仓库根目录运行以下命令。构建输出只写到 `build`，该目录已经从 Git 中排除。

Use Windows 11 x64 with Python 3.12 x64 and Tcl/Tk 8.6. Run from the repository root. The build directory is ignored by Git.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B build.py
.\.venv\Scripts\python.exe -B release.py build --check
Get-FileHash .\build\*.zip, .\build\Sublime-Mirage-Setup.exe -Algorithm SHA256
```

图形安装器使用 Windows 自带的 .NET Framework 4.x 编译器生成。测试会在构建目录创建独立配置，渲染界面并验证轻量体验、仅外观、启用和禁用 LSP、修复与还原。

The GUI uses the Windows .NET Framework C# compiler. The checks render the installer and exercise both profiles, LSP toggling, repair and restore in a temporary data root under the build directory.

构建 Windows 安装包时，release.py 会下载并校验 Ayu 6.2.1。离线构建可预先把上游标签的 ZIP 放在 build/ayu-v6.2.1.zip。仅发布校验清单中的三个文件与清单本身。

The Windows build downloads the pinned Ayu tag and verifies its SHA-256. For offline builds, cache the upstream archive as build/ayu-v6.2.1.zip. Publish only the three files listed in SHA256SUMS.txt and the checksum file itself.

### 格式化集成测试 / Formatter integration

运行单元测试前可设置 `MIRAGE_TOOL_FIXTURES`，指向按 [CATALOG](../preset/CompactFrameSupport/mirage_tools.py) 原始文件名保存的 Windows x64 工具包和所有依赖归档。Windows PATH 中需要 Node.js 18+。在 Linux 上还需在同一目录准备可执行的 `ruff`、`biome` 和 `clang-format`，并安装 Node.js 18+。未设置该变量时将跳过真实工具测试。集成测试离线验证校验值、解包、各语言重复格式化、无效输入和移除。JSON 用独立的内置格式化测试覆盖。

Set `MIRAGE_TOOL_FIXTURES` to a directory containing all pinned Windows archives and dependencies under their original filenames. Supply Node.js 18+ on PATH. Linux runs also require native executables named `ruff`, `biome` and `clang-format` in the fixture directory. Without the variable the offline tool integration test is skipped. JSON has separate built-in tests.

### 组件下载测试 / Download checks

运行 `build\GuiChecks.exe build network` 会实际下载官方便携版和 Package Control，并在构建目录验证自定义安装路径、再次检测、还原后复用、只补装插件管理器、文件冲突回滚和快捷方式。此测试不会启动编辑器。请勿发布构建目录中的测试数据。

Run `build\GuiChecks.exe build network` to test upstream downloads, a custom portable destination, rediscovery, reuse after restore, missing package manager, conflict rollback and shortcut creation in an isolated build folder. This check does not launch Sublime Text. Exclude all test data from release assets.

更新组件时，请同步核验 `setup/Bootstrap.cs` 中的下载地址、压缩包校验值、编辑器可执行文件校验值以及界面版本文案。Verify upstream URLs and package and binary digests before updating component pins.

## GitHub

1. 将仓库根目录的源码提交到 GitHub，让 README.md 在首页显示。不要上传本机 Packages/User、会话、备份或许可证文件。
2. 在 GitHub Releases 新建版本，附上 `Sublime-Mirage-Setup.exe`、`Sublime-Mirage-Windows-x64.zip`、`Sublime-Mirage-Source.zip` 和 `SHA256SUMS.txt`。首选下载链接指向 EXE。不要发布 GuiChecks.exe。
3. 变更代码后重新构建。发布前在独立的数据目录里分别测试两种模式、无网络首次启动、分栏与还原、窗口缩放、输入法、诊断设置和卸载。若更新依赖，请同步核对第三方声明。

Commit the source tree with README.md at its root. Exclude local profiles, sessions, backups and editor license files. Attach Sublime-Mirage-Setup.exe, both archives and the checksum file to a GitHub Release. Do not publish GuiChecks.exe. Rebuild after changes. Check both profiles, offline startup, split recovery, resizing, IME input, diagnostics and rollback on a separate profile. Review third-party notices when updating dependencies.

## 文件结构 / Layout

- `setup/` — 中文图形界面、环境检查与进度 / WinForms GUI, environment checks and progress
- `mirage.py` — 安装、冲突检测与撤销 / installer, conflict checks and rollback
- `preset/CompactWindowFrame.py` — 窗口状态和菜单 / frame lifecycle and menu commands
- `preset/CompactFrameSupport/` — Windows 助手与图片 / Windows helper and textures
- `preset/MirageReading.py` — 单文件阅读与导航 / single-file reading and navigation
- `preset/MirageFormat.py` — 手动格式化与缓冲区保护 / manual formatting and buffer guards
- `preset/BracketDepthColors.py` — 配对与着色 / matching and coloring
- `preset/MirageRoundEnd.py`、`preset/MirageSavePrompt.py` — 圆角光标和保存提示 / rounded carets and save prompt
- MirageLauncher.py、launcher.py、MirageOpen.cs — 开始菜单启动器和可选的双击启动器 / Start menu and optional file launchers, built locally with the editor’s own icons
- `config/` — 快捷键和 LSP 预设 / keyboard and LSP templates
- `tests/` — 临时目录中的回归测试 / tests using temporary directories
