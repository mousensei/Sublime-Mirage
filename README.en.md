![Sublime Mirage](docs/mirage-banner.svg)

<p align="center"><strong>Open a file. Follow the code. Make a quick edit.</strong><br>
A Sublime Text 4 preset for reading individual files on Windows 11.</p>

<p align="center">
  <strong><a href="https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe">Download for Windows x64</a></strong> ·
  <a href="https://github.com/mousensei/Sublime-Mirage/releases/latest">Release notes</a> ·
  <a href="docs/GUIDE.en.md">User guide</a> ·
  <a href="README.md">简体中文</a>
</p>

![One tab and the contents of sunset.py in the Light profile. Line 12 calls golden_hour, defined on line 4.](docs/preview-editor.png)

## Follow a function in a single file

Open a script from File Explorer. The sidebar, status bar and minimap start hidden. Open a second file and it gets its own tab. You can read both without setting up a project or installing a language runtime.

In the screenshot, line 12 calls `golden_hour`. How does it pick a time for the photo shoot?

1. Put the caret on `golden_hour` and press **F12** to jump to its definition on line 4. The function subtracts 45 minutes from sunset.
2. Press **Ctrl + Alt + ←** to return to the call and see which cities make the list.
3. Press **Ctrl + R** for an overview of the file’s functions and other symbols. If several definitions share a name, pick one by line number.

Code and prose wrap to the window with continuation lines indented. Logs, CSV and TSV keep each record on one line by default. **Alt + Z** toggles wrapping without changing the file.

## Make a one-line JSON file readable

Here’s the sunset data for the script. Press **Ctrl + Alt + L** to expand it in place. JSON formatting is built in.

![Before formatting, the whole JSON response occupies a single logical line that wraps in the editor.](docs/json-before.png)

![After formatting, the sunset and cloud cover fields line up under each city. A yellow dot marks the unsaved tab.](docs/json-after.png)

The yellow dot on the tab means **the changes are unsaved**. Press **Ctrl + Z** to return to the original in one step, or **Ctrl + S** to save the new layout.

The same shortcut works for 10 more languages. Mirage checks for an existing tool when you request formatting and asks before downloading one. HTML, SQL and XML formatting also require Node.js 18+ on Windows. [See tools and limitations by language](docs/GUIDE.en.md#formatting-and-optional-components)

## Choose a profile

Save your work, close Sublime Text and run [Sublime-Mirage-Setup.exe](https://github.com/mousensei/Sublime-Mirage/releases/latest/download/Sublime-Mirage-Setup.exe). The installer is in Chinese and can download Sublime Text and Package Control if needed. Chinese menus and file icons may arrive after the first launch.

| How you work | Choose |
| --- | --- |
| Open a file, read it and close it | **轻量体验 (Light)**. Closing the last tab closes the window. Reopened files start at the top. You’ll get a prompt for unsaved changes. |
| Keep your existing shortcuts, plugins and session behavior | **仅外观 (Appearance)**. Apply Ayu Mirage, the compact tab bar and reading colors while keeping your editing preferences. |

Light keeps completion popups off until you press **Alt + /**. For features such as cross-file references, enable language services (LSP) under **可选组件** in setup. Upgrading from the 1.9 Full profile disables the LSP packages Mirage added.

Setup preserves Windows default apps. Use **Open with** in File Explorer to choose Sublime Text for a file type. Sublime Text is free to evaluate and [requires a license for continued use](https://www.sublimetext.com/buy).

[Installation](docs/GUIDE.en.md#installation) · [All shortcuts](docs/GUIDE.en.md#reading-and-keyboard-shortcuts) · [Updates and recovery](docs/GUIDE.en.md#updates-and-recovery) · [Build and test](docs/RELEASE.md)

Sublime Mirage is an independent third-party preset and installer. [MIT license](LICENSE) · [Third-party notices](NOTICE.md)
