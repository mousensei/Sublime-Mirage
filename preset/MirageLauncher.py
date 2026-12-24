"""Explicit opt-in from the command palette, independent of the selected preset."""

from pathlib import Path
import runpy
import sys

import sublime
import sublime_plugin


class MirageLauncherCommand(sublime_plugin.ApplicationCommand):
    busy = False

    def is_enabled(self):
        return sys.platform == "win32" and not self.busy

    def run(self):
        root = Path(sublime.packages_path()).parent.resolve()
        editor = Path(sublime.executable_path())
        active = (root / "MirageLauncher/state.json").is_file()
        if active:
            message = "停用双击启动器，恢复原有的文件打开命令？"
        else:
            message = (
                "启用后，双击已关联到 Sublime Text 的文件时，会等待紧凑标题栏就绪再显示窗口。\n\n"
                "将使用本机 .NET Framework 编译启动器，备份并调整当前用户的打开命令。"
                "保留默认应用和原版程序。可再次运行本命令还原。"
            )
        if not self.is_enabled() or not sublime.ok_cancel_dialog(message, "停用" if active else "启用"):
            return
        self.busy = True

        def apply():
            try:
                manager = runpy.run_path(str(Path(__file__).parent / "CompactFrameSupport/launcher.py"))
                if active:
                    manager["disable"](root)
                else:
                    manager["enable"](root, editor)
            except Exception as exc:
                sublime.set_timeout(
                    lambda reason=str(exc): sublime.error_message("Sublime Mirage\n" + reason)
                )
            else:
                sublime.set_timeout(
                    lambda: sublime.status_message("双击启动器已停用" if active else "双击启动器已启用")
                )
            finally:
                self.busy = False

        sublime.set_timeout_async(apply)
