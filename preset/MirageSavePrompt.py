"""Dark client surfaces for standard save and message dialogs. Native controls own all input."""

import sys
import threading
import time
import traceback
import sublime
import sublime_plugin

if sys.platform == "win32":
    import ctypes as C
    from ctypes import wintypes as W

    P, I, U, ref = C.c_void_p, C.c_int, W.DWORD, C.byref
    ui = C.WinDLL("user32", use_last_error=True)
    dwm = C.WinDLL("dwmapi")
    gdi = C.WinDLL("gdi32", use_last_error=True)
    Event = C.WINFUNCTYPE(None, P, U, P, I, I, U, U)
    for func in (
        ui.CreateWindowExW,
        ui.SetWinEventHook,
        ui.FindWindowExW,
        ui.GetWindow,
        ui.GetDlgItem,
        gdi.CreateCompatibleDC,
        gdi.CreateDIBSection,
        gdi.SelectObject,
        gdi.CreateSolidBrush,
        gdi.CreateFontW,
        gdi.GetStockObject,
    ):
        func.restype = P
    ui.SetWinEventHook.argtypes = [U, U, P, Event, U, U, U]

PREFS = "Preferences.sublime-settings"
worker = None


def pid_of(hwnd):
    pid = U()
    ui.GetWindowThreadProcessId(hwnd, ref(pid))
    return pid.value


def message(hwnd, msg, size=0, data=None):
    result = C.c_size_t()
    if not ui.SendMessageTimeoutW(hwnd, msg, size, data, 0x22, 60, ref(result)):
        raise OSError("Dialog unavailable")
    return result.value


def label(hwnd):
    buf = C.create_unicode_buffer(8192)
    n = message(hwnd, 13, len(buf), buf)  # WM_GETTEXT
    if not 0 < n < len(buf) - 1:
        raise ValueError("Unexpected label")
    return buf.value


def rect(hwnd, parent):
    r = W.RECT()
    if not ui.GetClientRect(hwnd, ref(r)):
        raise OSError("Missing control")
    # Use dialog coordinates throughout, even during a modal move loop.
    ui.MapWindowPoints(hwnd, parent, ref(r), 2)
    return r.left, r.top, r.right, r.bottom


def high_contrast():
    info = (U * 4)(16)
    return not ui.SystemParametersInfoW(0x42, 16, ref(info), 0) or bool(info[1] & 1)


def rgb(value):
    return ((value & 255) << 16) | (value & 0xFF00) | (value >> 16)


def draw(layer, size, dpi, body, icon, buttons):
    dc = P(gdi.CreateCompatibleDC(None))
    header = (I * 10)(40, size.cx, -size.cy, (32 << 16) | 1)
    ptr = P()
    bitmap = P(gdi.CreateDIBSection(dc, header, 0, ref(ptr), None, 0))
    objects = [bitmap]

    def keep(handle):
        if not handle:
            raise OSError("GDI resource unavailable")
        objects.append(P(handle))
        return objects[-1]

    def px(n):
        return round(n * dpi / 96)

    def fill(box, color, radius=0):
        brush = keep(gdi.CreateSolidBrush(rgb(color)))
        if radius:
            gdi.SelectObject(dc, brush)
            gdi.RoundRect(dc, *box, px(2 * radius), px(2 * radius))
        else:
            ui.FillRect(dc, ref(W.RECT(*box)), brush)

    def font(family):
        return keep(gdi.CreateFontW(-px(12), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, family))

    def text(value, box, color, flags):
        gdi.SetTextColor(dc, rgb(color))
        if not ui.DrawTextW(dc, value, -1, ref(W.RECT(*box)), flags):
            raise ValueError("Text rendering failed")

    try:
        if not bitmap or not gdi.SelectObject(dc, bitmap):
            raise OSError("Missing surface")
        gdi.SetBkMode(dc, 1)
        gdi.SelectObject(dc, P(gdi.GetStockObject(8)))  # NULL_PEN
        width, height = size.cx, size.cy
        if not buttons:
            fill((0, 0, width, height), 0x242937)
        else:
            footer = min(b[0][1] for b in buttons) - px(11)
            fill((0, 0, width, height), 0x242937)
            fill((0, footer, width, height), 0x1F2430)
            fill((0, footer, width, footer + 1), 0x343D50)
            if icon:
                (l, t, r, b), handle = icon
                if not ui.DrawIconEx(dc, l, t, P(handle), r - l, b - t, 0, None, 3):
                    raise OSError("Missing icon")
            gdi.SelectObject(dc, font("Segoe UI"))
            (l, t, r, b), value = body
            flags = 0x800 | 0x10  # DT_NOPREFIX | DT_WORDBREAK
            box = W.RECT(l, 0, width - px(13), 0)
            ui.DrawTextW(dc, value, -1, ref(box), flags | 0x400)
            if box.right > width - px(8) or not 0 < box.bottom <= footer - px(6):
                raise ValueError("Message does not fit")
            y = (footer - box.bottom) // 2
            text(value, (l, y, width - px(13), footer), 0xE6EAF2, flags)
            gdi.SelectObject(dc, font("Microsoft YaHei UI"))
            for box, value, state, hover, default in buttons:
                l, t, r, b = box
                down, focused = state & 4, state & 8
                # Windows briefly clears BS_DEFPUSHBUTTON as a button takes focus.
                accent = len(buttons) == 1 or default or focused or down
                edge = 0xFFCC66 if accent else 0x62718A if hover else 0x424D63
                face = (
                    (0xDEAB50 if down else 0xFFDB8F if hover else 0xFFCC66)
                    if accent
                    else (0x252B39 if down else 0x394357 if hover else 0x2C3343)
                )
                fill(box, edge, 5)
                fill((l + 1, t + 1, r - 1, b - 1), face, 4)
                text(value, box, 0x1F2430 if accent else 0xE2E8F2, 0x25)
        blend = (C.c_ubyte * 4)(0, 0, 255, 0)
        if not ui.UpdateLayeredWindow(
            layer, None, ref(W.POINT()), ref(size), dc, ref(W.POINT()), 0, ref(blend), 2
        ):
            raise OSError("Cannot display surface")
    finally:
        gdi.DeleteDC(dc)
        for handle in objects:
            if handle:
                gdi.DeleteObject(handle)


def identify(hwnd, pid, visible=True):
    if not hwnd or pid_of(hwnd) != pid or (visible and not ui.IsWindowVisible(hwnd)):
        return False
    buf = C.create_unicode_buffer(64)
    ui.GetClassNameW(hwnd, buf, len(buf))
    if buf.value != "#32770":
        return False
    ui.GetWindowTextW(hwnd, buf, len(buf))
    return buf.value in ("Save Changes?", "Sublime Text")


def controls(hwnd, layer):
    found = {}
    child = P(ui.GetWindow(hwnd, 5))
    buf = C.create_unicode_buffer(64)
    while child:
        # IsWindowVisible also checks the parent, which is hidden during creation.
        if child.value != layer.value and ui.GetWindowLongW(child, -16) & 0x10000000:
            key = ui.GetDlgCtrlID(child) & 0xFFFF
            ui.GetClassNameW(child, buf, len(buf))
            if key in found or buf.value != ("Button" if key in (1, 2, 6, 7) else "Static"):
                raise ValueError("Unknown dialog layout")
            found[key] = child
        child = P(ui.GetWindow(child, 2))
    ui.GetWindowTextW(hwnd, buf, len(buf))
    if buf.value == "Save Changes?" and set(found) == {6, 7, 2, 20, 65535}:
        return found, (6, 7, 2)
    # Windows can assign IDCANCEL to the sole OK button of a message box.
    if buf.value == "Sublime Text" and 65535 in found:
        ids = set(found) - {20, 65535}
        if ids in ({1}, {2}):
            return found, tuple(ids)
    raise ValueError("Unsupported dialog layout")


class Painter(threading.Thread):
    def __init__(self, pid):
        super().__init__(daemon=True)
        self.pid = pid
        self.stop = threading.Event()
        self.pending = None
        self.current = None
        self.spare = None
        self.retired = []

    def pump(self, delay):
        # MWMO_INPUTAVAILABLE also wakes for input seen by a nested Win32 call.
        ui.MsgWaitForMultipleObjectsEx(0, None, delay, 0x4FF, 4)
        msg = W.MSG()
        while ui.PeekMessageW(ref(msg), None, 0, 0, 1):
            ui.DispatchMessageW(ref(msg))

    def existing_prompt(self):
        # Package Control can show its restart message before User plugins load.
        # Inspect only visible dialogs in this editor, without touching other layouts.
        hwnd = P()
        while True:
            hwnd = P(ui.FindWindowExW(None, hwnd, "#32770", None))
            if not hwnd:
                return None
            if identify(hwnd, self.pid):
                try:
                    controls(hwnd, P())
                except ValueError:
                    continue
                return hwnd

    def run(self):
        ui.SetThreadDpiAwarenessContext(P(-4))

        @Event
        def shown(hook, event, hwnd, obj, child, thread, stamp):
            if obj or child or event not in (0x8000, 0x8002) or hwnd == self.current:
                return
            if identify(P(hwnd), self.pid, False):
                self.pending = P(hwnd)

        # Include HIDE to wake the message loop as soon as EndDialog starts.
        hook = P(ui.SetWinEventHook(0x8000, 0x8003, None, shown, self.pid, 0, 0))
        if not hook:
            return
        try:
            # Hook first so a dialog opening during discovery cannot be missed.
            self.pending = self.existing_prompt()
            while not self.stop.is_set():
                # A second dialog can arrive while the first one's messages drain.
                if not self.pending:
                    if not self.spare:
                        self.spare = self.new_layer()
                    self.pump(350)
                if self.pending:
                    hwnd, self.pending = self.pending, None
                    try:
                        self.current = hwnd.value
                        self.paint(hwnd)
                    except (ValueError, OSError):
                        pass  # Unsupported, closing or unresponsive: use native UI.
                    except Exception:
                        traceback.print_exc()
                    finally:
                        self.current = None
                else:
                    self.cleanup()
        finally:
            ui.UnhookWinEvent(hook)
            self.cleanup()
            if self.spare:
                ui.DestroyWindow(self.spare)

    def cleanup(self):
        while self.retired:
            layer = self.retired.pop()
            if ui.IsWindow(layer):
                ui.DestroyWindow(layer)

    @staticmethod
    def new_layer():
        # Sublime's plugin host rejects WS_EX_LAYERED at child creation.
        # Prepare one invisible surface while idle, then attach it before showing.
        # NOACTIVATE | LAYERED | TRANSPARENT | NOPARENTNOTIFY keeps input native.
        return P(
            ui.CreateWindowExW(0x08080024, "STATIC", "", 0x80000000, 0, 0, 1, 1, None, None, None, None)
        )

    def paint(self, hwnd):
        if high_contrast() or not identify(hwnd, self.pid, False):
            return
        # Set the caption colors and suppress native transitions before the first show.
        for key, color in ((3, 1), (20, 1), (35, 0x30241F), (36, 0xDFE8EB), (34, 0x403329)):
            dwm.DwmSetWindowAttribute(hwnd, key, ref(U(color)), 4)
        layer, self.spare = self.spare or self.new_layer(), None
        if not layer:
            return
        try:
            # As a WS_CHILD the surface moves with the dialog in the same frame.
            if not ui.SetWindowLongW(layer, -16, 0x40000000):
                return
            ui.SetParent(layer, hwnd)
            if not ui.IsChild(hwnd, layer):
                return
            # Cover the native white client while Windows creates its child controls.
            rc = W.RECT()
            if not ui.GetClientRect(hwnd, ref(rc)):
                return
            if rc.right < 100 or rc.bottom < 50:
                return
            draw(layer, W.SIZE(rc.right, rc.bottom), ui.GetDpiForWindow(hwnd), None, None, [])
            if not ui.SetWindowPos(layer, None, 0, 0, 0, 0, 0x253):
                return
            # Native message boxes create the body and buttons before showing.
            # Render as soon as that layout exists, without waiting for activation.
            deadline = time.monotonic() + 0.375
            while not ui.IsWindowVisible(hwnd):
                if self.stop.is_set() or not ui.IsWindow(hwnd) or time.monotonic() >= deadline:
                    return
                body = P(ui.GetDlgItem(hwnd, 65535))
                if body and ui.GetWindowLongW(body, -16) & 0x10000000:
                    break
                self.pump(3)
            if not identify(hwnd, self.pid, False):
                return
            # Keep the dark surface in place for one retry if the editor is
            # busy installing packages and the first WM_GETTEXT times out.
            for attempt in range(2):
                kids, actions = controls(hwnd, layer)
                try:
                    labels = {i: label(kids[i]) for i in (65535, *actions)}
                    break
                except OSError:
                    if attempt or self.stop.is_set() or not identify(hwnd, self.pid, False):
                        raise
            if 6 in actions and not labels[65535].endswith("has been modified, save changes?"):
                return
            icon = message(kids[20], 0x171) if 20 in kids else None
            if 20 in kids and not icon:
                return
            previous = layout = None
            primary = 2 if ui.GetSystemMetrics(23) else 1  # SM_SWAPBUTTON
            while not self.stop.is_set() and identify(hwnd, self.pid, previous is not None) and ui.IsWindow(layer):
                client, mouse = W.RECT(), W.POINT()
                if not ui.GetClientRect(hwnd, ref(client)):
                    return
                size = W.SIZE(client.right, client.bottom)
                dpi = ui.GetDpiForWindow(hwnd)
                # Do not remeasure each control at a different point in a drag.
                if layout != (dpi, size.cx, size.cy):
                    boxes = {i: rect(child, hwnd) for i, child in kids.items()}
                    layout = (dpi, size.cx, size.cy)
                ui.GetCursorPos(ref(mouse))
                ui.ScreenToClient(hwnd, ref(mouse))
                buttons = []
                for i in actions:
                    btn = kids[i]
                    if not ui.IsWindowEnabled(btn):
                        return
                    box = boxes[i]
                    l, t, r, b = box
                    hover = l <= mouse.x < r and t <= mouse.y < b
                    flags = message(btn, 0xF2) & 12  # BM_GETSTATE: pushed and focused
                    default = (ui.GetWindowLongW(btn, -16) & 15) == 1
                    # Focus may move before BM_SETSTATE. Skip the bright hover
                    # frame in between, leaving actual input to the native button.
                    if hover and ui.GetAsyncKeyState(primary) & 0x8000:
                        flags |= 4
                    buttons.append((box, labels[i], flags, hover, default))
                state = (layout, buttons)
                if state != previous:
                    draw(
                        layer,
                        size,
                        dpi,
                        (boxes[65535], labels[65535]),
                        (boxes[20], icon) if icon else None,
                        buttons,
                    )
                    # New native controls may have been created above the surface.
                    if previous is None:
                        ui.SetWindowPos(layer, None, 0, 0, 0, 0, 0x53)
                        while not ui.IsWindowVisible(hwnd):
                            if self.stop.is_set() or not ui.IsWindow(hwnd) or time.monotonic() >= deadline:
                                return
                            self.pump(5)
                    previous = state
                if not ui.IsWindowVisible(hwnd):
                    return
                self.pump(8)
        finally:
            if ui.IsWindow(layer):
                # DestroyWindow can block on the editor's EndDialog. Keep the
                # hidden child until the next idle turn so a new prompt wins.
                if self.current and not ui.IsWindowVisible(hwnd):
                    self.retired.append(layer)
                else:
                    ui.DestroyWindow(layer)


def sync():
    global worker
    prefs = sublime.load_settings(PREFS)
    active = prefs.get("theme") == "ayu-mirage.sublime-theme" and prefs.get("mirage_save_prompt", True)
    if not active and worker:
        worker.stop.set()
        worker = None
    if active and not worker:
        for w in sublime.windows():
            pid = pid_of(P(w.hwnd()))
            if pid:
                worker = Painter(pid)
                worker.start()
                break


class MiragePromptEvents(sublime_plugin.EventListener):
    def on_new_window(self, window):
        if sys.platform == "win32":
            sync()


def plugin_loaded():
    if sys.platform == "win32":
        sublime.load_settings(PREFS).add_on_change("mirage_save_prompt", sync)
        sync()


def plugin_unloaded():
    global worker
    if sys.platform == "win32":
        sublime.load_settings(PREFS).clear_on_change("mirage_save_prompt")
        if worker:
            worker.stop.set()
            worker = None
