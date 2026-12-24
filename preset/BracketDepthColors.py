"""Persistent per-delimiter depth colors for Ayu Mirage in Sublime Text."""

import re

import sublime
import sublime_plugin

SYMBOLS = re.compile(r"[(){}\[\]]")
PARTNER = {")": "(", "]": "[", "}": "{"}
SCOPES = tuple("bracketdepth.level%d" % n for n in range(6))
FLAGS = sublime.DRAW_NO_OUTLINE | sublime.HIDE_ON_MINIMAP | sublime.NO_UNDO
SKIP = "comment, string, constant.character.escape"
active = False
pending = {}
rendered = {}


def clear(view):
    for scope in SCOPES:
        view.erase_regions(scope)
    rendered.pop(view.id(), None)


# Bound memory and selector calls on minified and generated files.
MAX_SIZE = 4 * 1024 * 1024
MAX_MARKS = 50000


def pairs(source, skip, cancelled):
    """Only properly nested pairs, depth counted per delimiter family."""
    stack = []
    depth = dict.fromkeys(PARTNER.values(), 0)
    marks = []
    for i, match in enumerate(SYMBOLS.finditer(source)):
        if i % 256 == 0 and cancelled():
            return None
        if i >= MAX_MARKS:
            return []
        pos = match.start()
        if skip(pos):
            continue
        ch = match.group()
        if ch in depth:
            stack.append((ch, len(marks)))
            depth[ch] += 1
            marks.append((pos, None))
        elif stack and stack[-1][0] == PARTNER[ch]:
            left, index = stack.pop()
            depth[left] -= 1
            level = depth[left] % len(SCOPES)
            marks[index] = (marks[index][0], level)
            marks.append((pos, level))
        elif stack:
            # A crossing pair such as ([)] must never count as two matches.
            stack.clear()
            depth = dict.fromkeys(depth, 0)
    return [(pos, level) for pos, level in marks if level is not None]


def version(view):
    settings = view.settings()
    return (view.change_count(), settings.get("syntax"), settings.get("color_scheme") or "")


def colorize(view, stamp):
    vid = view.id()
    if not active or not view.is_valid() or pending.get(vid) is not stamp:
        return
    pending.pop(vid, None)
    if view.is_loading():
        return
    state = version(view)
    if (
        view.element()
        or view.settings().get("is_widget")
        or not state[2].endswith("ayu-mirage.sublime-color-scheme")
        or not 0 < view.size() <= MAX_SIZE
    ):
        if vid in rendered:
            clear(view)
        return
    if rendered.get(vid) == state:
        return

    def stale():
        return not active or vid in pending or not view.is_valid() or state != version(view)

    source = view.substr(sublime.Region(0, view.size()))
    marks = pairs(source, lambda pos: view.match_selector(pos, SKIP), stale)
    if marks is None or stale():
        return
    buckets = [[] for scope in SCOPES]
    for pos, level in marks:
        buckets[level].append(sublime.Region(pos, pos + 1))

    def apply():
        if stale():
            return
        for scope, regions in zip(SCOPES, buckets):
            if regions:
                view.add_regions(scope, regions, scope, "", FLAGS)
            else:
                view.erase_regions(scope)
        rendered[vid] = state

    sublime.set_timeout(apply)


def schedule(view, delay=0):
    if not active or view.element():
        return
    stamp = pending[view.id()] = object()
    sublime.set_timeout_async(lambda: colorize(view, stamp), delay)


class BracketDepthColorsListener(sublime_plugin.EventListener):
    def on_load(self, view):
        schedule(view, 120)

    def on_clone(self, view):
        schedule(view, 100)

    def on_activated(self, view):
        schedule(view, 60)

    def on_post_text_command(self, view, command_name, args):
        if command_name in ("set_file_type", "set_syntax"):
            schedule(view, 100)

    def on_modified(self, view):
        schedule(view, 100 if view.size() < 120000 else 450)

    def on_reload(self, view):
        schedule(view, 100)

    def on_revert(self, view):
        schedule(view, 100)

    def on_post_save(self, view):
        schedule(view, 100)

    def on_close(self, view):
        pending.pop(view.id(), None)
        rendered.pop(view.id(), None)


def plugin_loaded():
    global active
    active = True
    prefs = sublime.load_settings("Preferences.sublime-settings")
    prefs.add_on_change("mirage_brackets", refresh_all)
    refresh_all()


def refresh_all():
    for win in sublime.windows():
        for view in win.views():
            schedule(view, 180)


def plugin_unloaded():
    global active
    active = False
    sublime.load_settings("Preferences.sublime-settings").clear_on_change("mirage_brackets")
    pending.clear()
    for win in sublime.windows():
        for view in win.views():
            clear(view)
