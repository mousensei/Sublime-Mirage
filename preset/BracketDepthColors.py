"""Persistent per-delimiter depth colors for Ayu Mirage in Sublime Text."""

import re
from itertools import islice

import sublime
import sublime_plugin

DELIMITERS = "()[]{}"
SYMBOLS = re.compile("[" + re.escape(DELIMITERS) + "]")
PARTNER = {")": "(", "]": "[", "}": "{"}
SCOPES = tuple("bracketdepth.level%d" % n for n in range(6))
FLAGS = sublime.DRAW_NO_OUTLINE | sublime.HIDE_ON_MINIMAP | sublime.NO_UNDO
SKIP = "comment, string, constant.character.escape"
TAG = "mirage.comment.tag"
FOCUS = "mirage.pair"
UNMATCHED = "mirage.unmatched"
TAGS = re.compile(r"\b(?:TODO|FIXME|NOTE)\b", re.ASCII)
MAX_TAG_SIZE = 512 * 1024
MAX_TAGS = 2048
active = False
pending = {}
rendered = {}
focused = {}
suppressed = set()


def native_matching(view, enable):
    # Erasing the temporary override respects the user's actual preference.
    vid = view.id()
    settings = view.settings()
    if enable and vid in suppressed:
        suppressed.remove(vid)
        if settings.get("match_brackets") is False:
            settings.erase("match_brackets")
    elif not enable and settings.get("match_brackets"):
        settings.set("match_brackets", False)
        suppressed.add(vid)


def focus(view, refresh=False):
    vid = view.id()
    record = rendered.get(vid)
    target = None
    if record and record[1] and record[0][0] == view.change_count() and len(view.sel()) == 1:
        links = record[1]
        caret = view.sel()[0].b
        for point in (caret, caret - 1):
            if point in links:
                other = links[point]
                target = (point,) if other is None else tuple(sorted((point, other)))
                break
    previous = focused.get(vid)
    if not refresh and previous == target:
        return
    if previous:
        view.erase_regions(FOCUS if len(previous) == 2 else UNMATCHED)
        focused.pop(vid)
    if target:
        key = FOCUS if len(target) == 2 else UNMATCHED
        spans = [sublime.Region(pos, pos + 1) for pos in target]
        view.add_regions(key, spans, key, "", FLAGS | sublime.DRAW_SOLID_UNDERLINE)
        focused[vid] = target


def comment_tags(view, source):
    if len(source) > MAX_TAG_SIZE or not any(tag in source for tag in ("TODO", "FIXME", "NOTE")):
        return []
    return [sublime.Region(m.start(), m.end()) for m in islice(TAGS.finditer(source), MAX_TAGS)
            if view.match_selector(m.start(), "comment")]


def clear(view):
    for scope in SCOPES + (TAG, FOCUS, UNMATCHED):
        view.erase_regions(scope)
    rendered.pop(view.id(), None)
    focused.pop(view.id(), None)
    native_matching(view, True)


# Bound memory and selector calls on minified and generated files.
MAX_SIZE = 4 * 1024 * 1024
MAX_MARKS = 50000
MAX_LINE = 128 * 1024


def sparse_positions(source):
    # str.find skips long runs of ordinary text without a second regex scan.
    positions = []
    for ch in DELIMITERS:
        pos = source.find(ch)
        while pos >= 0:
            positions.append(pos)
            pos = source.find(ch, pos + 1)
    positions.sort()
    return positions


def pairs(source, skip, cancelled, links=None):
    """Only properly nested pairs, depth counted per delimiter family."""
    if cancelled():
        return None
    positions = (match.start() for match in SYMBOLS.finditer(source))
    if len(source) > MAX_MARKS:
        # Reject oversized input before making thousands of scope queries.
        count = sum(source.count(ch) for ch in DELIMITERS)
        if not count or count > MAX_MARKS:
            return []
        # At most one stored position per KiB of ASCII input on the sparse path.
        if count * 1024 < len(source):
            positions = sparse_positions(source)
    stack = []
    depth = dict.fromkeys(PARTNER.values(), 0)
    marks = []
    crossed = False
    for i, pos in enumerate(positions):
        if i % 256 == 255 and cancelled():
            return None
        if skip(pos):
            continue
        if links is not None:
            links[pos] = None
        ch = source[pos]
        if ch in depth:
            stack.append((ch, pos, len(marks)))
            depth[ch] += 1
            marks.append(None)
        elif stack and stack[-1][0] == PARTNER[ch]:
            left, start, index = stack.pop()
            if links is not None:
                links[start] = pos
                links[pos] = start
            depth[left] -= 1
            level = depth[left] % len(SCOPES)
            marks[index] = (start, level)
            marks.append((pos, level))
        elif stack:
            # A crossing pair such as ([)] must never count as two matches.
            stack.clear()
            crossed = True
            depth = dict.fromkeys(depth, 0)
    if stack or crossed:
        return [mark for mark in marks if mark is not None]
    return marks


def version(view):
    settings = view.settings()
    return (view.change_count(), settings.get("syntax"), settings.get("color_scheme") or "")


def scope_filter(view, size):
    # Bound the number of Region objects for very large, token-heavy files.
    if size > 512 * 1024:
        return lambda pos: view.match_selector(pos, SKIP)

    # pairs visits points in order. Fetch once, only after its cancellation
    # and candidate-limit checks, and walk the sorted, half-open regions.
    regions = None
    current = None

    def skip(pos):
        nonlocal regions, current
        if regions is None:
            regions = iter(view.find_by_selector(SKIP))
            current = next(regions, None)
        while current is not None and current.b <= pos:
            current = next(regions, None)
        return current is not None and current.a <= pos

    return skip


def colorize(view, stamp):
    vid = view.id()
    if not active or not view.is_valid() or pending.get(vid) is not stamp:
        return
    pending.pop(vid, None)
    if view.is_loading():
        return
    state = version(view)
    if vid in rendered and rendered[vid][0] == state:
        return
    if (
        view.element()
        or view.settings().get("is_widget")
        or not state[2].endswith("ayu-mirage.sublime-color-scheme")
        or not 0 < view.size() <= MAX_SIZE
        or any(view.line(p).size() >= MAX_LINE for p in range(MAX_LINE - 1, view.size(), MAX_LINE))
    ):
        if vid in rendered:
            clear(view)
        return

    def stale():
        return not active or vid in pending or not view.is_valid() or state != version(view)

    source = view.substr(sublime.Region(0, view.size()))
    links = {}
    marks = pairs(source, scope_filter(view, len(source)), stale, links)
    if marks is None or stale():
        return
    tags = comment_tags(view, source)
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
        if tags:
            view.add_regions(TAG, tags, TAG, "", FLAGS)
        else:
            view.erase_regions(TAG)
        native_matching(view, not links)
        rendered[vid] = (state, links)
        focus(view, refresh=True)

    sublime.set_timeout(apply)


def schedule(view, delay=0):
    if not active or view.element():
        return
    stamp = pending[view.id()] = object()
    sublime.set_timeout_async(lambda: colorize(view, stamp), delay)


class BracketDepthColorsListener(sublime_plugin.EventListener):
    def on_load(self, view):
        schedule(view)

    def on_clone(self, view):
        schedule(view)

    def on_activated(self, view):
        schedule(view)

    def on_post_text_command(self, view, command_name, args):
        if command_name in ("set_file_type", "set_syntax"):
            schedule(view, 100)

    def on_selection_modified(self, view):
        if view.id() in rendered:
            focus(view)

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
        focused.pop(view.id(), None)
        suppressed.discard(view.id())


def plugin_loaded():
    global active
    active = True
    prefs = sublime.load_settings("Preferences.sublime-settings")
    prefs.add_on_change("mirage_brackets", refresh_all)
    refresh_all()


def refresh_all():
    for win in sublime.windows():
        for view in win.views():
            schedule(view)


def plugin_unloaded():
    global active
    active = False
    sublime.load_settings("Preferences.sublime-settings").clear_on_change("mirage_brackets")
    pending.clear()
    for win in sublime.windows():
        for view in win.views():
            clear(view)
