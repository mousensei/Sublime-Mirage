# Sublime Mirage

**[⬇ Download the Windows One-Click Installer (recommended)](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Windows-x64.zip)** · [Release notes and checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)

Windows 11 x64 · Sublime Text 4 · Automatic backup · One-click restore

[简体中文](README.md) · [MIT](LICENSE)

Ayu Mirage with a compact tab strip, Simplified Chinese menus, matching dark context menus and depth-colored brackets. Windows controls stay in the tab row and the taskbar remains available.

![Illustration of the tab row and bracket colors](docs/preview.svg)

*Layout illustration. Font, DPI and language plugins affect actual rendering.*

## Installation

1. Start [Sublime Text 4](https://www.sublimetext.com/download). Press **Ctrl + Shift + P** and run **Install Package Control** if needed. [Official instructions](https://packagecontrol.io/installation)
2. Download the [Windows One-Click Installer](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Windows-x64.zip) and extract the entire ZIP. **Code → Download ZIP** provides the source edition for developers.
3. Optionally install [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases) before setup. Both profiles use size 16. Setup retains your current font family if Maple Mono NF CN is missing.
4. Save your work and exit all Sublime Text windows. Double-click **install.cmd** and select **1** or **2**. Run as a regular user.
5. Reopen Sublime and stay online while [Package Control](https://packagecontrol.io/docs/syncing) installs missing packages. The theme and icons activate as their resources become available. Restart once when installation finishes.

| Feature | 1 · Full | 2 · Appearance |
| --- | :---: | :---: |
| Ayu Mirage, A File Icon and Simplified Chinese menus | ✓ | ✓ |
| Compact controls, dark menus and colored brackets | ✓ | ✓ |
| Wrap at window width and ConvertToUTF8 | ✓ | Unchanged |
| Java, Python, JS/TS, HTML, CSS and JSON completion | ✓ | Unchanged |
| Hide LSP diagnostics, hover and parameter hints, disable automatic formatting | ✓ | Unchanged |

**Choose 2 to keep your current development setup.** Full mode changes global LSP preferences and disables capabilities such as rename, definition lookup and references on the listed servers. Servers may still analyze documents in the background. Java needs a compatible JDK for [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls). Some adapters may prompt for Node.js.

## Controls and limits

- Drag empty tab space to move the window. Double-click to maximize or restore. Open the drop-down on the left or right-click the editor or tabs.
- Press **Ctrl + Alt + Shift + T** to toggle the system title bar. Existing shortcuts take precedence. Search the command palette for **Toggle Title Bar** if the binding is occupied.
- Splitting any window restores the native frame across all windows. Return every window to one group to resume. Changing themes also disables compact mode.
- Six colors cycle independently for each delimiter type. Comments and strings are skipped. Coloring stops above 4,194,304 characters or 50,000 delimiter candidates.
- If the helper exits unexpectedly, the system frame returns. Toggle compact mode off and on or restart after resolving the issue. Some dynamic third-party items may require native menus.

## Restore or upgrade

Exit Sublime, run **uninstall.cmd** and press **Y**. Uninstall before upgrading or switching profiles. Keep the extracted directory.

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
