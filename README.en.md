<div align="center">
  <img src="docs/mirage-banner.svg" alt="Sublime Mirage" width="840" />

  <p><strong>Open a file. Follow the code. Make a quick edit — a compact Sublime Text 4 preset for single-file reading on Windows 11.</strong></p>

  <p>
    <a href="https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0"><img src="https://img.shields.io/badge/version-v2.0.0-CA8600?style=flat-square" alt="version" /></a>
    <a href="#30-second-quick-start"><img src="https://img.shields.io/badge/platform-Windows%2011%20x64-0EA5E9?style=flat-square" alt="platform" /></a>
    <a href="#key-features"><img src="https://img.shields.io/badge/target-Sublime%20Text%204-D97706?style=flat-square" alt="target" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-64748B?style=flat-square" alt="license" /></a>
  </p>

  <p>
    <strong>
      <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe">Download for Windows x64</a> ·
      <a href="docs/GUIDE.en.md">User Guide</a> ·
      <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest">Release Notes</a> ·
      <a href="README.md">简体中文</a>
    </strong>
  </p>
</div>

<p align="center">
  <img src="docs/preview-editor.png" alt="One tab and the contents of sunset.py in the Light profile. Line 12 calls golden_hour, defined on line 4." width="840" />
  <br />
  <sub><em>Reading a single Python file in the Light profile: compact tab bar, depth-colored brackets, comment highlights, no project ceremony.</em></sub>
</p>

## Why Sublime Mirage

| Common Pain Point | How Sublime Mirage Solves It |
| --- | --- |
| Opening a standalone script or config in a full IDE feels heavy, while setting up Sublime Text 4, theme, and Chinese menus from scratch is tedious | One graphical installer (Chinese UI) fetches missing components automatically and bundles **Ayu 6.2.1**; the default **Light** profile opens files immediately with no project setup or LSP overhead |
| Native title bars, menu bars, status bars, and minimaps eat vertical reading space | Integrates the menu trigger and window controls into a **compact tab strip**, hiding the sidebar, status bar, and minimap by default |
| Title bars, context menus, and save prompts flash bright white in Windows Light Mode | Keeps dark title bars, dark context menus, and a dark **Save Changes?** dialog under Windows Light Mode without touching system personalization |
| Minified JSON or messy snippets are hard to read, yet installing full language servers just for formatting is overkill | Press **Ctrl + Alt + L** to format in place (built-in JSON + 10 more languages via opt-in standalone tools), with no auto-save and one-step **Ctrl + Z** undo |
| Applying third-party presets risks clobbering personal plugins and shortcuts with no clean rollback | Automatically backs up your profile before applying changes and supports in-place updates, profile switching, and 1-click lossless restore; choose **Appearance** to keep existing habits |

## Open a File, Follow the Code, Make a Quick Edit

### Follow a function in a single file

Open a script from File Explorer and read right away; open another file and it gets its own tab. No project folder or language runtime is required. In `sunset.py` above:

1. Place the caret on `golden_hour` on line 12 and press **F12** (or **Ctrl + B** / **Ctrl + click**) to jump to its definition on line 4.
2. Press **Ctrl + Alt + ←** (or mouse side button) to return to the call site.
3. Press **Ctrl + R** for an overview of the file's functions and symbols; pick by line number when names collide.

Code and prose wrap to the window with continuation lines indented, while logs, CSV, and TSV stay unwrapped by default. Press **Alt + Z** anytime to toggle wrapping without modifying the file. Fallback encoding uses **GB18030** when UTF detection fails.

### Make a one-line JSON file readable

When sunset data arrives compressed onto one line, press **Ctrl + Alt + L** to expand it in place — **JSON formatting is built in**. The yellow dot on the tab indicates **unsaved changes**: press **Ctrl + Z** to return to the original in one step, or **Ctrl + S** to save.

| Before formatting (single logical line) | After formatting (expanded in place, unsaved) |
| :---: | :---: |
| ![Before formatting, the whole JSON response occupies a single logical line](docs/json-before.png) | ![After formatting, fields line up under each city with an unsaved yellow dot](docs/json-after.png) |

### On-demand formatting for 11 languages

The same **Ctrl + Alt + L** shortcut covers 11 languages. Mirage checks for existing local tools first; if missing, it shows version, size, and origin and **asks before downloading with SHA-256 verification**. Everything runs locally:

| Languages | Tool | Notes & Prerequisites |
| --- | --- | --- |
| **JSON** | Built in | Strict JSON; preserves key order, duplicate keys, escapes, and raw number spelling |
| **Python** | Ruff | Formatting only; no Pyright or Python runtime needed |
| **JavaScript / TypeScript / CSS** | Biome | Single standalone binary; no Node.js required |
| **Java / C / C++** | clang-format | Single standalone binary; no JDK required for Java |
| **HTML / SQL / XML** | Prettier / sql-formatter / Prettier XML | Requires Node.js 18+ on Windows `PATH` (SQL: single standard `SELECT`/`WITH` query; XML skips `DOCTYPE`) |

> See full tool scope, custom formatter paths, and WSL policies in [Formatting and optional components](docs/GUIDE.en.md#formatting-and-optional-components)

## Key Features

- **Compact Tab Bar & Windows Light Mode Styling**: Places menu dropdown and window buttons inside the tab row, keeping the installer, title bars, context menus, and single-file **Save Changes?** dialogs dark even in Windows Light Mode.
- **Calm Reading Typography & Visual Aids**: Bundles Ayu Mirage 6.2.1 with 16 px font size (uses [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases) if installed) and +1 px top/bottom line padding, active-scope indent guide highlighting, 6-color nested brackets (skipping strings and comments), upright readable comments with `TODO` / `FIXME` / `NOTE` highlights, and fading rounded carets.
- **Sunset Splash & Optional File Launcher**: Cold starts from the Start menu or optional file launcher display the golden mountain icon and sunset cover until the compact frame paints (~3.8 s fallback timeout), plus built-in Explorer open-command repair after moving or reinstalling portable copies.
- **Standalone Formatting & Optional LSP (Windows / WSL)**: The Light profile ships without LSP or background environment probing; enable LSP anytime under **可选组件** (Optional components) with automatic Windows + running-WSL detection and silent fallback when runtimes are missing.
- **Safe Merging, In-Place Updates & 1-Click Restore**: Merges settings, packages, and key bindings carefully, halts on conflicting custom files, and supports in-place updates, profile switching, and byte-for-byte restore.

## Profiles & Quick Start

### Profile Comparison: Light vs. Appearance

| Feature | Light (`轻量体验`, default) | Appearance (`仅外观`) |
| --- | :---: | :---: |
| Ayu Mirage 6.2.1, A File Icon, and Simplified Chinese menus | ✓ | ✓ |
| Compact tab bar, dark menus, dark save prompt, and rounded carets | ✓ | ✓ |
| 16 px typography & line padding, active indent guide, 6-color brackets | ✓ | ✓ |
| Hidden sidebar / status bar / minimap; close window on last tab; reopen at top | ✓ | Unchanged |
| Smart soft wrap (off for logs / CSV / TSV) and GB18030 fallback encoding | ✓ | Unchanged |
| Local definition jump (`F12` / `Ctrl+B` / `Ctrl+click`) & navigation history | ✓ | Unchanged |
| `Alt + /` manual completion & `Ctrl + Alt + L` 11-language formatting (LSP off) | ✓ | Unchanged |

### 30-Second Quick Start

1. Save your work, close all Sublime Text windows, and run **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** (Chinese UI; [release notes & SHA-256 checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)).
2. Choose **轻量体验** (Light, recommended) or **仅外观** (Appearance). Fresh machines need no prior Sublime Text, Package Control, or Python — Setup downloads official portable Build 4215 and Package Control 4.2.8 with SHA-256 checks.
3. Verify the target path and click **下载并安装** (or **开始安装** when components exist). Upgrading from v1.9 Full via **立即更新** migrates to Light and disables Mirage-added LSP packages by default.
4. Click **启动编辑器** (Launch editor). Stay online while Package Control finishes installing Chinese menus and file icons (English menus may appear briefly on first launch).

| Graphical Installer | Optional Components (LSP & Formatters) |
| :---: | :---: |
| ![Sublime Mirage installer UI in Ayu Mirage colors](docs/installer.png) | ![Optional components manager for LSP and standalone formatters](docs/components.png) |

## Shortcuts Cheatsheet

| Action / Shortcut | Behavior |
| --- | --- |
| **F12** / **Ctrl + B** / **Ctrl + click** | Jump to local definition in the current file (Light profile; pick among duplicates) |
| **Ctrl + Alt + ← / →** / mouse side buttons | Jump back or forward in navigation history |
| **Ctrl + R** / **Ctrl + G** | Open file symbol outline / go to line |
| **Alt + Z** | Toggle soft wrap for the current file without editing it |
| **Ctrl + Alt + L** | Format current file in place (no auto-save; **Ctrl + Z** undoes in one step) |
| **Alt + /** / **Esc** | Trigger / dismiss completion manually in Light profile (auto-popups stay off) |
| **Ctrl + Alt + Shift + T** | Toggle native Windows title bar (Command Palette: `Toggle Title Bar`) |
| Drag / double-click empty tab space | Move window / maximize or restore; top-left button opens dropdown menu |

> See all shortcuts, key-binding precedence, and toggle flags in [Reading and keyboard shortcuts](docs/GUIDE.en.md#reading-and-keyboard-shortcuts)

## Rules, Boundaries & Restore

- **Deliberate Boundaries**: No persistent project tree, no automatic parent-directory scanning, no auto-saving after formatting, no silent tool downloads, and no changes to Windows personalization or default apps (use **Open with** in File Explorer to associate file types).
- **Large-File & UI Fallbacks**: Formatting and rainbow brackets skip files over `4,194,304` characters; files reaching `16,777,216` characters or `65,536` characters per line disable wrap, guides, and matching; split views, theme changes, and Windows high-contrast mode restore native title bars and controls automatically.
- **Backup & 1-Click Restore**: Original files and rollback metadata are stored in `Sublime-Mirage-Backup` inside your data directory. Close Sublime Text and re-run Setup to repair, switch profiles, or **卸载并还原** (Uninstall and restore) while preserving your editor, Start menu shortcut, Package Control, third-party packages, and fonts.
- **Verification & Licensing**: Release binaries are unsigned — download only from this repository's Releases and verify against `SHA256SUMS.txt`, or inspect the source and build locally. Sublime Text is free to evaluate and [requires a license for continued use](https://www.sublimetext.com/buy).

**Full Documentation**: [Installation](docs/GUIDE.en.md#installation) · [Reading & Shortcuts](docs/GUIDE.en.md#reading-and-keyboard-shortcuts) · [Formatting & Components](docs/GUIDE.en.md#formatting-and-optional-components) · [Updates & Recovery](docs/GUIDE.en.md#updates-and-recovery) · [Build & Test](docs/RELEASE.md)

## Acknowledgements & License

Sublime Mirage is an independent third-party preset and installer, not affiliated with or endorsed by Sublime HQ or any upstream project. Sincere thanks to the authors and maintainers of:

- **[Sublime Text](https://www.sublimetext.com/) & [Package Control](https://github.com/sublimehq/package_control)** (Sublime HQ): Core editor and package ecosystem; release archives do not redistribute Sublime Text — Setup downloads it directly from Sublime HQ.
- **[Ayu Theme](https://github.com/dempfi/ayu)** ([@dempfi](https://github.com/dempfi), MIT License): Foundation for Ayu Mirage; the Windows bundle ships `ayu` v6.2.1 with its original MIT license intact.
- **Packages & Formatters**: Thanks to [A File Icon](https://packagecontrol.io/packages/A%20File%20Icon), [LocalizedMenu](https://packagecontrol.io/packages/LocalizedMenu), [Sublime LSP](https://packagecontrol.io/packages/LSP), [Ruff](https://github.com/astral-sh/ruff), [Biome](https://biomejs.dev/), [clang-format](https://clang.llvm.org/docs/ClangFormat.html), [Prettier](https://prettier.io/), [sql-formatter](https://github.com/sql-formatter-org/sql-formatter), and [Maple Mono NF CN](https://github.com/subframe7536/maple-font) (optional font).

- This project's own code, templates, docs, and custom artwork are licensed under the [MIT License](LICENSE). Full third-party and runtime notices are in [NOTICE.md](NOTICE.md) and [notices/](notices/).
- Language: [简体中文](README.md)
