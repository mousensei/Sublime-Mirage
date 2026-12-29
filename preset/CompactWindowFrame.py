"""Compact Windows frame for Sublime Text. Native resize borders are retained."""

import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import sublime
import sublime_plugin

if sys.platform == "win32":
    import ctypes as c
    from ctypes import wintypes as wt

    api = c.WinDLL("user32", use_last_error=True)
    get_style = api.GetWindowLongW
    get_style.argtypes = [wt.HWND, c.c_int]
    get_style.restype = wt.LONG
    set_style = api.SetWindowLongW
    set_style.argtypes = [wt.HWND, c.c_int, wt.LONG]
    set_style.restype = wt.LONG
    update_frame = api.SetWindowPos
    update_frame.argtypes = [wt.HWND, wt.HWND, c.c_int, c.c_int, c.c_int, c.c_int, wt.UINT]
    update_frame.restype = wt.BOOL
    api.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, c.c_int, c.c_int, wt.UINT]
    api.LoadImageW.restype = wt.HICON
    api.SendMessageTimeoutW.argtypes = [
        wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, c.POINTER(c.c_size_t)
    ]

CAPTION = 0x00C00000
RESIZABLE = 0x00040000
GWL_STYLE = -16
# SWP_FRAMECHANGED | NOACTIVATE | NOZORDER | NOMOVE | NOSIZE
FRAME_ONLY = 0x0020 | 0x0010 | 0x0004 | 0x0002 | 0x0001
PREFS = "Preferences.sublime-settings"
STARTING = "SublimeMirage.Starting.v1"
DEFERRED_TAB = "SublimeMirage.DeferredTab.v1"
ICONS_READY = "SublimeMirage.IconsReady.v1"
FRAME_READY = "SublimeMirage.FrameReady.v1"
alive = False
lock = threading.Lock()
logger = logging.getLogger(__name__)


def enabled():
    return (
        alive
        and sys.platform == "win32"
        and sublime.load_settings(PREFS).get("mirage_frame_ready", False)
    )


def requested():
    prefs = sublime.load_settings(PREFS)
    return bool(prefs.get("compact_window_frame") and prefs.get("theme") == "ayu-mirage.sublime-theme")


def change_frame(hwnd, hide):
    # These calls send synchronous messages to the editor process. Never run
    # them inside a Sublime event or while the editor is waiting on Python.
    with lock:
        if (hide and not alive) or desired.get(hwnd) != hide or not api.IsWindow(wt.HWND(hwnd)):
            return
        old = get_style(hwnd, GWL_STYLE)
        if not old & RESIZABLE:
            return
        new = old & ~CAPTION if hide else old | CAPTION
        if new != old:
            if not set_style(hwnd, GWL_STYLE, new):
                if hide:
                    sublime.set_timeout(lambda: frame_failed(hwnd))
                return
            if not update_frame(hwnd, None, 0, 0, 0, 0, FRAME_ONLY):
                set_style(hwnd, GWL_STYLE, old)
                if hide:
                    sublime.set_timeout(lambda: frame_failed(hwnd))
                return
        window = wt.HWND(hwnd)
        if hide and api.GetPropW(window, STARTING) == 2:
            # sync() already confirmed the controls process. Signal only once
            # the editor has handled SWP_FRAMECHANGED on its own UI thread.
            api.SetPropW(window, FRAME_READY, 1)
        colors.wake.set()


# Windows 11 COLORREF values are BGR. Explicit colors also work when
# Windows uses light app mode. Leave system-drawn dialog contents alone.
DARK_FRAME = {20: 1, 34: 0x403329, 35: 0x30241F, 36: 0xDFE8EB}


if sys.platform == "win32":
    dwm = c.WinDLL("dwmapi")
    enum_proc = c.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    api.EnumThreadWindows.argtypes = [wt.DWORD, enum_proc, wt.LPARAM]

    class HighContrast(c.Structure):
        _fields_ = [("size", wt.DWORD), ("flags", wt.DWORD), ("scheme", wt.LPWSTR)]


def high_contrast():
    info = HighContrast()
    info.size = c.sizeof(info)
    return not api.SystemParametersInfoW(0x42, info.size, c.byref(info), 0) or bool(info.flags & 1)


def window_pid(hwnd):
    pid = wt.DWORD()
    api.GetWindowThreadProcessId(wt.HWND(hwnd), c.byref(pid))
    return pid.value


def dialogs(thread, pid):
    # Some Sublime message boxes have no owner. Inspect only its UI thread.
    found = []
    name = c.create_unicode_buffer(64)

    @enum_proc
    def visit(hwnd, unused):
        if (
            api.IsWindowVisible(wt.HWND(hwnd))
            and api.GetClassNameW(wt.HWND(hwnd), name, len(name))
            and name.value == "#32770"
            and window_pid(hwnd) == pid
        ):
            found.append(hwnd)
        return True

    api.EnumThreadWindows(thread, visit, 0)
    return found


def attribute(hwnd, key):
    value = wt.DWORD()
    if dwm.DwmGetWindowAttribute(wt.HWND(hwnd), key, c.byref(value), 4) == 0:
        return value.value
    return None


def paint_frame(hwnd, saved, restore=False):
    # Some builds accept COLORREF writes but reject reads with E_INVALIDARG.
    # In that case release the override with DWMWA_COLOR_DEFAULT.
    for key, color in DARK_FRAME.items():
        current = attribute(hwnd, key)
        if restore:
            if key not in saved or current not in (None, color):
                continue
            color = saved[key]
        elif key not in saved:
            saved[key] = current if current is not None else (0 if key == 20 else 0xFFFFFFFF)
        if current != color:
            dwm.DwmSetWindowAttribute(wt.HWND(hwnd), key, c.byref(wt.DWORD(color)), 4)


def icon_message(hwnd, kind, icon=None):
    # WM_GETICON / WM_SETICON on the editor thread. Never wait on a hung editor.
    result = c.c_size_t()
    message = 0x007F if icon is None else 0x0080
    if api.SendMessageTimeoutW(hwnd, message, kind, icon or 0, 2, 200, c.byref(result)):
        return result.value
    return None


def set_icons(hwnd):
    path = str(script.with_name("Mirage.ico"))
    dpi = api.GetDpiForWindow(wt.HWND(hwnd)) or 96
    saved = {}
    for kind, metric in ((1, 11), (0, 49)):  # ICON_BIG / ICON_SMALL
        size = api.GetSystemMetricsForDpi(metric, dpi)
        icon = api.LoadImageW(None, path, 1, size, size, 0x10)  # IMAGE_ICON, LR_LOADFROMFILE
        if icon:
            # The launcher's temporary icon dies with that process. Restore
            # the editor's class icon instead when switching away from Mirage.
            temporary = api.GetPropW(wt.HWND(hwnd), "SublimeMirage.StartIcon.v1." + str(kind))
            previous = icon_message(hwnd, kind, icon)
            if previous is not None:
                saved[kind] = (icon, 0 if previous == temporary else previous)
    if len(saved) == 2:
        api.SetPropW(wt.HWND(hwnd), ICONS_READY, 1)
    return saved


def restore_icons(hwnd, saved):
    if hwnd:
        api.RemovePropW(wt.HWND(hwnd), ICONS_READY)
    for kind, (icon, previous) in saved.items():
        if hwnd:
            current = icon_message(hwnd, kind)
            if current is None or (current == icon and icon_message(hwnd, kind, previous) is None):
                continue  # Never free an icon that may still be displayed.
        api.DestroyIcon(wt.HICON(icon))


class FrameColors:
    """Keep DWM work off Sublime's UI thread, even during modal dialogs."""

    def __init__(self):
        self.owners = ()
        self.wake = threading.Event()
        self.worker = None
        self.stopping = False

    def track(self, windows):
        handles = (w.hwnd() for w in windows)
        owners = tuple((hwnd, window_pid(hwnd)) for hwnd in handles if isinstance(hwnd, int))
        if owners == self.owners or self.stopping:
            return
        self.owners = owners
        if self.worker is None:
            self.worker = threading.Thread(target=self.run, daemon=True)
            self.worker.start()
        self.wake.set()

    def close(self):
        self.stopping = True
        self.wake.set()

    def run(self):
        saved = {}
        icons = {}
        while True:
            refresh = self.wake.is_set()
            self.wake.clear()
            done = self.stopping
            owners = () if done else self.owners
            for hwnd, pid in list(icons):
                if (hwnd, pid) not in owners or window_pid(hwnd) != pid:
                    restore_icons(hwnd if window_pid(hwnd) == pid else None, icons.pop((hwnd, pid)))
            for hwnd, pid in owners:
                if pid and (hwnd, pid) not in icons and window_pid(hwnd) == pid:
                    icons[hwnd, pid] = set_icons(hwnd)
            targets = {}
            if owners and not high_contrast():
                threads = {}
                for hwnd, pid in owners:
                    if not pid or window_pid(hwnd) != pid:
                        continue
                    targets[hwnd] = pid
                    thread = api.GetWindowThreadProcessId(wt.HWND(hwnd), None)
                    if thread:
                        threads[thread] = pid
                for thread, pid in threads.items():
                    for popup in dialogs(thread, pid):
                        targets[popup] = pid
            for hwnd, pid in list(saved):
                if targets.get(hwnd) != pid:
                    original = saved.pop((hwnd, pid))
                    if window_pid(hwnd) == pid:
                        paint_frame(hwnd, original, restore=True)
            for hwnd, pid in targets.items():
                if refresh or (hwnd, pid) not in saved:
                    paint_frame(hwnd, saved.setdefault((hwnd, pid), {}))
            if done:
                return
            self.wake.wait(0.25 if owners else None)


colors = FrameColors()

helpers = {}
desired = {}
previous = {}
failed = False
script = Path(__file__).parent / "CompactFrameSupport/controls.pyw"


def frame_failed(hwnd):
    if alive and desired.get(hwnd):
        fail("Windows could not apply compact mode.")


def launch_command():
    data = Path(sublime.packages_path()).parent
    bundled = data / "MirageRuntime/Mirage.exe"
    if bundled.is_file():
        return [str(bundled), "--window"]
    prefs = sublime.load_settings(PREFS)
    explicit = prefs.get("mirage_python")
    if explicit:
        paths = [Path(explicit)]
    else:
        paths = []
        for var, pattern in (
            ("APPDATA", "uv/python/cpython-3.*-windows-x86_64-none/pythonw.exe"),
            ("LOCALAPPDATA", "Programs/Python/Python3*/pythonw.exe"),
        ):
            if os.getenv(var):
                paths.extend(sorted(Path(os.environ[var]).glob(pattern), reverse=True))
        # Prefer the tested Tk build when several managed Pythons coexist.
        paths.sort(key=lambda p: not p.parent.name.startswith("cpython-3.12-"))
    for path in paths:
        if path.is_absolute() and path.is_file() and script.is_file():
            return [str(path), "-I", "-B", str(script)]
    return []


def native(window, hide):
    if not window.is_valid():
        return
    hwnd = window.hwnd()
    if not hwnd:
        return
    if hide:
        if not get_style(hwnd, GWL_STYLE) & RESIZABLE:
            return
        if window.id() not in previous:
            previous[window.id()] = (window.is_menu_visible(), window.get_tabs_visible())
        if window.is_menu_visible():
            window.set_menu_visible(False)
        if not window.get_tabs_visible():
            window.set_tabs_visible(True)
    else:
        old = previous.pop(window.id(), None)
        if old is None:
            return
        if window.is_menu_visible() != old[0]:
            window.set_menu_visible(old[0])
        if window.get_tabs_visible() != old[1]:
            window.set_tabs_visible(old[1])
    desired[hwnd] = hide
    threading.Thread(target=change_frame, args=(hwnd, hide), daemon=True).start()


# ST's built-in menus have dynamic labels. They may be absent in a clean install.
CAPTIONS = {
    "cut": "Cut",
    "copy": "Copy",
    "paste": "Paste",
    "select_all": "Select All",
    "undo": "Undo",
    "redo": "Redo",
    "soft_undo": "Soft Undo",
    "soft_redo": "Soft Redo",
    "toggle_full_screen": "Toggle Full Screen",
    "toggle_distraction_free": "Distraction Free Mode",
    "toggle_side_bar": "Toggle Side Bar",
    "toggle_minimap": "Toggle Minimap",
    "toggle_status_bar": "Toggle Status Bar",
    "toggle_panel": "Toggle Panel",
    "close_by_index": "Close",
    "close_others_by_index": "Close Other Tabs",
    "close_to_right_by_index": "Close Tabs to the Right",
    "close_selected": "Close Selected Tabs",
    "close_unselected": "Close Unselected Tabs",
    "open_context_url": "Open URL",
    "goto_definition": "Go to Definition",
    "copy_path": "Copy File Path",
    "new_file": "New File",
    "prompt_open_file": "Open File…",
    "save": "Save",
    "save_as": "Save As…",
}


def menu_label(entry):
    return entry.get("caption") or CAPTIONS.get(entry.get("command"), "")


menu_cache = {}


def menu_source(resource="Main.sublime-menu"):
    cached = menu_cache.get(resource)
    now = time.monotonic()
    if cached and now < cached[2]:
        return cached[1]

    # Merge contribution points in package order, including localized overrides.
    def merge(dest, entries):
        by_id = {item["id"]: item for item in dest if item.get("id")}
        for entry in entries:
            if entry.get("platform") not in (None, "Windows", "!OSX", "!Linux"):
                continue
            ident = entry.get("id")
            old = by_id.get(ident)
            if old is None:
                old = {}
                dest.append(old)
                if ident:
                    by_id[ident] = old
            old.update({k: v for k, v in entry.items() if k != "children"})
            if "children" in entry:
                merge(old.setdefault("children", []), entry["children"])

    # Only cache static definitions. Captions for recent files, checked states
    # and commands targeting a view are still evaluated on every invocation.
    sources = []
    for path in sublime.find_resources(resource):
        try:
            sources.append((path, sublime.load_resource(path)))
        except Exception:
            logger.exception("Sublime Mirage could not load menu %s", path)
    if cached and cached[0] == sources:
        menu_cache[resource] = (sources, cached[1], now + 1)
        return cached[1]
    result = []
    for path, text in sources:
        try:
            merge(result, sublime.decode_value(text))
        except Exception:
            logger.exception("Sublime Mirage could not parse menu %s", path)
    menu_cache[resource] = (sources, result, now + 1)
    return result


def popup_tree(window):
    commands = {}
    view = window.active_view()
    tabs = window.views_in_group(window.active_group())
    recent = {
        "open_recent_file": window.file_history(),
        "open_recent_folder": sublime.folder_history(),
        "open_recent_project_or_workspace": sublime.project_history(),
    }
    marks = builds = None

    def leaf(label, name, args, marked=False):
        index = len(commands) + 1
        commands[index] = (name, dict(args))
        return [label.replace("&", "&&"), index, bool(marked)]

    def dynamic(name):
        if name == "$file_types":
            current = view.syntax() if view else None
            return [
                leaf(s.name, "set_file_type", {"syntax": s.path}, current == s)
                for s in sorted(sublime.list_syntaxes(), key=lambda s: s.name.casefold())
                if not s.hidden
            ]
        items = []
        for key, ext, cmd, arg in [
            ("$build_systems", "sublime-build", "set_build_system", "file"),
            ("$macros", "sublime-macro", "run_macro_file", "file"),
            ("$dictionaries", "dic", "set_setting", "value"),
        ]:
            if name != key:
                continue
            for path in sorted(sublime.find_resources("*." + ext), key=lambda s: Path(s).stem.casefold()):
                args = {arg: ("res://" if key == "$macros" else "") + path}
                if key == "$dictionaries":
                    args["setting"] = "dictionary"
                items.append(leaf(Path(path).stem, cmd, args))
        return items

    def build(entries):
        nonlocal marks, builds
        rows = []
        for entry in entries:
            caption = menu_label(entry)
            name = entry.get("command", "")
            args = entry.get("args", {})
            index = args.get("index", -1)
            if caption == "-":
                if rows and rows[-1]:
                    rows.append(None)
                continue
            if name.startswith("$"):
                rows.extend(dynamic(name))
                continue
            checked = False
            if name in recent:
                paths = recent[name]
                if not 0 <= index < len(paths):
                    continue
                caption = str(paths[index])
            elif name == "select_by_index":
                if not 0 <= index < len(tabs):
                    continue
                tab = tabs[index]
                caption = tab.name() or os.path.basename(tab.file_name() or "") or "未命名"
                checked = tab == view
            elif name == "select_bookmark" and view:
                if marks is None:
                    marks = view.get_regions("bookmarks")
                if not 0 <= index < len(marks):
                    continue
                caption = "第 %s 行" % (view.rowcol(marks[index].begin())[0] + 1)
            elif name == "set_build_system" and index >= 0:
                if builds is None:
                    builds = (window.project_data() or {}).get("build_systems", [])
                if index >= len(builds):
                    continue
                caption = builds[index].get("name", "")
            elif name in ("toggle_setting", "set_setting") and view and "setting" in args:
                checked = view.settings().get(args["setting"]) == args.get("value", True)
            elif name in ("toggle_menu", "toggle_tabs"):
                # The tab strip is the window frame in compact mode.
                continue
            elif name == "lsp_fold":
                if args.get("hidden"):
                    continue
                caption = caption or "LSP 折叠"
            if not caption:
                continue
            if "children" in entry:
                children = build(entry["children"])
                if not children:
                    continue
                rows.append([caption, children, False])
            elif name:
                rows.append(leaf(caption, name, args, checked))
            else:
                continue
            if entry.get("mnemonic"):
                key = entry["mnemonic"]
                rows[-1][0] = rows[-1][0].replace("(" + key + ")", "(&" + key + ")")
        if rows and not rows[-1]:
            rows.pop()
        return rows

    return build(menu_source()), commands


last_repo = None


def in_repository(path):
    global last_repo
    if not path:
        return False
    directory = Path(path).parent
    now = time.monotonic()
    if last_repo and last_repo[0] == directory and now < last_repo[1]:
        return last_repo[2]
    found = any((d / ".git").exists() for d in Path(path).parents)
    last_repo = (directory, now + 2, found)
    return found


def context_tree(window, view, event):
    commands = {}
    path = view.file_name()
    point = view.window_to_text((event["x"], event["y"]))
    line = view.substr(view.line(point))
    is_url = bool(re.search(r"(?:https?|ftp)://", line))
    synt = view.syntax()
    web = bool(synt and ("html" in synt.scope or "xml" in synt.scope))
    repo = None
    shortcuts = {
        "cut": "Ctrl+X",
        "copy": "Ctrl+C",
        "paste": "Ctrl+V",
        "select_all": "Ctrl+A",
        "goto_definition": "F12",
    }
    translations = {"diff_changes": "查看未保存的更改…", "lsp_format": "格式化代码"}

    def build(nodes):
        nonlocal repo
        rows = []
        for entry in nodes:
            label = menu_label(entry)
            cmd = entry.get("command", "")
            if label == "-":
                if rows and rows[-1]:
                    rows.append(None)
                continue
            if "children" in entry:
                children = build(entry["children"])
                if children:
                    rows.append([label, children, False])
                continue
            if not cmd:
                continue
            if cmd == "open_context_url" and not is_url:
                continue
            if cmd == "open_in_browser" and not web:
                continue
            if repo is None and (cmd.startswith("sublime_merge_") or cmd in ("revert_hunk", "toggle_inline_diff")):
                repo = in_repository(path)
            if cmd.startswith("sublime_merge_") and not repo:
                continue
            if cmd == "force_reopen_as" and not (
                path and Path(path).suffix.lower() in (".jpg", ".gif", ".png", ".jpeg", ".webp", ".bmp")
            ):
                continue
            if cmd in ("revert_hunk", "toggle_inline_diff") and not (repo or view.is_dirty()):
                continue
            if cmd == "goto_definition" and not view.substr(view.word(point)).strip():
                continue
            if cmd in ("copy_path", "open_dir", "open_terminal", "reveal_in_side_bar") and not path:
                continue
            label = translations.get(cmd, label)
            if not label:
                continue
            args = dict(entry.get("args", {}))
            if cmd in ("open_dir", "open_terminal"):
                args = sublime.expand_variables(args, window.extract_variables())
            if cmd in (
                "open_context_url",
                "goto_definition",
                "mirage_goto_definition",
                "toggle_inline_diff",
                "revert_hunk",
            ) or cmd.startswith("lsp_"):
                args["event"] = event
            if cmd in shortcuts:
                label += "\t" + shortcuts[cmd]
            index = len(commands) + 1
            commands[index] = (cmd, args)
            rows.append([label, index, False])
        if rows and not rows[-1]:
            rows.pop()
        return rows

    entries = menu_source("Context.sublime-menu")
    if sublime.load_settings(WINDOW_SETTINGS).get("reading", False):
        # Do not mutate cached menu contributions shared with other views.
        entries = [item for item in entries if item.get("command") not in
                   ("goto_definition", "lsp_format", "lsp_format_document")]
        if not view.is_read_only():
            entries.append({"command": "mirage_format", "caption": "格式化当前文件"})
        if view.substr(view.word(point)).strip():
            entries.append({"command": "mirage_goto_definition", "caption": "跳转到文件内定义"})
    return build(entries), commands


def tab_tree(window, group, index):
    sheets = window.sheets_in_group(group)
    target = sheets[index]
    selected = window.selected_sheets_in_group(group)
    active = target in selected
    many = active and len(selected) > 1
    right = index + 1 < len(sheets)
    compare = {s.id() for s in window.selected_sheets() if s.view()}
    compare.add(target.id())
    commands = {}
    rows = []
    for item in menu_source("Tab Context.sublime-menu"):
        label = menu_label(item)
        name = item.get("command", "")
        if label == "-":
            if rows and rows[-1]:
                rows.append(None)
            continue
        if name == "compact_tab_popup" or not name:
            continue
        if name == "close_others_by_index" and (not active or many or len(sheets) < 2):
            continue
        if name == "close_selected" and not many:
            continue
        if name == "close_unselected" and (not many or len(sheets) == len(selected)):
            continue
        if name in ("close_to_right_by_index", "close_unmodified_to_right_by_index") and not right:
            continue
        if name == "diff_views":
            if len(compare) != 2 or not target.view():
                continue
            label = "比较所选标签页…" if many else "与当前标签页比较…"
        if name == "new_file":
            label += "\tCtrl+N"
        if name == "prompt_open_file":
            label += "\tCtrl+O"
        if not label:
            continue
        args = dict(item.get("args", {}))
        if args.get("group") == -1:
            args["group"] = group
        if args.get("index") == -1:
            args["index"] = index
        key = len(commands) + 1
        commands[key] = (name, args)
        rows.append([label, key, False])
    if rows and not rows[-1]:
        rows.pop()
    return rows, commands


def tab_snapshot(w, group):
    return (
        group,
        tuple(s.id() for s in w.sheets_in_group(group)),
        tuple(s.id() for s in w.selected_sheets()),
    )


class CompactTabPopupCommand(sublime_plugin.WindowCommand):
    # The native tab menu supplies a resolved group and tab index here.
    # Never infer the target from tab widths or switch the selected document.
    def is_visible(self, group=-1, index=-1):
        w = self.window
        proc = helpers.get(w.id())
        if not alive or not enabled() or not proc or proc.poll() is not None:
            return False
        if group < 0 or group >= w.num_groups() or not 0 <= index < w.num_sheets_in_group(group):
            return False
        hwnd = wt.HWND(w.hwnd())
        if get_style(hwnd, GWL_STYLE) & CAPTION or not w.get_tabs_visible():
            return False
        pt = wt.POINT()
        # Plugin host and the menu helper may use different DPI awareness.
        # Map the actual click to fractions of this window's client rectangle.
        rect = wt.RECT()
        if not api.GetCursorPos(c.byref(pt)) or not api.ScreenToClient(hwnd, c.byref(pt)):
            return False
        if not api.GetClientRect(hwnd, c.byref(rect)) or not rect.right or not rect.bottom:
            return False
        anchor = {"tab": [pt.x / rect.right, pt.y / rect.bottom]}
        snapshot = tab_snapshot(w, group)
        rows, commands = tab_tree(w, group, index)
        if not rows:
            return False

        def show():
            if not alive or not w.is_valid() or helpers.get(w.id()) is not proc:
                return
            if group >= w.num_groups() or snapshot != tab_snapshot(w, group):
                return
            send_popup(proc, rows, commands, anchor, tabs=snapshot)

        # Post, never send synchronously while the editor is building the popup.
        if api.PostMessageW(hwnd, 0x001F, 0, 0):
            sublime.set_timeout(show)
        return False

    def run(self, group=-1, index=-1):
        pass


def send_popup(process, tree, commands, position=None, view=None, tabs=None):
    token = getattr(process, "menu_token", 0) + 1
    process.menu_token = token
    process.menu_actions = commands
    process.context_target = view
    process.tab_target = tabs
    if position is not None:
        api.AllowSetForegroundWindow(process.pid)
    payload = json.dumps([token, position, tree], ensure_ascii=True) + "\n"

    def write():
        try:
            with process.write_lock:
                if process.menu_token == token:
                    process.stdin.write(payload)
                    process.stdin.flush()
        except (ValueError, OSError):
            pass

    threading.Thread(target=write, daemon=True).start()


class CompactEditorContextCommand(sublime_plugin.TextCommand):
    def run(self, edit, location):
        view = self.view
        w = view.window()
        proc = helpers.get(w.id()) if w else None
        if not proc:
            return
        try:
            tree, commands = context_tree(w, view, location)
            send_popup(proc, tree, commands, [location["x"], location["y"]], view)
        except Exception:
            logger.exception("Sublime Mirage is falling back to the native context menu")
            view.run_command("context_menu", {"event": location, "compact_native": True})

    def is_visible(self):
        return True


def offer_menu(window, process):
    try:
        tree, commands = popup_tree(window)
    except Exception:
        logger.exception("Sublime Mirage is falling back to the command palette")
        tree = [["命令面板…", 1, False]]
        commands = {1: ("show_overlay", {"overlay": "command_palette"})}
    send_popup(process, tree, commands)


def handle(window, process, event):
    if not alive or not window.is_valid() or helpers.get(window.id()) is not process:
        return
    if event == "ready":
        process.ready = True
        sync()
    elif event == "menu" and enabled():
        offer_menu(window, process)
    elif event.startswith("choose ") and enabled():
        _, token, choice = event.split()
        if int(token) != getattr(process, "menu_token", None):
            return
        action = process.menu_actions.get(int(choice))
        process.menu_actions = {}
        tabs = process.tab_target
        if tabs is not None and (tabs[0] >= window.num_groups() or tabs != tab_snapshot(window, tabs[0])):
            return
        view = process.context_target
        if view is not None:
            if not view.is_valid() or view.window() != window:
                return
            if window.active_view() != view:
                window.focus_view(view)
        if action:
            window.run_command(*action)
    elif event == "stopped":
        fail("Window helper stopped. Check Python/Tk or the Windows bundle.")


def listen(window, process):
    try:
        for line in process.stdout:
            event = line.strip()
            if event in ("ready", "menu") or re.fullmatch(r"choose [0-9]+ [0-9]{1,6}", event):
                sublime.set_timeout(lambda msg=event: handle(window, process, msg))
            elif event:
                print("Mirage helper:", event)
    finally:
        sublime.set_timeout(lambda: handle(window, process, "stopped"))


def stop(wid):
    proc = helpers.pop(wid, None)
    if proc and proc.poll() is None:
        proc.terminate()


def start(window):
    command = launch_command()
    if not command:
        fail("Install the Windows bundle or set mirage_python to Python with Tk.")
        return
    hwnd = window.hwnd()
    pid = wt.DWORD()
    api.GetWindowThreadProcessId(wt.HWND(hwnd), c.byref(pid))
    try:
        proc = subprocess.Popen(
            command + [str(hwnd), str(pid.value)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=0x08000000,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        fail(str(exc))
        return
    proc.write_lock = threading.Lock()
    proc.ready = False
    wid = window.id()
    helpers[wid] = proc
    threading.Thread(target=listen, args=(window, proc), daemon=True).start()

    def timeout():
        if helpers.get(wid) is proc and not proc.ready:
            fail("Window helper startup timed out.")

    sublime.set_timeout(timeout, 8000)


def mark(value):
    prefs = sublime.load_settings(PREFS)
    if value:
        if not prefs.get("mirage_frame_ready"):
            prefs.set("mirage_frame_ready", True)
    elif prefs.has("mirage_frame_ready"):
        prefs.erase("mirage_frame_ready")


def restore():
    mark(False)
    for wid in list(helpers):
        stop(wid)
    for w in sublime.windows():
        hwnd = w.hwnd()
        if isinstance(hwnd, int) and hwnd and api.GetPropW(wt.HWND(hwnd), STARTING):
            sublime.set_timeout_async(lambda h=hwnd: recover_launcher(h))
        if w.id() in previous:
            native(w, False)


def fail(message):
    global failed
    failed = True
    restore()
    print("Sublime Mirage:", message)
    sublime.status_message("Mirage: " + message)


def sync():
    global failed
    if not alive or sys.platform != "win32":
        return
    wins = [w for w in sublime.windows() if w.is_valid() and w.hwnd()]
    mirage = sublime.load_settings(PREFS).get("theme") == "ayu-mirage.sublime-theme"
    colors.track(wins if mirage else [])
    if not requested():
        failed = False
        restore()
        return
    if failed:
        return
    # Theme settings apply to all windows. Never duplicate the buttons on a split.
    if (
        not wins
        or any(w.num_groups() != 1 for w in wins)
        or "Packages/ayu/ayu-mirage.sublime-theme"
        not in sublime.find_resources("ayu-mirage.sublime-theme")
        or not all(
            (script.parent / name).is_file()
            for name in ("window-icons.png", "tab-base.png", "nav-left.png", "nav-right.png")
        )
    ):
        restore()
        return
    for w in wins:
        if w.id() not in helpers:
            start(w)
            if failed:
                return
    if all(helpers[w.id()].ready and helpers[w.id()].poll() is None for w in wins):
        mark(True)
        for w in wins:
            if w.id() not in previous or get_style(w.hwnd(), GWL_STYLE) & CAPTION:
                native(w, True)


def finish_install():
    # Allowlist exactly three choices. Never turn arbitrary data into settings.
    prefs = sublime.load_settings(PREFS)
    pending = prefs.get("mirage_pending_assets")
    if not isinstance(pending, dict) or not pending:
        return
    waiting = pending.copy()
    for key, asset in (
        ("theme", "ayu/ayu-mirage.sublime-theme"),
        ("color_scheme", "ayu/ayu-mirage.sublime-color-scheme"),
        ("file_icon_theme", "A File Icon/icons/color/A File Icon.sublime-file-icons"),
    ):
        name = asset.split("/")[-1]
        if waiting.get(key) == name and "Packages/" + asset in sublime.find_resources(name):
            prefs.set(key, name)
            del waiting[key]
    if pending != waiting:
        if waiting:
            prefs.set("mirage_pending_assets", waiting)
        else:
            prefs.erase("mirage_pending_assets")
        sublime.save_settings(PREFS)


def recover_launcher(hwnd):
    # Recover both older launchers (1) and the DWM-aware launcher (2).
    window = wt.HWND(hwnd)
    mode = api.GetPropW(window, STARTING)
    if mode not in (1, 2):
        return
    if mode == 2:
        for key in (2, 3):
            dwm.DwmSetWindowAttribute(window, key, c.byref(wt.DWORD(0)), 4)
    flags = get_style(hwnd, -20)
    deferred = mode == 2 and api.GetPropW(window, DEFERRED_TAB) == 1
    # If the launcher exited unexpectedly, let Windows recreate the taskbar
    # button on show. Never clear another window's own WS_EX_TOOLWINDOW.
    show = deferred and api.IsWindowVisible(window) and update_frame(window, None, 0, 0, 0, 0, 0x97)
    if flags & 0x80000:
        api.SetLayeredWindowAttributes(window, 0, 255, 2)
    if flags & 0x80000 or deferred:
        set_style(hwnd, -20, flags & ~(0x80080 if deferred else 0x80000))
    if show:
        update_frame(window, None, 0, 0, 0, 0, 0x57)
    if deferred:
        api.RemovePropW(window, DEFERRED_TAB)
    api.RemovePropW(window, STARTING)
    api.RemovePropW(window, FRAME_READY)


def observe():
    if alive and sys.platform == "win32":
        finish_install()
        sync()
        sublime.set_timeout(observe, 1500)


def changed():
    sublime.set_timeout(sync, 80)


class ToggleCompactWindowFrameCommand(sublime_plugin.ApplicationCommand):
    def run(self):
        if sys.platform != "win32":
            return
        prefs = sublime.load_settings(PREFS)
        value = not prefs.get("compact_window_frame", False)
        restore()
        prefs.set("compact_window_frame", value)
        sublime.save_settings(PREFS)
        sync()


def close_empty_folder_window(window):
    # Sublime's close_windows_when_empty excludes windows with folders.
    if (
        window.is_valid()
        and window.hwnd()
        and window.folders()
        and not window.sheets()
        and sublime.load_settings(WINDOW_SETTINGS).get("close_folder_on_last_tab", False)
        and sublime.load_settings(PREFS).get("close_windows_when_empty", False)
    ):
        window.run_command("close_window")


WINDOW_SETTINGS = "MirageWindow.sublime-settings"


def apply_window_defaults(window):
    if window.is_valid():
        settings = sublime.load_settings(WINDOW_SETTINGS)
        window.set_status_bar_visible(settings.get("status_bar", False))
        window.set_minimap_visible(settings.get("minimap", False))


class CompactWindowFrameEvents(sublime_plugin.EventListener):
    def on_post_save(self, view):
        if (view.file_name() or "").endswith(".sublime-menu"):
            menu_cache.clear()

    def on_text_command(self, view, command_name, args):
        if command_name != "context_menu" or not args or not enabled():
            return
        if args.pop("compact_native", False):
            return
        w = view.window()
        event = args.get("event", {})
        if not w or w.id() not in helpers or view not in w.views():
            return
        if "x" not in event or "y" not in event:
            return
        if get_style(w.hwnd(), GWL_STYLE) & CAPTION:
            return
        return ("compact_editor_context", {"location": dict(event)})

    def on_new_window(self, window):
        apply_window_defaults(window)
        sublime.set_timeout(sync)

    def on_pre_close(self, view):
        # A tab button can close a view without a window command. Ignore panels.
        window = view.window()
        if window and window.get_view_index(view)[1] >= 0 and len(window.sheets()) == 1:
            sublime.set_timeout(lambda: close_empty_folder_window(window))

    def on_pre_close_window(self, window):
        stop(window.id())
        previous.pop(window.id(), None)
        if sys.platform == "win32":
            desired.pop(window.hwnd(), None)
        sublime.set_timeout(sync, 250)

    def on_post_window_command(self, window, command_name, args):
        if command_name in ("toggle_status_bar", "toggle_minimap") and window.is_valid():
            settings = sublime.load_settings(WINDOW_SETTINGS)
            if command_name == "toggle_status_bar":
                settings.set("status_bar", window.is_status_bar_visible())
            else:
                settings.set("minimap", window.is_minimap_visible())
            sublime.save_settings(WINDOW_SETTINGS)
        # Image and HTML sheets have no View and don't fire on_pre_close.
        if command_name in ("close", "close_by_index", "close_all", "close_selected", "close_unmodified"):
            close_empty_folder_window(window)
        if command_name in (
            "toggle_full_screen",
            "toggle_distraction_free",
            "set_layout",
            "new_pane",
            "close_pane",
            "focus_group",
        ):
            sublime.set_timeout(sync, 100)


def plugin_loaded():
    global alive
    if sys.platform != "win32":
        return
    alive = True
    mark(False)
    sublime.load_settings(PREFS).add_on_change("mirage_frame", changed)
    for w in sublime.windows():
        apply_window_defaults(w)
        handle = w.hwnd()
        if handle and api.GetPropW(wt.HWND(handle), STARTING):
            # A user who switched themes or restored the native frame need not wait.
            delay = 3900 if requested() and w.num_groups() == 1 else 0
            sublime.set_timeout_async(lambda h=handle: recover_launcher(h), delay)
    sublime.set_timeout(observe)


def plugin_unloaded():
    global alive
    alive = False
    menu_cache.clear()
    if sys.platform == "win32":
        colors.close()
        sublime.load_settings(PREFS).clear_on_change("mirage_frame")
        restore()
