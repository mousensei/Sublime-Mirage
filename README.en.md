# Sublime Mirage

**[⬇ Download the Windows installer (Chinese UI)](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** · [Release notes and checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)

Windows 11 x64 · Sublime Text 4 · Automatic backup · One-click restore

[简体中文](README.md) · [MIT](LICENSE)

Ayu Mirage with a compact tab strip, Simplified Chinese menus, matching dark context menus and depth-colored brackets. Windows controls stay in the tab row and the taskbar remains available.

![Illustration of the tab row and bracket colors](docs/preview.svg)

*Layout illustration. Font, DPI and language plugins affect actual rendering.*

## Installation

1. Download and run **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**. The Chinese-language setup runs as a regular user without manual extraction and configures an existing editor.
2. Start [Sublime Text 4](https://www.sublimetext.com/download) at least once. For [Package Control](https://packagecontrol.io/installation), press **Ctrl + Shift + P** and run **Install Package Control** if needed.
3. Optionally install [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases). Setup keeps the current font family if missing. Both profiles use size 16.
4. Save your work and exit all Sublime Text windows. Click **重新检测** to check again. Portable users can select the Data folder containing Packages via **更改目录**.
5. Select **完整同款** (Full) or **仅外观** (Appearance) and click **开始安装** (Install). Reopen Sublime and stay online while [Package Control](https://packagecontrol.io/docs/syncing) installs packages. Restart once when complete.

![Chinese setup in Ayu Mirage colors](docs/installer.png)

| Feature | Full | Appearance |
| --- | :---: | :---: |
| Ayu Mirage, A File Icon and Simplified Chinese menus | ✓ | ✓ |
| Compact controls, dark menus and colored brackets | ✓ | ✓ |
| Wrap at window width and ConvertToUTF8 | ✓ | Unchanged |
| Java, Python, JS/TS, HTML, CSS and JSON completion | ✓ | Unchanged |
| Hide LSP diagnostics, hover and parameter hints, disable automatic formatting | ✓ | Unchanged |

**Choose Appearance to keep your current development setup.** Full mode changes global LSP preferences and disables capabilities such as rename, definition lookup and references on the listed servers. Servers may still analyze documents in the background. Java needs a compatible JDK for [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls). Some adapters may prompt for Node.js.

## Controls and limits

- Drag empty tab space to move the window. Double-click to maximize or restore. Open the drop-down on the left or right-click the editor or tabs.
- Press **Ctrl + Alt + Shift + T** to toggle the system title bar. Existing shortcuts take precedence. Search the command palette for **Toggle Title Bar** if the binding is occupied.
- Splitting any window restores the native frame across all windows. Return every window to one group to resume. Changing themes also disables compact mode.
- Six colors cycle independently for each delimiter type. Comments and strings are skipped. Coloring stops above 4,194,304 characters or 50,000 delimiter candidates.
- If the helper exits unexpectedly, the system frame returns. Toggle compact mode off and on or restart after resolving the issue. Some dynamic third-party items may require native menus.

## Restore or upgrade

Exit Sublime, run **Sublime-Mirage-Setup.exe** again, select the same data directory and click **卸载并还原** (Uninstall and restore). This also works with v1.0.0 backups. Restore before switching profiles, then run setup again.

Existing v1.0.0 users can keep their setup. This update focuses on the installer. The release also includes the script ZIP with `install.cmd` and `uninstall.cmd`.

- The default data root is `%APPDATA%\Sublime Text`. The installer saves originals under `Sublime-Mirage-Backup` inside that directory. After rollback the backup is retained with a timestamp. Keep these local.
- Setup merges settings, package lists, shortcuts and tab context entries. Rewritten settings use normalized JSON. Original comments are in the backup. Conflicting custom code or theme files stop installation for manual review.
- Unmodified files are restored byte for byte. The installer tries to preserve later edits to settings and keeps modified plugin files with a warning. It does not directly delete third-party packages, fonts or developer tools. Package-generated files may remain.
- The bundle is unsigned. Use a trusted source and verify the release SHA-256. You can also review the source and build locally.

## Source and tests

The Windows One-Click Installer includes a private Python runtime for the window helper. Source users need x64 Python 3.10+ with Tk. Tested on Windows 11 with Sublime Text build 4215, Ayu 6.2.1 and Python 3.12. For portable installs, append `--data "D:\Sublime Text\Data"` pointing to the directory containing `Packages`. Exit the corresponding instance first.

```powershell
py -3 -I -B mirage.py appearance
# Other modes are full and uninstall
py -3 -I -B -m unittest discover -s tests -v
```

[Windows builds](docs/RELEASE.md) · [Third-party notices](NOTICE.md) · [简体中文](README.md)
