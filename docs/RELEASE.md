# 发布与验证 / Build and verify

使用 Windows 11 x64 和带 Tcl/Tk 8.6 的 64 位 Python 3.12。在仓库根目录运行以下命令。构建输出只写到 `build`，该目录已经从 Git 中排除。

Use Windows 11 x64 with Python 3.12 x64 and Tcl/Tk 8.6. Run from the repository root. The build directory is ignored by Git.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B build.py
.\.venv\Scripts\python.exe -B release.py
Get-FileHash .\build\*.zip -Algorithm SHA256
```

## GitHub

1. 将仓库根目录的源码提交到 GitHub，让 README.md 在首页显示。不要上传本机 Packages/User、会话、备份或许可证文件。
2. 在 GitHub Releases 新建版本，附上 `Sublime-Mirage-Windows-x64.zip`、`Sublime-Mirage-Source.zip` 和 `SHA256SUMS.txt`。将 Windows 包放在说明第一行。
3. 变更代码后重新构建。发布前在独立的数据目录里分别测试两种模式、无网络首次启动、分栏与还原、窗口缩放、输入法、诊断设置和卸载。若更新依赖，请同步核对第三方声明。

Commit the source tree with README.md at its root. Exclude local profiles, sessions, backups and editor license files. Attach both archives and the checksum file to a GitHub Release, leading with the Windows bundle. Rebuild after changes. Check both profiles, offline startup, split recovery, resizing, IME input, diagnostics and rollback on a separate profile. Review third-party notices when updating dependencies.

## 文件结构 / Layout

- `mirage.py` — 安装、冲突检测与撤销 / installer, conflict checks and rollback
- `preset/CompactWindowFrame.py` — 窗口状态和菜单 / frame lifecycle and menu commands
- `preset/CompactFrameSupport/` — Windows 助手与图片 / Windows helper and textures
- `preset/BracketDepthColors.py` — 配对与着色 / matching and coloring
- `config/` — 快捷键和 LSP 预设 / keyboard and LSP templates
- `tests/` — 临时目录中的回归测试 / tests using temporary directories
