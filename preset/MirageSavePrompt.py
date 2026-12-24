"""Paint only the Ayu Mirage Save Changes client area. Native controls own all input."""

import sys
import threading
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
        ui.GetWindow,
        ui.GetDlgItem,
        gdi.CreateCompatibleDC,
        gdi.CreateDIBSection,
        gdi.SelectObject,
        gdi.CreateRoundRectRgn,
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


def rect(hwnd, origin):
    r = W.RECT()
    if not ui.GetWindowRect(hwnd, ref(r)):
        raise OSError("Missing control")
    return r.left - origin.x, r.top - origin.y, r.right - origin.x, r.bottom - origin.y


def high_contrast():
    info = (U * 4)(16)
    return not ui.SystemParametersInfoW(0x42, 16, ref(info), 0) or bool(info[1] & 1)


def rgb(value):
    return ((value & 255) << 16) | (value & 0xFF00) | (value >> 16)


def draw(layer, pos, size, dpi, body, icon, buttons):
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
                accent = default or focused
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
            layer, None, ref(pos), ref(size), dc, ref(W.POINT()), 0, ref(blend), 2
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
    return buf.value == "Save Changes?"


def controls(hwnd):
    found = {}
    child = P(ui.GetWindow(hwnd, 5))
    buf = C.create_unicode_buffer(64)
    while child:
        if ui.IsWindowVisible(child):
            key = ui.GetDlgCtrlID(child) & 0xFFFF
            ui.GetClassNameW(child, buf, len(buf))
            if key in found or buf.value != ("Button" if key in (6, 7, 2) else "Static"):
                raise ValueError("Unknown dialog layout")
            found[key] = child
        child = P(ui.GetWindow(child, 2))
    if set(found) != {6, 7, 2, 20, 65535}:
        raise ValueError("Not a standard save question")
    return found


class Painter(threading.Thread):
    def __init__(self, pid):
        super().__init__(daemon=True)
        self.pid = pid
        self.stop = threading.Event()
        self.pending = None
        self.current = None

    def pump(self, delay):
        ui.MsgWaitForMultipleObjects(0, None, 0, delay, 0x4FF)
        msg = W.MSG()
        while ui.PeekMessageW(ref(msg), None, 0, 0, 1):
            ui.DispatchMessageW(ref(msg))

    def run(self):
        ui.SetThreadDpiAwarenessContext(P(-4))

        @Event
        def shown(hook, event, hwnd, obj, child, thread, stamp):
            if obj or child or event == 0x8001 or hwnd == self.current:
                return
            if identify(P(hwnd), self.pid, False):
                self.pending = P(hwnd)

        # Out-of-process creation and show notifications limited to this Sublime process.
        hook = P(ui.SetWinEventHook(0x8000, 0x8002, None, shown, self.pid, 0, 0))
        if not hook:
            return
        try:
            while not self.stop.is_set():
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
        finally:
            ui.UnhookWinEvent(hook)

    def paint(self, hwnd):
        if high_contrast() or not identify(hwnd, self.pid, False):
            return
        # NOACTIVATE | LAYERED | TOOLWINDOW | TRANSPARENT, owned by this dialog.
        layer = P(
            ui.CreateWindowExW(0x080800A0, "STATIC", "", 0x80000000, 0, 0, 1, 1, hwnd, None, None, None)
        )
        if not layer:
            return
        try:
            # Cover the native white client while Windows creates its child controls.
            pos, rc = W.POINT(), W.RECT()
            if not ui.GetClientRect(hwnd, ref(rc)) or not ui.ClientToScreen(hwnd, ref(pos)):
                return
            if rc.right < 100 or rc.bottom < 50:
                return
            # Disable the native fade only on this prompt. Otherwise the white
            # content can animate in front of the painted client area.
            dwm.DwmSetWindowAttribute(hwnd, 3, ref(U(1)), 4)
            diameter = round(10 * ui.GetDpiForWindow(hwnd) / 96)
            region = P(
                gdi.CreateRoundRectRgn(0, -diameter, rc.right + 1, rc.bottom + 1, diameter, diameter)
            )
            if region and not ui.SetWindowRgn(layer, region, False):
                gdi.DeleteObject(region)
            draw(layer, pos, W.SIZE(rc.right, rc.bottom), ui.GetDpiForWindow(hwnd), None, None, [])
            if not ui.SetWindowPos(layer, None, 0, 0, 0, 0, 0x253):
                return
            for _ in range(75):
                if ui.IsWindowVisible(hwnd):
                    break
                if not ui.IsWindow(hwnd) or self.stop.is_set():
                    return
                self.pump(5)
            if not identify(hwnd, self.pid):
                return
            kids = controls(hwnd)
            labels = {i: label(kids[i]) for i in (65535, 6, 7, 2)}
            if not labels[65535].endswith("has been modified, save changes?"):
                return
            icon = message(kids[20], 0x171)
            if not icon:
                return
            for key, color in ((20, 1), (35, 0x30241F), (36, 0xDFE8EB), (34, 0x403329)):
                dwm.DwmSetWindowAttribute(hwnd, key, ref(U(color)), 4)
            previous = last_xy = None
            while not self.stop.is_set() and identify(hwnd, self.pid) and ui.IsWindow(layer):
                client, pos, mouse = W.RECT(), W.POINT(), W.POINT()
                if not ui.GetClientRect(hwnd, ref(client)) or not ui.ClientToScreen(hwnd, ref(pos)):
                    return
                size = W.SIZE(client.right, client.bottom)
                dpi = ui.GetDpiForWindow(hwnd)
                ui.GetCursorPos(ref(mouse))
                x, y = mouse.x - pos.x, mouse.y - pos.y
                buttons = []
                for i in (6, 7, 2):
                    btn = kids[i]
                    if not ui.IsWindowEnabled(btn):
                        return
                    box = rect(btn, pos)
                    l, t, r, b = box
                    buttons.append(
                        (
                            box,
                            labels[i],
                            message(btn, 0xF2),
                            l <= x < r and t <= y < b,
                            (ui.GetWindowLongW(btn, -16) & 15) == 1,
                        )
                    )
                state = (dpi, size.cx, size.cy, buttons)
                if state != previous:
                    draw(
                        layer,
                        pos,
                        size,
                        dpi,
                        (rect(kids[65535], pos), labels[65535]),
                        (rect(kids[20], pos), icon),
                        buttons,
                    )
                    # Restore owned-window ordering after the native dialog opens.
                    # Never raise an inactive editor above other applications.
                    if previous is None and ui.GetForegroundWindow() == hwnd.value:
                        ui.SetWindowPos(layer, None, 0, 0, 0, 0, 0x53)
                    previous = state
                elif (pos.x, pos.y) != last_xy:
                    ui.SetWindowPos(layer, None, pos.x, pos.y, 0, 0, 0x15)
                last_xy = (pos.x, pos.y)
                self.pump(16)
        finally:
            if ui.IsWindow(layer):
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
