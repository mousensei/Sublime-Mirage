"""Non-interactive, rounded insertion caret for Sublime Text on Windows."""

import ctypes as C
from ctypes import wintypes as W
import threading
import time
import traceback

import sublime
import sublime_plugin

MARK = "mirage_round_end_active"
HALF = 0.580
FADE = 0.200
P = C.c_void_p
I = C.c_int
U = W.DWORD
user = C.WinDLL("user32", use_last_error=True)
gdi = C.WinDLL("gdi32", use_last_error=True)


def bind(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.argtypes = list(args)
    fn.restype = result
    return fn


set_owner = bind(user, "SetWindowLongPtrW", P, P, I, P)
get_window = bind(user, "GetWindow", P, P, U)
visible = bind(user, "IsWindowVisible", I, P)
get_prop = bind(user, "GetPropW", P, P, W.LPCWSTR)


def above_editor(hwnd, owner):
    if not visible(hwnd) or get_window(hwnd, 4) != owner:
        return False
    entry = owner
    for _ in range(128):
        entry = get_window(entry, 3)  # GW_HWNDPREV
        if entry == hwnd:
            return True
        if not entry:
            break
    return False


foreground = bind(user, "GetForegroundWindow", P)
client_to_screen = bind(user, "ClientToScreen", I, P, P)
dpi = bind(user, "GetDpiForWindow", U, P)
set_dpi = bind(user, "SetThreadDpiAwarenessContext", P, P)
create = bind(user, "CreateWindowExW", P, U, W.LPCWSTR, W.LPCWSTR, U, I, I, I, I, P, P, P, P)
destroy = bind(user, "DestroyWindow", I, P)
show = bind(user, "SetWindowPos", I, P, P, I, I, I, I, U)
hide = bind(user, "ShowWindow", I, P, I)
layer = bind(user, "UpdateLayeredWindow", I, P, P, P, P, P, P, U, P, U)
peek = bind(user, "PeekMessageW", I, P, P, U, U, U)
dispatch = bind(user, "DispatchMessageW", C.c_ssize_t, P)
post = bind(user, "PostMessageW", I, P, U, W.WPARAM, W.LPARAM)
wait_messages = bind(user, "MsgWaitForMultipleObjectsEx", U, U, P, U, U, U)
create_dc = bind(gdi, "CreateCompatibleDC", P, P)
delete_dc = bind(gdi, "DeleteDC", I, P)
dib = bind(gdi, "CreateDIBSection", P, P, P, U, P, P, U)
select = bind(gdi, "SelectObject", P, P, P)
delete = bind(gdi, "DeleteObject", I, P)


def brightness(elapsed):
    # Start fully lit. Hold the endpoints and ease into both transitions.
    phase = elapsed % (2 * HALF)
    t = min(1.0, (HALF - phase % HALF) / FADE)
    level = round(255 * t * t * (3 - 2 * t))
    return level if phase < HALF else 255 - level


class Canvas:
    """A single click-through layer, reused across all blink frames."""

    def __init__(self):
        self.dc = create_dc(None)
        if not self.dc:
            raise C.WinError(C.get_last_error())
        self.bitmap = self.old = self.geometry = None

    def release(self):
        if self.bitmap:
            if self.old:
                select(self.dc, self.old)
            delete(self.bitmap)
            self.bitmap = self.old = self.geometry = None

    def close(self):
        self.release()
        delete_dc(self.dc)

    def prepare(self, points, width, height):
        left = min(x for x, y in points)
        top = min(y for x, y in points)
        local = tuple((x - left, y - top) for x, y in points)
        geometry = (local, width, height)
        if self.geometry == geometry:
            return left, top
        self.release()
        stride = max(x for x, y in local) + width
        rows = max(y for x, y in local) + height
        self.size = W.SIZE(stride, rows)
        info = (I * 10)(40, stride, -rows, (32 << 16) | 1)
        buf = P()
        self.bitmap = dib(self.dc, C.byref(info), 0, C.byref(buf), None, 0)
        if not self.bitmap:
            raise C.WinError(C.get_last_error())
        self.old = select(self.dc, self.bitmap)
        if not self.old:
            raise C.WinError(C.get_last_error())
        C.memset(buf, 0, stride * rows * 4)
        # Build a premultiplied BGRA caret once and stamp it at each active end.
        r = width / 2.0
        pixels = (C.c_uint32 * (width * height))()
        for row in range(height):
            dy = max(0, r - min(row + 0.5, height - row - 0.5))
            for col in range(width):
                distance = ((col + 0.5 - r) ** 2 + dy**2) ** 0.5
                alpha = max(0, min(255, round(255 * (r + 0.5 - distance))))
                pixels[row * width + col] = (
                    (alpha << 24)
                    | ((206 * alpha // 255) << 16)
                    | ((208 * alpha // 255) << 8)
                    | (214 * alpha // 255)
                )
        src = C.addressof(pixels)
        if stride == width:
            for _, y in local:
                C.memmove(buf.value + 4 * y * stride, src, 4 * width * height)
        else:
            for x, y in local:
                for i in range(height):
                    C.memmove(buf.value + 4 * ((y + i) * stride + x), src + 4 * i * width, 4 * width)
        self.geometry = geometry
        return left, top

    def draw(self, hwnd, x, y, opacity):
        dest = W.POINT(x, y)
        origin = W.POINT()
        blend = (C.c_ubyte * 4)(0, 0, opacity, 1)
        if not layer(
            hwnd, None, C.byref(dest), C.byref(self.size), self.dc, C.byref(origin), 0, C.byref(blend), 2
        ):
            raise C.WinError(C.get_last_error())


class Surface(threading.Thread):
    """Only the worker owns the native window. It never receives keyboard or mouse input."""

    def __init__(self):
        super().__init__(daemon=True)
        self.target = None
        self.ready = False
        self.done = False
        self.hwnd = None
        self.last = None
        self.confirmed = None

    def send(self, target):
        if target != self.target:
            if not target or not self.target or self.target[0] != target[0]:
                self.confirmed = None
            self.target = target
            self.wake()

    def wake(self):
        if self.hwnd:
            post(self.hwnd, 0, 0, 0)  # WM_NULL wakes the message pump.

    def wait(self, milliseconds):
        # An owned caret shares input processing with the editor. Sleeping on
        # a Python event stalls focus changes, including menu open and close.
        # QS_ALLINPUT and MWMO_INPUTAVAILABLE include pending sent messages.
        result = wait_messages(0, None, milliseconds, 0x04FF, 4)
        if result == 0xFFFFFFFF:
            raise C.WinError(C.get_last_error())
        return result

    def run(self):
        # Per-monitor aware, transparent to hits, non-activating tool window.
        set_dpi(-4)
        canvas = None
        try:
            self.hwnd = create(0x080800A0, "STATIC", "", 0x80000000, 0, 0, 1, 1, None, None, None, None)
            if not self.hwnd:
                raise C.WinError(C.get_last_error())
            canvas = Canvas()
            canvas.prepare(((0, 0),), 4, 36)
            canvas.draw(self.hwnd, 0, 0, 0)
            layout = None
            self.ready = True
            sublime.set_timeout(lambda: refresh_active(self))
            msg = W.MSG()
            recheck = 0.0
            while not self.done:
                while peek(C.byref(msg), None, 0, 0, 1):
                    dispatch(C.byref(msg))
                item = self.target
                wait = 100
                if item and foreground() == item[0]:
                    owner, anchors, height, started = item
                    if self.last is None and get_prop(owner, "SublimeMirage.Starting.v1"):
                        self.wait(12)
                        continue
                    # Make it an owned window. An independent popup can end up
                    # behind the foreground editor, even after SetWindowPos.
                    if get_window(self.hwnd, 4) != owner:
                        self.confirmed = None
                        set_owner(self.hwnd, -8, owner)  # GWLP_HWNDPARENT
                        if get_window(self.hwnd, 4) != owner:
                            raise RuntimeError("Cannot attach caret to editor")
                        self.last = None
                    scale = (dpi(owner) or 96) / 96.0
                    width = max(3, round(3 * scale))
                    h = max(width, round((height - 2) * scale))
                    key = (anchors, scale, height)
                    if layout != key:
                        points = tuple(
                            (round(x * scale - width / 2), round((y + height / 2) * scale - h / 2))
                            for x, y in anchors
                        )
                        origin = canvas.prepare(points, width, h)
                        layout = key
                        self.last = None
                    pt = W.POINT(*origin)
                    if not client_to_screen(owner, C.byref(pt)):
                        self.send(None)
                        continue
                    elapsed = time.monotonic() - started
                    frame = (pt.x, pt.y, width, h, brightness(elapsed))
                    if frame != self.last:
                        canvas.draw(self.hwnd, pt.x, pt.y, frame[-1])
                        self.last = frame
                    if self.confirmed != owner or time.monotonic() >= recheck:
                        if foreground() != owner or not self.target:
                            self.confirmed = None
                            continue
                        if not above_editor(self.hwnd, owner):
                            self.confirmed = None
                            if not show(self.hwnd, None, 0, 0, 0, 0, 0x53):
                                raise C.WinError(C.get_last_error())
                        if not above_editor(self.hwnd, owner):
                            raise RuntimeError("Caret obscured, restoring native cursor")
                        if self.confirmed != owner:
                            self.confirmed = owner
                            sublime.set_timeout(lambda: refresh_active(self))
                        recheck = time.monotonic() + 0.2
                    wait = 16 if elapsed % HALF >= HALF - FADE else 32
                elif self.last is not None:
                    self.confirmed = None
                    hide(self.hwnd, 0)
                    self.last = None
                self.wait(wait)
        except Exception:
            traceback.print_exc()
        finally:
            self.ready = False
            if canvas:
                canvas.close()
            if self.hwnd:
                destroy(self.hwnd)
                self.hwnd = None


worker = None
loaded = False
tracked = None
stamp = None
started = 0.0


def restore(view):
    if view and view.is_valid() and view.settings().get(MARK):
        view.settings().erase(MARK)
        view.settings().erase("block_caret")


def detach():
    global tracked, stamp
    if worker:
        worker.send(None)
    previous, tracked, stamp = tracked, None, None
    restore(previous)


def visible_ends(view, sel):
    # Sublime keeps selections sorted and non-overlapping. Skip off-screen
    # regions without fetching the whole selection for a large "Find All".
    region = view.visible_region()
    first, last = region.begin(), region.end()
    lo, hi = 0, len(sel)
    while lo < hi:
        mid = (lo + hi) // 2
        if sel[mid].end() < first:
            lo = mid + 1
        else:
            hi = mid
    for i in range(lo, len(sel)):
        item = sel[i]
        if item.begin() > last:
            break
        # b is the moving end even when the user selected right-to-left.
        if first <= item.b <= last:
            yield item.b


def caret_anchors(view, ends, line):
    vx, vy = view.viewport_position()
    width, height = view.viewport_extent()
    size = view.size()
    for p in ends:
        x, y = view.text_to_layout(p)
        if not (vx <= x < vx + width - 2 and vy - 0.5 <= y <= vy + height - line + 0.5):
            continue
        xw, yw = view.layout_to_window((x, y))
        gap = 0
        if p and not view.substr(p - 1).isspace() and x > 0 and x - vx < width - 5:
            following = view.substr(p) if p < size else ""
            if following in ("", "\n"):
                gap = 5 if x - vx < width - 10 else 0
            else:
                gap = 3 if following.isspace() else 1.25
        yield xw + gap, yw


def update(view, activity=False):
    global tracked, stamp, started, worker
    if not loaded or not view or not view.is_valid():
        detach()
        return
    w = view.window()
    if not w or w != sublime.active_window() or w.active_view() != view or view.element():
        if view == tracked:
            detach()
        return
    if tracked and view != tracked:
        detach()
    settings = view.settings()
    if not settings.get("mirage_round_end", True):
        if worker:
            stop_worker()
        return
    sel = view.sel()
    if (
        not sel
        or view.overwrite_status()
        or view.is_read_only()
        or settings.get("is_widget")
        or (settings.get("block_caret") and not settings.get(MARK))
        or view.style().get("block_caret", "").lower() != "#ced0d600"
    ):
        detach()
        return
    if not worker:
        worker = Surface()
        worker.start()
        watch(worker)
        return
    if not worker.ready:
        return
    tracked = view
    ends = tuple(visible_ends(view, sel))
    current = (view.id(), ends, view.change_count())
    if current != stamp or activity:
        stamp = current
        started = time.monotonic()
    line = view.line_height()
    anchors = tuple(caret_anchors(view, ends, line))
    if not anchors:
        worker.send(None)
        restore(view)
        return
    worker.send((w.hwnd(), anchors, line, started))
    if worker.confirmed != w.hwnd():
        restore(view)
    elif not settings.get(MARK):
        settings.set(MARK, True)
        settings.set("block_caret", True)


def watch(instance):
    if instance is not worker:
        return
    if not worker.ready:
        if not worker.is_alive():
            detach()
            return
    elif tracked:
        if tracked.is_valid() and tracked.window() and foreground() == tracked.window().hwnd():
            update(tracked)
        elif not tracked.is_valid():
            detach()
        else:
            restore(tracked)
    if instance is worker:
        sublime.set_timeout(lambda: watch(instance), 45 if instance.target else 180)


class MirageRoundEndListener(sublime_plugin.EventListener):
    def on_selection_modified(self, view):
        update(view, True)

    def on_modified(self, view):
        update(view, True)

    def on_activated(self, view):
        update(view, True)

    def on_deactivated(self, view):
        if view == tracked:
            detach()

    def on_pre_close(self, view):
        if view == tracked:
            detach()

    def on_post_text_command(self, view, command, args):
        if command == "toggle_overwrite":
            update(view, True)


def plugin_loaded():
    global loaded
    loaded = True
    for w in sublime.windows():
        for v in w.views():
            restore(v)
    sublime.load_settings("Preferences.sublime-settings").add_on_change("mirage_round_end", refresh)
    refresh()


def refresh():
    if loaded:
        window = sublime.active_window()
        update(window.active_view() if window else None)


def refresh_active(instance):
    if instance is worker and instance.ready:
        refresh()


def plugin_unloaded():
    global loaded
    loaded = False
    sublime.load_settings("Preferences.sublime-settings").clear_on_change("mirage_round_end")
    stop_worker()


def stop_worker():
    global worker
    detach()
    if worker:
        worker.done = True
        worker.wake()
        worker.join(0.4)
        worker = None
