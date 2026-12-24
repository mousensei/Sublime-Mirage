# Sublime Mirage

**[⬇ Download the Windows one-click installer (Chinese UI)](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** · [Release notes and checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)

Windows 11 x64 · Sublime Text 4 · Automatic backup · One-click restore

[简体中文](README.md) · [MIT](LICENSE)

Ayu Mirage with a compact tab strip, Simplified Chinese menus, matching dark context menus and depth-colored brackets. Windows controls stay in the tab row and the taskbar remains available.

![Illustration of the tab row and bracket colors](docs/preview.svg)

*Layout illustration. Font, DPI and language plugins affect actual rendering.*

## Installation

1. Download and run **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)**. No editor, package manager or Python installation is required beforehand. If Sublime is running, save your files and exit it first.
2. Choose **完整同款** (Full) or **仅外观** (Appearance). For a new installation, click **更改位置** (Change location), select a drive or parent folder, enter a new folder name and click **确认位置** (Confirm). Selecting drive D with the default name installs to `D:\Sublime Text (Mirage)`.
3. Check the path and click **下载并安装** (Download and install), or **开始安装** (Install) when both components are already present.
4. Click **启动编辑器** (Launch editor) when the theme is ready. The Windows bundle includes Ayu Mirage. Stay online for the Chinese menus, file icons and selected language packages. English menus or a native title bar may appear briefly while setup finishes.

Use the **Sublime Text (Mirage)** Start menu shortcut created by setup to wait for the compact frame on startup. The status bar and minimap start hidden. Toggle either in **View** to remember your preference for new windows and future launches.

| Environment | Installer action |
| --- | --- |
| No Sublime Text 4 detected | Download [official portable Build 4215](https://www.sublimetext.com/download) for Windows x64, install it per user, create a Start menu shortcut and add Package Control |
| Existing editor, missing Package Control | Install [Package Control 4.2.8](https://github.com/sublimehq/package_control/releases/tag/4.2.8) without replacing the editor |
| Both present | Skip component downloads and apply the preset with a backup |

- The default location is `%LOCALAPPDATA%\Programs\Sublime Text (Mirage)`. The picker shows drive letters and available space. Choose a writable local drive and a new folder name. Setup leaves existing files and folders untouched.
- Setup records the last successful portable install in `%LOCALAPPDATA%\Sublime Mirage\portable.txt` for detection and restore. Restoring the preset keeps the editor and this record.
- To use an existing portable copy, select its `Data` folder via **更改目录** (Change directory). In the install location picker, click **使用已有配置** (Use existing profile) to switch modes. The profile picker also offers **全新安装到其他位置** (Install a new copy elsewhere).
- Auto-launch is limited to verified Build 4215 binaries. Open other versions manually. Sublime Text is free to evaluate and [requires a license for continued use](https://www.sublimetext.com/download). Setup makes no purchases or default app changes.
- Setup checks SHA-256 before using downloads. Allow access to Sublime Text, GitHub and Package Control. Some optional language tools may require additional setup.
- [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases) is optional. Setup keeps the current family if missing and uses size 16.

![Chinese setup in Ayu Mirage colors](docs/installer.png)

| Feature | Full | Appearance |
| --- | :---: | :---: |
| Ayu Mirage, A File Icon and Simplified Chinese menus | ✓ | ✓ |
| Compact controls, dark menus and colored brackets | ✓ | ✓ |
| Status bar and minimap hidden by default | ✓ | ✓ |
| Rounded carets, multiple selections and dark save prompt | ✓ | ✓ |
| Close the window with its last tab and start without previous tabs | ✓ | ✓ |
| Wrap at window width and ConvertToUTF8 | ✓ | Unchanged |
| Java, Python, JS/TS, HTML, CSS and JSON completion | ✓ | Unchanged |
| **Ctrl + Alt + L** to format the current file, with Ruff for Python | ✓ | Unchanged |
| Hide LSP diagnostics, hover and parameter hints, disable automatic formatting | ✓ | Unchanged |

**Choose Appearance to keep your current development setup.** Full mode changes global LSP preferences and disables capabilities such as rename, definition lookup and references on the listed servers. Servers may still analyze documents in the background. Java needs a compatible JDK for [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls). Some adapters may prompt for Node.js.

## Controls and limits

- Closing the last tab closes its window even with a folder open. The top-right **×** closes all tabs in that window and leaves other windows open.
- Sublime prompts you to save, discard or cancel when there are unsaved changes. Both modes disable hot exit, so a normal restart opens without the previous tabs. Save work before upgrading.
- Full mode turns off automatic completion popups. Press **Alt + /** to request suggestions and **Esc** to dismiss them. Existing shortcuts take priority. Appearance leaves completion alone.
- Rounded carets fade in and out at line ends and inside text, including multiple and reversed selections. Read-only views, overwrite mode and drawing failures use native carets. Set `mirage_round_end` or `mirage_save_prompt` to `false` in Preferences to disable either feature.

- Press **Ctrl + Alt + L** to format the whole file. Setup preserves existing user bindings for this shortcut or command. You can also press **Ctrl + Shift + P** and run `LSP: Format File`. For supported languages, use `LSP: Format Selection` to format a selection.
- Pyright provides Python completion. [LSP-ruff](https://packagecontrol.io/packages/LSP-ruff) downloads Ruff on first use for manual formatting only. Full mode disables Ruff linting, quick fixes and import sorting. Automatic formatting on save, paste and typing stays off.

- Drag empty tab space to move the window. Double-click to maximize or restore. Open the drop-down on the left or right-click the editor or tabs.
- Press **Ctrl + Alt + Shift + T** to toggle the system title bar. Existing shortcuts take precedence. Search the command palette for **Toggle Title Bar** if the binding is occupied.
- Splitting any window restores the native frame across all windows. Return every window to one group to resume. Changing themes also disables compact mode.
- Six colors cycle independently for each delimiter type. Comments and strings are skipped. Coloring stops above 4,194,304 characters or 50,000 delimiter candidates.
- If the helper exits unexpectedly, the system frame returns. Toggle compact mode off and on or restart after resolving the issue. Some dynamic third-party items may require native menus.

## Windows light mode

The installer, folder picker and startup notices stay dark in light mode. Select **更改目录** (Change folder), browse or paste a full path, then click **选择此目录** (Select this folder).

With Ayu Mirage active, native title bars stay dark when you split the editor or turn off the compact frame. The preset also requests dark title bars for standard dialogs on Sublime's UI thread. It releases its overrides when you change themes or unload the plugin and suspends them in high contrast mode.

The standard **Save Changes?** prompt for a modified file gets a dark background and amber focus highlight. The original dialog handles input and saving. High contrast, unfamiliar layouts or rendering failures leave native controls visible. Open, Save As and other dialogs may still use light backgrounds. The preset leaves Windows personalization, the taskbar, elevation prompts and other apps alone.

## Repair opening files from Explorer

After a move or reinstall, setup can detect a missing Sublime Text command or an obsolete Mirage launcher. Review the editor path and click **修复打开命令** (Repair open command) or **跳过** (Skip). For an existing installation, run the new installer and click **修复双击打开** (Repair opening files) on the restore page without uninstalling first. If the portable folder moved, select its current `Data` directory first.

Repair points the current user's Sublime Text open command directly at the selected editor for all files using that command. Windows default app choices and custom commands are preserved. Restoring the preset keeps the editor and the repaired direct command. For files never associated with Sublime Text, use **Open with** in Explorer.

## Optional file launcher

If setup detects a standard open command for this editor, you can opt in on the first launch prompt. Alternatively, press **Ctrl + Shift + P**, search for **Toggle File Launcher**, and confirm. Run the command again to disable it. Both profiles leave file associations alone by default.

- Requires a standard Windows open command for the current installation of Sublime Text. Custom commands and other editors are left alone. The default app selection stays intact.
- On opt-in, the Windows .NET Framework compiler builds a launcher locally using the editor’s full set of icon sizes. The tool records the original command under `MirageLauncher` in the data directory and sets a per-user open command. Disabling or uninstalling removes that override while preserving later changes.
- On a cold start the launcher waits for the compact frame, falling back to the native window after about 4 seconds. Launching sublime_text.exe directly or via an old shortcut bypasses the wait. The launcher checks for the same editor build next to a moved portable profile or, if the original is missing, in the last recorded install. If Windows cannot find the launcher itself, use the repair steps above.

## Restore or upgrade

Exit Sublime, run **Sublime-Mirage-Setup.exe** again, select the same data directory and click **卸载并还原** (Uninstall and restore). This also works with v1.0.0 backups. Restore before switching profiles, then run setup again.

To upgrade, restore with the new installer first, then run it again and select your preferred profile.

Restoring the preset keeps the editor, shortcut and Package Control. Existing users can keep their setup. Automatic component installation is exclusive to the EXE. The alternate script ZIP requires an existing editor and Package Control.

- Standard installs use `%APPDATA%\Sublime Text` and portable copies use their adjacent `Data` directory. The installer saves originals under `Sublime-Mirage-Backup` inside that directory. After rollback the backup is retained with a timestamp. Keep these local.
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
