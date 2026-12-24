# Third-party notices

The MIT license applies to this project's own code, configuration templates, documentation and custom control artwork. Sublime Mirage is an independent preset. Sublime Text, Ayu and the other add-ons retain their respective names and licenses.

- Sublime Text and Package Control are prerequisites. The editor, user licenses, session files and project data are excluded.
- Package Control resolves [ayu](https://packagecontrol.io/packages/ayu), [A File Icon](https://packagecontrol.io/packages/A%20File%20Icon), [LocalizedMenu](https://packagecontrol.io/packages/LocalizedMenu), [ConvertToUTF8](https://packagecontrol.io/packages/ConvertToUTF8), [LSP](https://packagecontrol.io/packages/LSP) and language adapters. The theme override references Ayu's installed separator texture.
- [Maple Mono NF CN](https://github.com/subframe7536/maple-font) is optional and installed separately.

The graphical installer embeds the Windows x64 archive. The archive contains a PyInstaller bootloader and a private Python runtime. Python, Tcl/Tk and PyInstaller notices ship under `runtime/_internal/NOTICE` in the archive and `MirageRuntime/_internal/NOTICE` after installation. See [additional runtime notices](notices/) for Tcl, libffi, zlib and OpenSSL. This product includes software developed by the OpenSSL Project for use in the OpenSSL Toolkit. The bundle includes Windows runtime components used by the Python distribution. The runtime is separate from the source tree and is copied locally only when using the bundled installer.
