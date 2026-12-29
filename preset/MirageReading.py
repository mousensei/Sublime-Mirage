"""Light-mode reading defaults and explicit, current-buffer symbol navigation."""

import sublime
import sublime_plugin


WINDOW_SETTINGS = "MirageWindow.sublime-settings"
MAX_WRAP_SIZE = 16 * 1024 * 1024
MAX_WRAP_LINE = 64 * 1024
NO_WRAP_TYPES = (".log", ".csv", ".tsv")
overrides = {}


def apply_sidebar(window):
    visible = sublime.load_settings(WINDOW_SETTINGS).get("sidebar", False)
    window.set_sidebar_visible(visible, False)


def apply_reading(view):
    if view.element() or view.is_loading() or view.settings().get("is_widget"):
        return
    size = view.size()
    # Every overlong line contains a multiple of the limit. Ask Sublime for
    # line bounds only, never copy text or walk every row in a large buffer.
    large = size >= MAX_WRAP_SIZE
    long_line = not large and any(view.line(pos).size() >= MAX_WRAP_LINE
                                  for pos in range(MAX_WRAP_LINE - 1, size, MAX_WRAP_LINE))
    keys = []
    if large or long_line or (view.file_name() or "").lower().endswith(NO_WRAP_TYPES):
        keys.append("word_wrap")
    if large or long_line:
        keys.extend(("draw_indent_guides", "match_selection", "match_tags"))
    if large:
        keys.append("match_brackets")
    for key in keys:
        if view.settings().get(key, True):
            view.settings().set(key, False)
            overrides.setdefault(view.id(), set()).add(key)


class MirageReadingListener(sublime_plugin.EventListener):
    def on_new_window(self, window):
        apply_sidebar(window)

    def on_post_window_command(self, window, command_name, args):
        if command_name == "toggle_side_bar" and window.is_valid():
            prefs = sublime.load_settings(WINDOW_SETTINGS)
            prefs.set("sidebar", window.is_sidebar_visible())
            sublime.save_settings(WINDOW_SETTINGS)

    def on_load(self, view):
        apply_reading(view)

    def on_pre_close(self, view):
        # Reset the position Sublime remembers at close. Moving on load or
        # activation would also clobber file:line arguments and jump history.
        if (view.file_name() and not view.element() and not view.is_loading()
                and view.sheet() and not view.sheet().is_transient()
                and len(view.buffer().views()) == 1):
            view.sel().clear()
            view.sel().add(sublime.Region(0))
            view.set_viewport_position((0, 0), False)

    def on_close(self, view):
        overrides.pop(view.id(), None)


def plugin_loaded():
    for window in sublime.windows():
        apply_sidebar(window)
        for view in window.views():
            apply_reading(view)


def plugin_unloaded():
    for window in sublime.windows():
        for view in window.views():
            for key in overrides.get(view.id(), ()):
                if view.settings().get(key) is False:
                    view.settings().erase(key)
    overrides.clear()


class MirageGotoDefinitionCommand(sublime_plugin.TextCommand):
    def want_event(self):
        return True

    def run(self, edit, event=None):
        view = self.view
        if event:
            origin = view.window_to_text((event["x"], event["y"]))
        elif len(view.sel()) == 1:
            origin = view.sel()[0].b
        else:
            view.show_popup("请将一个光标放在要查找的名称上。")
            return
        if view.size() >= MAX_WRAP_SIZE:
            view.show_popup("大文件已暂停符号查找，请使用 Ctrl+F 搜索。")
            return
        word = view.substr(view.word(origin))
        # Use the same syntax-provided regions as Ctrl+R. Compare the actual
        # identifier too, since displayed symbols may include a signature.
        matches = {}
        if word:
            for symbol in view.symbol_regions():
                if symbol.name.strip() == word or view.substr(symbol.region) == word:
                    matches[symbol.region.begin()] = symbol.name.strip()
        if not matches:
            view.show_popup("当前文件中未找到对应定义。可使用 Ctrl+R 查看符号列表。")
            return
        version = view.change_count()
        points = sorted(matches)

        def jump(index):
            if index < 0 or not view.is_valid():
                return
            if version != view.change_count():
                view.show_popup("文件已修改，请重新查找定义。")
                return
            target = points[index]
            view.run_command("add_jump_record", {"selection": origin})
            view.sel().clear()
            view.sel().add(sublime.Region(target))
            view.show_at_center(target)
            view.run_command("add_jump_record", {"selection": target})

        if len(points) == 1:
            jump(0)
        else:
            items = ["%s    ·    第 %d 行" % (matches[p], view.rowcol(p)[0] + 1) for p in points]
            view.window().show_quick_panel(items, jump, placeholder="请选择当前文件中的定义")
