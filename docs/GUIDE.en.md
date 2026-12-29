# Sublime Mirage user guide

[Home](../README.en.md) · [简体中文](GUIDE.md)

[Installation](#installation) · [Reading and keyboard shortcuts](#reading-and-keyboard-shortcuts) · [Formatting and optional components](#formatting-and-optional-components) · [Updates and recovery](#updates-and-recovery) · [Build from source](#build-from-source)

## Installation

1. Download and run **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** (Chinese UI; [release notes & SHA-256 checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)). No prior Sublime Text, Package Control, or Python installation is needed. If Sublime Text is running, save your files and close all windows first.
2. Choose **轻量体验** (Light, recommended) or **仅外观** (Appearance). For a fresh install, click **更改位置** (Change location), pick a drive or parent folder, enter a new folder name, and click **确认位置** (Confirm) — e.g., drive D with the default name installs to `D:\Sublime Text (Mirage)`.
3. Verify the target path and click **下载并安装** (Download and install), or **开始安装** (Install) if both components are already present.
4. Click **启动编辑器** (Launch editor) once the theme is ready. Setup preselects the file launcher when it detects the standard open command for this editor. **稍后启动** (Launch later) also saves your choice. Stay online while Package Control installs Chinese menus, file icons, and selected language adapters. Menus may appear in English at first.

> Fresh portable installations start with the menu bar, minimap and status bar hidden in the first empty window. Existing sessions are preserved. Use the **Sublime Text (Mirage)** Start menu shortcut afterward so the launcher waits for the compact frame before showing the window.

<p align="center">
  <img src="ui-installer.png" alt="Sublime Mirage installer UI in Ayu Mirage colors" width="760" />
</p>

### How the Installer Handles Your Environment

| Current Environment | Installer Action |
| --- | --- |
| No Sublime Text 4 detected | Downloads [official portable Build 4215](https://www.sublimetext.com/download) (Windows x64), installs per user, creates a Start menu shortcut, and installs Package Control |
| Existing editor, missing Package Control | Installs [Package Control 4.2.8](https://github.com/sublimehq/package_control/releases/tag/4.2.8) without replacing your editor |
| Both components present | Skips downloads, backs up your profile, and applies the preset |

- **Locations & Portable Profiles**: Defaults to `%LOCALAPPDATA%\Programs\Sublime Text (Mirage)` and creates a new target folder without touching existing files or folders. The last portable install path is recorded in `%LOCALAPPDATA%\Sublime Mirage\portable.txt` for detection and restore. Existing portable users can pick their `Data` folder via **更改目录** (Change directory) or switch between **使用已有配置** (Use existing profile) and **全新安装到其他位置** (Install elsewhere).
- **Verification & Licensing**: Setup verifies its downloads with SHA-256 (requires access to Sublime Text, GitHub, and Package Control). Auto-launch is restricted to verified Build 4215 binaries; open other builds manually. Sublime Text is free to evaluate and [requires a license for continued use](https://www.sublimetext.com/download). Setup never makes purchases or changes Windows default apps.
- **Optional Font**: [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases) is optional; if missing, your current font family is kept and both profiles use font size 16.

### Light and Appearance profiles

**Light (轻量体验)** is the default. Open individual files from Explorer as tabs. The sidebar, minimap and status bar start hidden. Reopened files start at the top. Code wraps at the window edge, while logs, CSV and TSV stay unwrapped. Sublime uses GB18030 as the fallback encoding for Chinese text. If detection fails, protect any edits before choosing File → Reopen with Encoding.

**Appearance (仅外观)** applies the theme, Chinese menus, type, guides and bracket styling. It preserves session, wrapping, navigation and formatter preferences. Existing plugins can continue running.

## Reading and keyboard shortcuts

| Action / Shortcut | Behavior & Rules |
| --- | --- |
| Drag / double-click empty tab space | Move window / maximize or restore; left button opens the dropdown menu, and editor/tabs support dark context menus |
| **Ctrl + Alt + Shift + T** | Toggle the native system title bar (preserves existing shortcuts; also available as **Toggle Title Bar** in the command palette) |
| **Alt + /** and **Esc** | Request / dismiss completion manually in Light mode (auto-popups stay off; existing bindings win; untouched in Appearance mode) |
| **Ctrl + Alt + L** | Format the current file in place, also available from the command palette |
| **Ctrl + R**, **Ctrl + G** | File symbols and go to line |
| **Ctrl + B**, **F12**, **Ctrl + click** | Local definition. Choose among duplicates. These replace the default build and additive click bindings in Light |
| **Ctrl + Alt + Left / Right**, mouse side buttons | Jump back or forward |
| **Alt + Z** | Toggle soft wrap |
| **Ctrl + Shift + P** → **LSP: Goto Definition** / **LSP: Find References** | With optional LSP enabled, place the caret on a symbol and choose the command. Availability depends on the server and project index. |
| Close last tab | Light mode closes the window even with a folder open. Appearance keeps your existing settings. |
| `mirage_round_end` / `mirage_save_prompt` | Set the first key to `false` to disable rounded carets or the second to `false` to disable dark styling for save prompts and single-button messages |

- **Split View & Fallback**: Splitting any window restores native title bars across all windows until every window returns to a single group. Switching themes or an unexpected helper exit also restores the native frame automatically. Some dynamic third-party menu items may require native menus.
- **Large-File & Caret Safeguards**: Bracket coloring skips files over `4,194,304` characters or `50,000` delimiter candidates. Read-only views, overwrite mode, and drawing failures automatically fall back to native carets.

## Formatting and optional components

### Independent formatting

Use **Ctrl+Alt+L** to format the current buffer and **Ctrl+Z** to undo. Nothing is saved automatically. Closing, renaming or editing during a job discards its result. Inputs over 4,194,304 characters are skipped. Review changes before saving.

| Files | Tool | Scope |
|---|---|---|
| JSON | Built in | Strict JSON. Keeps repeated keys, spelling of numbers, escapes and key order |
| Python | Ruff | Formatting only |
| JavaScript, TypeScript, CSS | Biome | One executable |
| Java, C, C++ | clang-format | No JDK needed. Complex conditionals may trigger a bracket check |
| HTML | Prettier | Requires Node.js 18+ on the Windows PATH |
| SQL | sql-formatter | Same requirement. One standard SELECT or WITH query |
| XML | Prettier + XML plugin | Same requirement. Strict whitespace, no DOCTYPE |

Use existing tools or approve a pinned download from PyPI or npm. Setup verifies SHA-256 before placing files under `Mirage Tools` in the data directory. Formatting runs locally. Close the editor, then open **可选组件** in Setup to review, update or remove private copies. Existing tools are read-only. Remove private tools before uninstalling the preset or keep them for a future installation.

![Optional components](ui-components.png)

Set trusted absolute paths in the `formatters` object of `Packages/User/MirageEnvironment.sublime-settings`, for example `{"formatters":{"ruff":"D:/Tools/ruff.exe"}}`. Ruff, Biome and clang-format can also use running WSL distributions. Set `"policy":"windows_only"` for Windows only. Formatting uses the buffer without running project scripts.

### Optional language services

Enable LSP under **可选组件** for semantic features. This applies global LSP preferences, installs language adapters and enables environment detection. Servers may analyze files in the background. Formatting remains available after you disable LSP.

**Development environments**　Open the Command Palette with **Ctrl + Shift + P** and search for **Development Environments** to inspect the current window and choose Auto, Windows first, WSL first, or Windows only. Each service is checked when a matching file opens. After installing tools or starting WSL, run **Rescan Language Servers** to retry in this window.

- Auto honors valid explicit settings first. Local files prefer Windows and fall back to running WSL distributions. Files opened through the `wsl.localhost` or `wsl$` shares prefer their own distribution. Starting stopped distributions is opt-in. Use separate windows for projects in different distributions.
- Missing runtimes leave basic editing and syntax highlighting available without a missing-runtime dialog. This affects language servers only. Build commands, terminals and system `PATH` stay unchanged. Adapters may still download their own dependencies or report unrelated errors.
- The current Java adapter requires JDK 25 or newer. Windows checks explicit settings, `JAVA_HOME`, `PATH` and common installation directories, including IDEA runtimes with a compiler. WSL can use `jdtls` or the Linux launcher bundled with the LSP-jdtls server. Interrupted or incomplete Java dependency downloads are retried up to twice with certificate verification enabled.
- WSL needs `/usr/bin/python3`, default drive mounts under `/mnt` and the relevant service commands. The detector uses `PATH` and mise without sourcing interactive shell files. Pyright, TypeScript, HTML, CSS and JSON require Node.js and the corresponding command (`pyright-langserver`, `typescript-language-server`, `vscode-html-language-server`, `vscode-css-language-server` or `vscode-json-language-server`). Python formatting checks for `ruff` separately. Pyright prefers the project’s `.venv/bin/python`.

## File Launcher & Explorer Repair

### Repair Opening Files from Explorer

After moving a portable copy or reinstalling, setup detects broken Sublime Text commands or obsolete Mirage launchers and prompts you to **修复打开命令** (Repair open command) or **跳过** (Skip). Existing installations can run the new installer and click **修复双击打开** (Repair opening files) on the **管理 Sublime Mirage** maintenance page without uninstalling first (select your current `Data` folder first if moved).

Repair points the current user's Sublime Text open command directly at the selected editor while keeping Windows default app choices and custom commands intact. Restoring the preset preserves the editor and the repaired direct command. For unassociated file types, use **Open with** in Explorer.

### File launcher

For either profile, the graphical installer preselects the launcher when it detects the standard open command for this editor. Click **启动编辑器** (Launch editor), **稍后启动** (Launch later), or **完成** (Finish) to apply your choice. Uncheck the box or dismiss the prompt to keep the current command. After installation, press **Ctrl + Shift + P** and run **Toggle File Launcher** to switch it on or off.

- Applies only to files using a standard Windows open command for the current Sublime Text installation; custom commands, other editors, and default app selections remain untouched.
- Setup uses Windows' built-in .NET Framework compiler to build a local launcher. It stores the original command under `MirageLauncher` in your data directory and sets a per-user override. Disabling or uninstalling removes the override while preserving later edits.
- The Mirage launchers, Start menu shortcut and associated files that inherit the launcher icon use the gold mountain logo. Editor windows use it while the Mirage theme is active. The original `sublime_text.exe` keeps its icon and digital signature.
- A cold start from the Start menu or file launcher shows a sunset and an animated gold line. When the launcher catches the new window before it first appears, it asks Windows to show the taskbar button as soon as both gold icons are ready. The editor appears once the compact title bar and controls are painted, without waiting for the taskbar animation. Forwarding a file to an existing window skips the loading screen.
- The launcher releases the window on failure or after about 3.8 seconds. Actual startup time still depends on system load, the editor and third-party plugins. Running `sublime_text.exe` directly or via old shortcuts bypasses the loading screen.
- The launcher tracks the same build if moved alongside a portable profile and checks the last recorded install if the original path is missing.

## Updates and recovery

- **Windows Light Mode Boundaries**: Dark content moves with the single-file **Save Changes?** prompt and standard single-button Sublime Text messages, including LSP errors. The native dialog handles clicks, keyboard input, and saving. High contrast mode, unfamiliar layouts, or rendering errors fall back to native controls. Open, Save As, and other dialogs may still render light. Windows personalization, the taskbar, elevation prompts, and other apps are never modified.
- **Backup & Merging**: Standard installs use `%APPDATA%\Sublime Text` and portable copies use their adjacent `Data` directory. Originals and rollback metadata live in `Sublime-Mirage-Backup` inside that directory (kept locally with a timestamp after rollback). Rewritten JSON settings are normalized (original comments stay in the backup), and conflicting custom theme or code files halt installation for manual review.
- **Sessions**. Light mode disables hot exit. Appearance preserves your session and closing settings. Upgrading an older Appearance install rolls back the previous exit overrides where possible.

### Update, switch or restore

![Management screen](ui-manage.png)

Save your work, close all Sublime Text windows, run the new **Sublime-Mirage-Setup.exe** and check the data directory. Pre-1.8 manifests do not record the exact version. Setup labels them **旧版** and infers the mode from the managed files.

- **立即更新** migrates older Full installations to Light with Mirage-managed LSP disabled. Appearance stays unchanged. Same-version repair keeps component choices.
- **切换安装模式** lets you review a different profile before applying it. Setup updates legacy installs at the same time. Conflicting local plugin edits stop the update.
- **卸载并还原** followed by **确认还原** restores unchanged managed settings byte-for-byte and preserves subsequent edits where possible. The editor, shortcut, Package Control, third-party packages and fonts remain installed.
- Updates stage a recovery point and attempt rollback on write failures. Previous backups are archived with timestamps. If rollback fails, preserve the Sublime-Mirage-Backup-pending-* folder and review the error.
- **Signing & Checksums**: Automatic component setup is exclusive to the EXE; the script ZIP requires an existing editor and Package Control. Release binaries are unsigned — download only from this repository and verify against `SHA256SUMS.txt`, or inspect the source and build locally.

## Build from source

Run the commands below from the repository root. The Windows installer bundles a private Python runtime for the window helper. Running from source requires Windows x64 Python 3.10+ with Tk. Tested on **Windows 11 · Sublime Text Build 4215 · Ayu 6.2.1 · Python 3.12**. For portable copies, pass `--data "D:\Sublime Text\Data"` pointing to the directory containing `Packages` after closing that instance.

```powershell
# Install light or appearance. Use full to opt into LSP, uninstall to restore.
# Switch with update-light, update-appearance or update-full. Use Setup for bundled installations.
py -3 -I -B mirage.py light

# Run unit tests
py -3 -I -B -m unittest discover -s tests -v
```

- [Building Windows Releases](RELEASE.md)

## Acknowledgements & Copyright Notice

Sublime Mirage is an independent third-party preset and setup utility, not affiliated with or endorsed by Sublime HQ or any upstream project. Sincere thanks to the original authors and maintainers of the projects that make this setup possible:

- **[Sublime Text](https://www.sublimetext.com/) & [Package Control](https://github.com/sublimehq/package_control)** (Sublime HQ): Core editor and package manager. Sublime Text is proprietary software (free to evaluate; continued use requires a license from Sublime HQ). Release archives do not redistribute the editor — setup downloads it directly from the official publisher.
- **[Ayu Theme](https://github.com/dempfi/ayu)** ([@dempfi](https://github.com/dempfi), MIT License): Foundation for the Ayu Mirage theme and color scheme. The Windows bundle includes `ayu` v6.2.1 with its original MIT copyright and `LICENSE` file intact.
- **Community Packages**: Thanks to the authors of [A File Icon](https://packagecontrol.io/packages/A%20File%20Icon), [LocalizedMenu](https://packagecontrol.io/packages/LocalizedMenu), [Sublime LSP](https://packagecontrol.io/packages/LSP), [LSP-ruff](https://github.com/sublimelsp/LSP-ruff), [LSP-jdtls](https://github.com/sublimelsp/LSP-jdtls), and [Ruff](https://github.com/astral-sh/ruff).
- **[Maple Mono NF CN](https://github.com/subframe7536/maple-font)** ([@subframe7536](https://github.com/subframe7536)): Optional recommended font, installed separately by the user.

- For third-party and runtime licenses, see [NOTICE.md](../NOTICE.md) and [notices/](../notices/)
