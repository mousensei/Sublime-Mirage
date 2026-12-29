<div align="center">

<img alt="Sublime Mirage" src="./docs/mirage-logo.svg" width="368" />

**Between Notepad and an IDE — built for reading code, ready for quick edits.**

[![Version](https://img.shields.io/badge/version-v2.0.0-111827?style=flat-square)](https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0)
[![Platform](https://img.shields.io/badge/platform-Windows%2011%20x64-2563EB?style=flat-square)](#ready-in-seconds-reversible-anytime)
[![Engine](https://img.shields.io/badge/based%20on-Sublime%20Text%204-D97706?style=flat-square)](#ready-in-seconds-reversible-anytime)
[![License](https://img.shields.io/badge/license-MIT-7C3AED?style=flat-square)](./LICENSE)

**[⬇️ Download Installer (`Setup.exe`)](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** · **[📖 User Guide](./docs/GUIDE.en.md)** · **[📋 Release Notes](https://github.com/mousensei/Sublime-Mirage/releases/tag/v2.0.0)** · **[简体中文](./README.md)**

</div>

<p align="center">
  <img src="./docs/ui-editor.png" alt="Reading a single Python file sunset.py in Sublime Mirage Light profile" width="860" />
  <br />
  <sub><em>Double-click a script and read right away: compact tab strip, active indent guide, depth-colored brackets, zero project ceremony.</em></sub>
</p>

---

Not every file deserves a full IDE, and not every piece of code should be read in Notepad.

Double-click a script, log, or minified JSON in File Explorer. The window opens right away—no workspace wizard, no background indexing, no nagging popups. Follow a function to its definition, step back to where you left off, tidy a few lines, and close the window when you're done.

**Sublime Mirage** sits between Notepad and an IDE: a quiet Windows 11 tool built around reading code, ready for quick edits. Powered by Sublime Text 4 with a guided installer (Chinese UI) that fetches everything automatically—no prior Sublime Text setup required.

---

## A Quiet Canvas Built for Reading

- **Distraction-Free Single-File Window**: The menu trigger and window controls live inside a compact tab strip, with the sidebar, status bar, and minimap tucked away by default. Title bars, context menus, and save prompts stay dark even in Windows Light Mode.
- **Typography Tuned for Long Reads**: Ships with Ayu Mirage colors and generous spacing (using [Maple Mono NF CN](https://github.com/subframe7536/maple-font/releases) when installed), an active-scope indent guide, 6-color nested brackets, and crisp upright comments that keep structure effortless to scan.
- **Follow Code Without a Project**: Press **`Ctrl + R`** for the symbol outline, **`F12`** / **`Ctrl + click`** to jump to a local definition, and **`Ctrl + Alt + ←`** (or mouse side buttons) to step back. Smart soft wrap adapts to code vs. logs/CSV/TSV, with GB18030 fallback for Chinese encodings.

> Full shortcut map, key-binding precedence, and encoding details: [Reading and keyboard shortcuts](./docs/GUIDE.en.md#reading-and-keyboard-shortcuts).

---

## Ready When You Want to Edit

Hit a one-line JSON payload or a messy snippet? Press **`Ctrl + Alt + L`** to format it in place. Nothing is auto-saved—press **`Ctrl + Z`** to restore the original in one step if you were only reading, or **`Ctrl + S`** to keep it.

JSON formatting is built in, and the same shortcut covers **11 languages** on demand (Python, JavaScript / TypeScript / CSS, Java, C / C++, HTML, SQL, XML). Missing formatters ask before downloading, verify SHA-256, and run strictly offline. Completion stays quiet until you press **`Alt + /`**.

| Before formatting (single line) | After formatting (expanded in place, unsaved) |
| :---: | :---: |
| ![Before formatting, minified single-line JSON](./docs/ui-json-before.png) | ![After formatting, cleanly indented with unsaved yellow dot](./docs/ui-json-after.png) |

> Tool scope, custom formatter paths, and optional LSP support: [Formatting and optional components](./docs/GUIDE.en.md#formatting-and-optional-components).

---

## Ready in Seconds, Reversible Anytime

1. Download and run **[Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe)** (Chinese UI; [release notes & SHA-256 checksums](https://github.com/mousensei/Sublime-Mirage/releases/latest)). Close any open Sublime Text windows first.
2. Pick the default **轻量体验** (Light) profile—Setup downloads and verifies Sublime Text 4 Portable and Package Control automatically when missing. Already customized Sublime Text? Choose **仅外观** (Appearance) to keep your existing workflow intact.
3. Original files are backed up automatically before any change. Re-run Setup anytime to update in place, switch profiles, toggle optional components, or **restore byte-for-byte**.

| Graphical Installer | Optional Components (Formatters & LSP) |
| :---: | :---: |
| ![Sublime Mirage graphical installer in Ayu Mirage palette](./docs/ui-installer.png) | ![Optional components manager for formatters and LSP](./docs/ui-components.png) |

> Profile comparison, file launcher, upgrades, and recovery: [Installation](./docs/GUIDE.en.md#installation) · [Updates and recovery](./docs/GUIDE.en.md#updates-and-recovery).

---

## Boundaries, Trust & License

- **Deliberate Boundaries**: No persistent project tree, no parent-directory scanning, no auto-saving or silent downloads, and no changes to Windows themes or default apps. Large files trigger automatic performance safeguards.
- **Verification & Independence**: Release binaries are unsigned—download only from this repository's [Releases](https://github.com/mousensei/Sublime-Mirage/releases) and verify `SHA256SUMS.txt`, or build from source via [Build & Test](./docs/RELEASE.md). Sublime Mirage is an independent third-party preset and installer, not affiliated with Sublime HQ. Sublime Text is free to evaluate and [requires a license for continued use](https://www.sublimetext.com/buy).
- **Credits & License**: Built with gratitude to Sublime Text, Package Control, [Ayu Theme](https://github.com/dempfi/ayu), and upstream package/formatter maintainers (full list in [NOTICE.md](./NOTICE.md) and [Acknowledgements](./docs/GUIDE.en.md#acknowledgements--copyright-notice)). Original code and templates are licensed under the [MIT License](./LICENSE).
