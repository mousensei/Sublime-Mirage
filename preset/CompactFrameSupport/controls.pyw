"""A small owned accessory for the editor's tab row. No global input handling."""

import ctypes as c
from functools import lru_cache
import os
import re
import sys
import time
from ctypes import wintypes as t

u = c.WinDLL("user32", use_last_error=True)
u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
import tkinter as tk

target = int(sys.argv[1])
host = int(sys.argv[2])
owner = t.HWND(target)
STARTING = "SublimeMirage.Starting.v1"
FRAME_READY = "SublimeMirage.FrameReady.v1"
pid = t.DWORD()
u.GetWindowThreadProcessId(owner, c.byref(pid))
if pid.value != host or not u.IsWindow(owner):
    sys.exit()
h = os.getppid()
k = c.WinDLL("kernel32")
k.OpenProcess.restype = t.HANDLE
parent = t.HANDLE(k.OpenProcess(0x100000, False, h))
was_editor = u.GetForegroundWindow() == target
root = tk.Tk()
root.withdraw()
root.overrideredirect(True)
root.title("Sublime Text · Window controls")
bg = "#1f2430"
clear = "#010203"
root.configure(bg=bg)
root.attributes("-alpha", 0.004)
bar = root
root.update_idletasks()
u.GetParent.restype = t.HWND
u.MonitorFromWindow.restype = t.HANDLE
hw = t.HWND(u.GetParent(t.HWND(root.winfo_id())))
u.SetWindowLongPtrW.argtypes = [t.HWND, c.c_int, c.c_ssize_t]
u.SetWindowLongPtrW.restype = c.c_ssize_t
u.SetWindowLongPtrW(hw, -8, target)
u.SetWindowLongPtrW(hw, -20, (u.GetWindowLongW(hw, -20) | 0x08000080) & ~0x40000)
# Tk can activate its native wrapper before WS_EX_NOACTIVATE takes effect.
if was_editor and u.GetForegroundWindow() == hw.value:
    u.SetForegroundWindow(owner)
units = []
drag_zones = []
next_check = 0.0
pad = 0
width = 0
scale = 1.0
hot = -1
shown = False
last = None
start = None
zoom = False
# The two near-identical colours in the theme mark the single top seam of
# the tab strip. Query only the seam of this editor's client area; never
# sample any text or use a global mouse hook.
g = c.WinDLL("gdi32")
u.GetDC.argtypes = [t.HWND]
u.GetDC.restype = t.HDC
u.ReleaseDC.argtypes = [t.HWND, t.HDC]
g.CreateCompatibleDC.argtypes = [t.HDC]
g.CreateCompatibleDC.restype = t.HDC
g.CreateDIBSection.argtypes = [t.HDC, c.c_void_p, t.UINT, c.POINTER(c.c_void_p), t.HANDLE, t.DWORD]
g.CreateDIBSection.restype = t.HANDLE
g.SelectObject.argtypes = [t.HDC, t.HANDLE]
g.SelectObject.restype = t.HANDLE
g.BitBlt.argtypes = [t.HDC, c.c_int, c.c_int, c.c_int, c.c_int, t.HDC, c.c_int, c.c_int, t.DWORD]
g.DeleteObject.argtypes = [t.HANDLE]
g.DeleteDC.argtypes = [t.HDC]


def drag_ranges(row, width, scale):
    # Normalize the unused alpha byte so a match can only start at a pixel boundary.
    row[3::4] = bytes(width)
    zones = []
    for match in re.finditer(rb"(?:\x32\x26\x20\x00)+", row):
        a, b = match.start() // 4, match.end() // 4
        # Exclude the native tab arrows, tab list, split handles and window buttons.
        lo = max(a + round(2 * scale), round(112 * scale))
        hi = b - round((112 if b == width else 132) * scale)
        if hi - lo >= round(6 * scale):
            zones.append((lo, hi))
    return zones


def gaps():
    if width < 230 * scale:
        return []
    dc = u.GetDC(owner)
    if not dc:
        return []
    tmp = g.CreateCompatibleDC(dc)
    header = (c.c_uint32 * 10)(40, width, 1, (32 << 16) | 1, 0, 0, 0, 0, 0, 0)
    data = c.c_void_p()
    dib = g.CreateDIBSection(dc, header, 0, c.byref(data), None, 0)
    prev = None
    try:
        if not dib or not tmp or not data.value:
            return []
        prev = g.SelectObject(tmp, dib)
        if not g.BitBlt(tmp, 0, 0, width, 1, dc, 0, 0, 0x00CC0020):
            return []
        g.GdiFlush()
        row = bytearray((c.c_ubyte * (4 * width)).from_address(data.value))
        return drag_ranges(row, width, scale)
    finally:
        if prev:
            g.SelectObject(tmp, prev)
        if dib:
            g.DeleteObject(dib)
        if tmp:
            g.DeleteDC(tmp)
        u.ReleaseDC(owner, dc)


def notify(action):
    if sys.stdout:
        print(action, flush=True)


def system(command):
    u.PostMessageW(owner, 0x0112, command, 0)


# The theme paints all idle icons in the same frame as the tabs. This
# nearly invisible region receives input only, never paints the glyphs.
def paint():
    region = g.CreateRectRgn(0, 0, 0, 0)
    for a, b in units[1:] + drag_zones:
        box = g.CreateRectRgn(a, pad + px(2), min(width, b), pad + px(36))
        g.CombineRgn(region, region, box, 2)
        g.DeleteObject(box)
    if not u.SetWindowRgn(hw, region, True):
        g.DeleteObject(region)
    show_highlight()


def valid_frame():
    rc = t.RECT()
    p = t.POINT()
    if not last or not u.GetClientRect(owner, c.byref(rc)) or not u.ClientToScreen(owner, c.byref(p)):
        return False
    return rc.right == width and last[0] == p.x + rc.right and last[1] == p.y


def hide_highlight():
    global highlight_state
    # Windows can re-show owned popups on restore even if our cache is empty.
    if highlight_state or u.IsWindowVisible(hover_hw):
        u.ShowWindow(hover_hw, 0)
    highlight_state = None


def show_highlight(frame_checked=False):
    global highlight_state
    idx = hot if hot in (1, 2, 3, 4) else (3 if zoom else 0)
    if not idx or not shown or sizing or moving or (not frame_checked and not valid_frame()):
        hide_highlight()
        return
    a, b = units[idx]
    side = px(32)
    x = last[0] - width + (a + b - side) // 2
    y = last[1] + px(19) - side // 2
    key = (x, y, side, idx, zoom, hot)
    if highlight_state == key and u.IsWindowVisible(hover_hw):
        return
    hover_canvas.delete("all")
    hover_canvas.configure(bg=bg)
    if idx == hot:
        rounded(
            hover_canvas,
            px(1),
            px(1),
            side - px(1),
            side - px(1),
            px(5),
            "#c42b1c" if idx == 4 else "#313a4c",
        )
    color = ("#ffffff" if idx == 4 else "#ffcc66") if idx == hot else "#c2cad9"
    center = side // 2
    stroke = max(1, px(1.3))

    def line(x1, y1, x2, y2):
        hover_canvas.create_line(
            center + px(x1), center + px(y1), center + px(x2), center + px(y2), fill=color, width=stroke
        )

    if idx == 1:
        for dy in (-4.6, 0, 4.6):
            line(-6.5, dy, 6.5, dy)
    elif idx == 2:
        line(-6.5, 0, 6.5, 0)
    elif idx == 3:
        if zoom:
            line(-2, -3, -2, -6)
            line(-2, -6, 6, -6)
            line(6, -6, 6, 2)
            line(6, 2, 3, 2)
            r = px(4)
            a = center - px(1)
            b = center + px(1)
        else:
            a = b = center
            r = px(5.5)
        hover_canvas.create_rectangle(a - r, b - r, a + r, b + r, outline=color, width=stroke)
    else:
        line(-5.5, -5.5, 5.5, 5.5)
        line(5.5, -5.5, -5.5, 5.5)
    hover_canvas.update_idletasks()
    place(hover, hover_hw, x, y, side, side)
    u.SetWindowLongPtrW(hover_hw, -20, u.GetWindowLongW(hover_hw, -20) | 0x080800A0)
    highlight_state = key


def hit(x):
    return next((i for i, (a, b) in enumerate(units) if a <= x < b), 0)


def motion(ev):
    global hot
    n = hit(ev.x) if ev.type != tk.EventType.Leave else -1
    if hot != n:
        hot = n
        show_highlight()


moving = None


def press(ev):
    global start, moving
    moving = None
    if ev.y < pad or sizing or not valid_frame():
        start = None
        return
    start = hit(ev.x)
    if stack:
        dismiss(True)
        if start == 1:
            start = None
            return
    if start == 1:
        # Open on press like a native menu. A release must not toggle it again.
        start = None
        request_menu()
        return
    if start != 0:
        return
    if not any(a <= ev.x < b for a, b in gaps()):
        start = None
        return
    bounds = t.RECT()
    u.GetWindowRect(owner, c.byref(bounds))
    moving = (ev.x_root, ev.y_root, bounds.left, bounds.top, bool(u.IsZoomed(owner)))


def move_window(ev):
    global moving
    if not moving:
        return
    x, y, x0, y0, was_max = moving
    dx, dy = ev.x_root - x, ev.y_root - y
    if max(abs(dx), abs(dy)) < max(2, round(2 * scale)):
        return
    if was_max:
        frac = (x - x0) / max(1, width)
        u.ShowWindow(owner, 9)
        bounds = t.RECT()
        u.GetWindowRect(owner, c.byref(bounds))
        x0 = x - round((bounds.right - bounds.left) * frac)
        y0 = y - round(23 * scale)
        moving = (x, y, x0, y0, False)
    u.SetWindowPos(owner, 0, x0 + dx, y0 + dy, 0, 0, 0x0015)
    if shown and last:
        left = x0 + dx + last[3]
        top = y0 + dy + last[3]
        u.SetWindowPos(hw, 0, left, top - pad, 0, 0, 0x0015)
        if grip_state:
            place_edges(left, top, width, grip_state[3])


def toggle_zoom(ev):
    global moving, start
    if ev.y < pad or sizing or not valid_frame():
        return
    if hit(ev.x) == 0:
        moving = start = None
        action(3)
    else:
        press(ev)


# Local popup surfaces only. No global input hooks or mouse grabs.
import json
import queue
import threading
from tkinter import font as tkfont

answers = queue.SimpleQueue()


def receive():
    if sys.stdin:
        for line in sys.stdin:
            answers.put(json.loads(line))
            # Wake Tk immediately, independent of the foreground/geometry timer.
            try:
                root.event_generate("<<MirageMenu>>", when="tail")
            except (tk.TclError, RuntimeError):
                return  # The helper window has closed.


pending = 0
stack = []
hover_timer = None
panel = "#1c212c"
rule = "#374050"
accent = "#ffcc66"


def px(n):
    return round(n * scale)


def cancel_hover():
    global hover_timer
    if hover_timer:
        root.after_cancel(hover_timer)
        hover_timer = None


def trim(depth):
    cancel_hover()
    while len(stack) > depth:
        stack.pop().close()


def dismiss(focus=False):
    global hot
    was_active = any(u.GetForegroundWindow() == m.handle.value for m in stack)
    trim(0)
    # Hiding an owned popup normally reactivates the editor automatically.
    if focus and was_active and u.GetForegroundWindow() != target:
        u.SetForegroundWindow(owner)
    hot = -1
    # Only the hover visual changed. The tab strip hit region is still valid.
    show_highlight()


def workarea():
    box = (c.c_long * 10)()
    box[0] = 40
    handle = t.HANDLE(u.MonitorFromWindow(owner, 2))
    if u.GetMonitorInfoW(handle, c.byref(box)):
        return box[5:9]
    return None


def rounded(cv, x, y, r, b, k, fill):
    return cv.create_polygon(
        x + k,
        y,
        r - k,
        y,
        r,
        y,
        r,
        y + k,
        r,
        b - k,
        r,
        b,
        r - k,
        b,
        x + k,
        b,
        x,
        b,
        x,
        b - k,
        x,
        y + k,
        x,
        y,
        fill=fill,
        smooth=True,
        splinesteps=12,
        outline="",
    )


def label(text):
    return text.replace("(&", "(").replace("&&", "&")


def fit_label(text, measure, limit):
    if measure(text) <= limit:
        return text
    # Keep the drive prefix and as much of the filename as fits.
    prefix = text[:3] + "…"
    lo, hi = 4, max(4, len(text) - 2)
    while lo < hi:
        mid = (lo + hi) // 2
        if measure(prefix + text[mid:]) > limit:
            lo = mid + 1
        else:
            hi = mid
    return prefix + text[lo:]


@lru_cache(maxsize=4)
def menu_font(size):
    font = tkfont.Font(family="Microsoft YaHei UI", size=-size)
    return font, lru_cache(maxsize=512)(font.measure)


class MenuSurface:
    """Reuse a native window without retaining command targets."""

    def __init__(self, depth):
        self.menu = None
        self.rendered = None
        top = self.top = tk.Toplevel(root)
        top.withdraw()
        top.overrideredirect(True)
        top.configure(bg=panel)
        cv = self.cv = tk.Canvas(top, bg=panel, highlightthickness=0, bd=0)
        cv.pack(fill="both", expand=True)
        top.update_idletasks()
        h = self.handle = t.HWND(u.GetParent(t.HWND(top.winfo_id())))
        u.SetWindowLongPtrW(h, -8, surfaces[0].handle.value if depth else target)
        u.SetWindowLongPtrW(h, -20, u.GetWindowLongW(h, -20) | 0x80 | (0x08000000 if depth else 0))
        cv.bind("<Motion>", lambda ev: self.menu and self.menu.hover(ev))
        cv.bind("<ButtonRelease-1>", lambda ev: self.menu and self.menu.click(ev))
        cv.bind("<MouseWheel>", lambda ev: self.menu and self.menu.wheel(ev))
        top.bind("<KeyPress>", key_event)
        # Suppress the native top-level window transition before the first frame.
        try:
            dwm = c.WinDLL("dwmapi")
            dwm.DwmSetWindowAttribute(h, 3, c.byref(t.DWORD(1)), 4)
            dwm.DwmSetWindowAttribute(h, 33, c.byref(t.DWORD(3)), 4)
            dwm.DwmSetWindowAttribute(h, 34, c.byref(t.DWORD(0x504037)), 4)
        except OSError:
            pass
        top.protocol("WM_DELETE_WINDOW", lambda: dismiss(True))
        if depth:
            cv.bind("<Enter>", lambda ev: self.menu and self.menu.enter_child())
        else:
            top.bind("<FocusOut>", self.focus_out)

    def focus_out(self, event):
        if self.menu:
            # Wait for the new foreground owner, not for the next polling tick.
            root.after_idle(watch_menu, self.menu, False)


surfaces = {}


def menu_surface(depth):
    if depth not in surfaces:
        surface = MenuSurface(depth)
        if depth >= 2:
            return surface
        surfaces[depth] = surface
    return surfaces[depth]


def warm_menus():
    if shown and not stack:
        _, measure = menu_font(px(14))
        measure("文件")
        menu_surface(0)
        menu_surface(1)


class Menu:
    def __init__(self, items, x, y):
        self.depth = len(stack)
        self.parent_idx = stack[-1].idx if stack else None
        self.items = items
        self.idx = None
        self.offset = 0
        self.base = px(6)
        self.font, self.measure = menu_font(px(14))
        l, t0, r, b = workarea() or (0, 0, root.winfo_screenwidth(), root.winfo_screenheight())
        self.labels = {}
        self.positions = []
        used = 0
        widest = px(106)
        for item in items:
            dy = px(30 if item else 9)
            self.positions.append((used, used + dy))
            if item and widest < px(416):
                parts = label(item[0]).split("\t")
                widest = max(
                    widest, sum(self.measure(part) for part in parts) + px(40) * (len(parts) - 1)
                )
            used += dy
        self.w = min(widest + px(64), px(480), r - l - px(10))
        self.h = min(used + 2 * self.base, b - t0 - px(12))
        self.limit = used + 2 * self.base - self.h
        if stack and x + self.w > r - px(4):
            x = stack[-1].x - self.w + px(2)
        self.x = max(l + px(4), min(x, r - self.w - px(4)))
        self.y = max(t0 + px(4), min(y, b - self.h - px(4)))
        surface = self.surface = menu_surface(self.depth)
        top = self.top = surface.top
        cv = self.cv = surface.cv
        h = self.handle = surface.handle
        surface.menu = self
        top.geometry("%dx%d+%d+%d" % (self.w, self.h, max(0, self.x), max(0, self.y)))
        stack.append(self)
        # Only the appearance can be reused. Actions and submenus are fresh.
        rows = tuple((r[0], isinstance(r[1], list), r[2]) if r else None for r in items)
        signature = (scale, self.w, self.h, rows)
        if surface.rendered != signature:
            self.draw()
            surface.rendered = signature
        top.deiconify()
        top.update_idletasks()
        u.SetWindowPos(h, 0, self.x, self.y, self.w, self.h, 0x0050)
        if self.depth == 0:
            u.SetForegroundWindow(h)
            cv.focus_set()

    def close(self):
        self.surface.menu = None
        if self.depth not in surfaces:
            self.top.destroy()
            return
        self.top.withdraw()
        if self.offset:
            self.surface.rendered = None
        elif self.idx is not None:
            previous, self.idx = self.idx, None
            self.highlight(previous)

    def draw(self):
        cv = self.cv
        cv.delete("all")
        for i, (a, b) in enumerate(self.positions):
            a += self.base - self.offset
            b += self.base - self.offset
            if b <= 0 or a >= self.h:
                continue
            mid = (a + b) // 2
            row = self.items[i]
            if not row:
                cv.create_line(px(12), mid, self.w - px(12), mid, fill=rule)
                continue
            text, value, checked = row
            if i not in self.labels:
                text, _, hint = label(text).partition("\t")
                self.labels[i] = (fit_label(text, self.measure, self.w - px(60)), hint)
            text, hint = self.labels[i]
            if hint:
                cv.create_text(
                    self.w - px(17), mid, text=hint, font=self.font, fill="#98a6bd", anchor="e"
                )
            cv.create_text(px(25), mid, text=text, font=self.font, fill="#cccac2", anchor="w", tags="text%d" % i)
            if checked:
                cv.create_line(
                    px(9), mid, px(12), mid + px(3), px(18), mid - px(4), width=px(1), fill=accent
                )
            if isinstance(value, list):
                x = self.w - px(18)
                cv.create_line(
                    x - px(2),
                    mid - px(4),
                    x + px(2),
                    mid,
                    x - px(2),
                    mid + px(4),
                    width=px(1),
                    fill="#8995ac",
                    tags="arrow%d" % i,
                )
        if self.limit:
            height = self.h * self.h // (self.h + self.limit)
            y = self.offset * (self.h - height) // self.limit
            cv.create_rectangle(self.w - px(4), y, self.w - px(2), y + height, fill="#65738b", outline="")
        cv.create_rectangle(0, 0, self.w - 1, self.h - 1, outline=rule)
        self.highlight(None)

    def highlight(self, previous):
        cv = self.cv
        cv.delete("selection")
        if previous is not None:
            cv.itemconfigure("text%d" % previous, fill="#cccac2")
            cv.itemconfigure("arrow%d" % previous, fill="#8995ac")
        if self.idx is None:
            return
        a, b = self.positions[self.idx]
        y = self.base - self.offset
        bg_id = rounded(cv, px(5), a + y + px(1), self.w - px(5), b + y - px(1), px(5), "#313a4c")
        cv.addtag_withtag("selection", bg_id)
        cv.tag_lower(bg_id)
        cv.itemconfigure("text%d" % self.idx, fill=accent)
        cv.itemconfigure("arrow%d" % self.idx, fill=accent)

    def at(self, ev):
        y = ev.y + self.offset - self.base
        return next((i for i, (a, b) in enumerate(self.positions) if a <= y < b and self.items[i]), None)

    def select(self, i):
        cancel_hover()
        previous, offset = self.idx, self.offset
        self.idx = i
        if i is not None:
            a, b = self.positions[i]
            self.offset = max(0, min(self.limit, min(a, max(self.offset, b + 2 * self.base - self.h))))
        if offset != self.offset:
            self.draw()
        elif previous != i:
            self.highlight(previous)

    def enter_child(self):
        # Crossing an adjacent row diagonally can leave a switch pending.
        stack[self.depth - 1].select(self.parent_idx)

    def hover(self, ev):
        global hover_timer
        i = self.at(ev)
        if i is None:
            return
        if self.idx == i:
            if len(stack) > self.depth + 1 and stack[self.depth + 1].items is self.items[i][1]:
                cancel_hover()
            return
        self.select(i)
        if isinstance(self.items[i][1], list) or len(stack) > self.depth + 1:
            hover_timer = root.after(32, lambda: self.enter(False))

    def click(self, ev):
        i = self.at(ev)
        if i is not None and 0 <= ev.x < self.w:
            self.select(i)
            self.enter(True)

    def enter(self, execute, keyboard=False):
        if self not in stack or self.idx is None:
            return
        value = self.items[self.idx][1]
        if len(stack) > self.depth + 1 and stack[self.depth + 1].items is value:
            cancel_hover()
            if keyboard:
                stack[self.depth + 1].step(1)
            return
        trim(self.depth + 1)
        if isinstance(value, list):
            child = Menu(
                value, self.x + self.w - px(2), self.y + self.positions[self.idx][0] - self.offset
            )
            if keyboard:
                child.step(1)
        elif execute:
            dismiss(True)
            notify("choose %d %d" % (menu_token, value))

    def wheel(self, ev):
        if not self.limit:
            return
        trim(self.depth + 1)
        self.offset = max(0, min(self.limit, self.offset + px(90) * (-1 if ev.delta > 0 else 1)))
        self.idx = None
        self.draw()

    def step(self, direction):
        i = self.idx if self.idx is not None else (-1 if direction > 0 else 0)
        for _ in self.items:
            i = (i + direction) % len(self.items)
            if self.items[i]:
                self.select(i)
                return


def key_event(ev):
    if not stack:
        return
    m = stack[-1]
    key = ev.keysym
    if key == "Escape":
        dismiss(True)
    elif key == "Left" and m.depth:
        trim(m.depth)
    elif key in ("Up", "Down"):
        m.step(1 if key == "Down" else -1)
    elif key in ("Right", "Return", "KP_Enter", "space"):
        m.enter(key != "Right", True)
    elif len(key) == 1:
        for i, row in enumerate(m.items):
            if row and "(&" + key.upper() + ")" in row[0]:
                m.select(i)
                m.enter(True, True)
                break
    return "break"


def request_menu():
    global pending
    if time.monotonic() < pending:
        return
    pending = time.monotonic() + 3
    notify("menu")


def popup():
    global pending, menu_token
    try:
        menu_token, location, data = answers.get_nowait()
    except queue.Empty:
        return
    pending = False
    if not shown or not data or u.IsIconic(owner):
        return
    if stack:
        dismiss()
    if location is None:
        pos = t.POINT(units[1][0], pad + px(38))
        u.ClientToScreen(hw, c.byref(pos))
    elif isinstance(location, dict):
        rect = t.RECT()
        u.GetClientRect(owner, c.byref(rect))
        rx, ry = location["tab"]
        x = round(rx * rect.right)
        y = round(ry * rect.bottom)
        # Keep the first menu row off the clicked tab, including the close icon.
        pos = t.POINT(x, px(38) if y <= px(39) else y + px(3))
        u.ClientToScreen(owner, c.byref(pos))
    else:
        pos = t.POINT(px(location[0]), px(location[1]))
        u.ClientToScreen(owner, c.byref(pos))
    menu = Menu(data, pos.x, pos.y)
    root.after(40, lambda: watch_menu(menu))


def watch_menu(menu, repeat=True):
    if not stack or stack[0] is not menu:
        return
    active = u.GetForegroundWindow()
    if (active and not any(active == m.handle.value for m in stack)) or u.IsIconic(owner):
        dismiss()
    elif repeat:
        root.after(45, lambda: watch_menu(menu))


def action(n):
    global hot
    if n == 2:
        hot = -1
        hide_highlight()
        system(0xF020)
    elif n == 3:
        system(0xF120 if u.IsZoomed(owner) else 0xF030)
    elif n == 4:
        system(0xF060)


def release(ev):
    global start, moving
    if moving:
        move_window(ev)
        moving = start = None
        u.SetForegroundWindow(owner)
        return
    n = start
    start = None
    if sizing or not valid_frame() or hit(ev.x) != n or not pad <= ev.y < pad + 36 * scale:
        return
    action(n)


# This top fill is purely visual. Windows still owns the entire resize border.
def accessory(name, transparent=False):
    win = tk.Toplevel(root)
    win.withdraw()
    win.overrideredirect(True)
    win.title(name)
    win.configure(bg=clear if transparent else bg)
    if transparent:
        win.attributes("-transparentcolor", clear)
    else:
        win.attributes("-alpha", 0.006)
    win.geometry("1x1+0+0")
    win.update_idletasks()
    handle = t.HWND(u.GetParent(t.HWND(win.winfo_id())))
    u.SetWindowLongPtrW(handle, -8, target)
    flags = 0x08080080 | (0x20 if transparent else 0)
    u.SetWindowLongPtrW(handle, -20, (u.GetWindowLongW(handle, -20) | flags) & ~0x40000)
    return win, handle


# Atomically present the narrow top border. Never stretch a visible
# Tk canvas: a newly exposed Windows backing store can contain white.
u.CreateWindowExW.argtypes = [
    t.DWORD,
    t.LPCWSTR,
    t.LPCWSTR,
    t.DWORD,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    t.HWND,
    t.HMENU,
    t.HINSTANCE,
    c.c_void_p,
]
u.CreateWindowExW.restype = t.HWND
cap_hw = t.HWND(
    u.CreateWindowExW(0x080800A0, "STATIC", "", 0x80000000, 0, 0, 1, 1, owner, None, None, None)
)
u.UpdateLayeredWindow.argtypes = [
    t.HWND,
    t.HDC,
    c.POINTER(t.POINT),
    c.POINTER(t.SIZE),
    t.HDC,
    c.POINTER(t.POINT),
    t.DWORD,
    c.c_void_p,
    t.DWORD,
]


def draw_cap(left, top, w, h):
    if not cap_hw or w <= 0 or h <= 0:
        return
    dc = g.CreateCompatibleDC(None)
    if not dc:
        return
    header = (c.c_uint32 * 10)(40, w, (-h) & 0xFFFFFFFF, (32 << 16) | 1, 0, 0, 0, 0, 0, 0)
    data = c.c_void_p()
    dib = g.CreateDIBSection(dc, header, 0, c.byref(data), None, 0)
    old = None
    try:
        if not dib or not data.value:
            return
        old = g.SelectObject(dc, dib)
        fill = b"\x30\x24\x1f\xff" * w
        radius = max(h, px(8) - 1)
        c.memset(data.value, 0, w * h * 4)
        for y in range(h):
            inset = round(radius - (radius**2 - (radius - y - 0.5) ** 2) ** 0.5)
            if w > inset * 2:
                c.memmove(data.value + 4 * (y * w + inset), fill, 4 * (w - inset * 2))
        dst = t.POINT(left, top)
        src = t.POINT(0, 0)
        size = t.SIZE(w, h)
        blend = (c.c_ubyte * 4)(0, 0, 255, 1)
        if u.UpdateLayeredWindow(
            cap_hw, None, c.byref(dst), c.byref(size), dc, c.byref(src), 0, c.byref(blend), 2
        ):
            if not u.IsWindowVisible(cap_hw):
                u.ShowWindow(cap_hw, 4)
    finally:
        if old:
            g.SelectObject(dc, old)
        if dib:
            g.DeleteObject(dib)
        g.DeleteDC(dc)


hover, hover_hw = accessory("Sublime Text · Highlight", True)
hover_canvas = tk.Canvas(hover, bg=bg, highlightthickness=0, bd=0)
hover_canvas.pack(fill="both", expand=True)
highlight_state = None

grip, grip_hw = accessory("Sublime Text · Resize")
g.CreateRectRgn.restype = t.HANDLE
g.CombineRgn.argtypes = [t.HANDLE, t.HANDLE, t.HANDLE, c.c_int]
u.SetWindowRgn.argtypes = [t.HWND, t.HANDLE, t.BOOL]
grip_state = None
cap_state = None


def place(win, handle, left, top, w, h):
    if not u.IsWindowVisible(handle):
        win.geometry("%dx%d+%d+%d" % (w, h, max(0, left), max(0, top)))
        win.deiconify()
        win.update_idletasks()
    u.SetWindowPos(handle, 0, left, top, w, h, 0x54)


def hide_edges():
    global grip_state, cap_state
    for handle in (cap_hw, grip_hw):
        u.ShowWindow(handle, 0)
    grip_state = cap_state = None


def place_edges(left, top, w, h):
    global cap_state, grip_state
    if zoom or pad < 1 or w < 1 or h < 1:
        if cap_state or grip_state:
            hide_edges()
        return
    if cap_state != (left, top, w, pad, scale):
        if cap_state and cap_state[2:] == (w, pad, scale):
            u.SetWindowPos(cap_hw, 0, left, top - pad, 0, 0, 0x15)
        else:
            draw_cap(left, top - pad, w, pad)
        cap_state = (left, top, w, pad, scale)
    if grip_state == (left, top, w, h, scale):
        return
    if not grip_state or grip_state[2:] != (w, h, scale):
        # Extend the very thin native inside edges without covering text,
        # scrollbars or controls. Keep the outside hit zones native.
        n = max(2, px(2.5))
        corner = px(9)
        region = g.CreateRectRgn(0, 0, 0, 0)
        for a, b, r, d in [
            (0, 0, n, h),
            (w - n, 0, w, h),
            (0, h - n, w, h),
            (0, 0, corner, px(4)),
            (w - corner, 0, w, px(4)),
            (0, h - corner, corner, h),
            (w - corner, h - corner, w, h),
        ]:
            box = g.CreateRectRgn(a, b, r, d)
            g.CombineRgn(region, region, box, 2)
            g.DeleteObject(box)
        if not u.SetWindowRgn(grip_hw, region, True):
            g.DeleteObject(region)
    place(grip, grip_hw, left, top, w, h)
    grip_state = (left, top, w, h, scale)


def edge_at(x, y):
    if not grip_state or zoom:
        return 0
    w, h = grip_state[2:4]
    if x < px(15):
        return 13 if y < px(12) else (16 if y >= h - px(15) else 10)
    if x >= w - px(15):
        return 14 if y < px(12) else (17 if y >= h - px(15) else 11)
    return 15


def grip_motion(event):
    cursor = {
        10: "size_we",
        11: "size_we",
        13: "size_nw_se",
        14: "size_ne_sw",
        15: "size_ns",
        16: "size_ne_sw",
        17: "size_nw_se",
    }.get(edge_at(event.x, event.y), "arrow")
    if str(grip["cursor"]) != cursor:
        grip.configure(cursor=cursor)


def grip_press(event):
    hit = edge_at(event.x, event.y)
    if not hit:
        return
    if stack:
        dismiss()
    u.ReleaseCapture()
    u.SetForegroundWindow(owner)
    packed = (event.x_root & 65535) | ((event.y_root & 65535) << 16)
    u.PostMessageW(owner, 0x00A1, hit, packed)
    return "break"


grip.bind("<Motion>", grip_motion)
grip.bind("<ButtonPress-1>", grip_press)


# Ask only the editor's own UI thread whether a native sizing loop
# is active. No cross-thread Tk callbacks or system input hooks.
class GuiInfo(c.Structure):
    _fields_ = [
        ("size", t.DWORD),
        ("flags", t.DWORD),
        ("active", t.HWND),
        ("focus", t.HWND),
        ("capture", t.HWND),
        ("menu", t.HWND),
        ("move_size", t.HWND),
        ("caret", t.HWND),
        ("bounds", t.RECT),
    ]


gui = GuiInfo()
gui.size = c.sizeof(gui)
editor_tid = u.GetWindowThreadProcessId(owner, c.byref(pid))


def in_resize():
    return bool(
        u.GetGUIThreadInfo(editor_tid, c.byref(gui)) and gui.flags & 2 and gui.move_size == target
    )


last_bounds = None
fixed_right = False
min_check = 0
sizing = False


def fit_tabs(rect, outer, edge, factor):
    global min_check, last_bounds, fixed_right
    dims = (outer.left, outer.right)
    if last_bounds != dims:
        if last_bounds and dims[1] - dims[0] != last_bounds[1] - last_bounds[0]:
            fixed_right = abs(dims[0] - last_bounds[0]) > abs(dims[1] - last_bounds[1])
        last_bounds = dims
        min_check = time.monotonic() + 0.035
    minwidth = round(420 * factor)
    if rect.right >= minwidth or sizing or not min_check or time.monotonic() < min_check:
        return False
    min_check = 0
    w = minwidth + 2 * edge
    x = outer.right - w if fixed_right else outer.left
    u.SetWindowPos(owner, 0, x, outer.top, w, outer.bottom - outer.top, 0x0014)
    return True


def follow():
    global moving
    global last, shown, scale, zoom, pad, width, units, drag_zones, next_check, sizing, hot, start
    u.GetWindowThreadProcessId(owner, c.byref(pid))
    if not u.IsWindow(owner) or pid.value != host or (parent and k.WaitForSingleObject(parent, 0) == 0):
        root.destroy()
        return
    # The editor signals 1 after SWP_FRAMECHANGED. Paint behind the cover
    # before signalling 2. Waiting for the cover to close here would deadlock.
    starting = u.GetPropW(owner, STARTING)
    if starting and (starting != 2 or not u.GetPropW(owner, FRAME_READY)):
        root.after(15, follow)
        return
    style = u.GetWindowLongW(owner, -16)
    if not u.IsWindowVisible(owner) or u.IsIconic(owner) or style & 0xC00000 or not style & 0x40000:
        if shown:
            hot = -1
            moving = start = None
            if stack:
                dismiss()
            hide_edges()
            hide_highlight()
            u.ShowWindow(hw, 0)
            shown = False
        root.after(95, follow)
        return
    rect = t.RECT()
    u.GetClientRect(owner, c.byref(rect))
    pt = t.POINT(rect.right, 0)
    u.ClientToScreen(owner, c.byref(pt))
    factor = u.GetDpiForWindow(owner) / 96.0 or 1.0
    maximized = bool(u.IsZoomed(owner))
    outer = t.RECT()
    u.GetWindowRect(owner, c.byref(outer))
    edge = pt.x - rect.right - outer.left
    resizing = in_resize()
    if resizing and not sizing:
        hot = -1
        start = None
        hide_highlight()
    sizing = resizing
    if not maximized and 0 <= edge < 100 and fit_tabs(rect, outer, edge, factor):
        root.after(1, follow)
        return
    if maximized and 0 <= edge < 100:
        area = workarea()
        if area:
            x, y, r, b = area
            if (
                outer.bottom > b + edge + 1
                or outer.top < y - edge - 1
                or outer.right > r + edge + 1
                or outer.left < x - edge - 1
            ):
                u.SetWindowPos(owner, 0, x - edge, y - edge, r - x + 2 * edge, b - y + 2 * edge, 0x0014)
    has_menu = bool(u.GetMenu(owner))
    geo = (pt.x, pt.y, rect.right, edge, factor, maximized, has_menu)
    if geo != last or not shown:
        hot = -1
        start = None
        hide_highlight()
        if stack:
            dismiss()
        scale = factor
        zoom = maximized
        width = rect.right
        pad = 0 if maximized or has_menu else max(0, min(32, edge - 1))
        height = round(36 * scale) + pad
        left = pt.x - width
        top = pt.y - pad
        end = max(width - round(10 * scale), round(214 * scale))
        units = [(0, 0), (round(10 * scale), round(44 * scale))]
        units.extend(
            (end - round(a * scale), end - round(b * scale)) for a, b in ((102, 68), (68, 34), (34, 0))
        )
        if not shown:
            root.geometry("%dx%d+%d+%d" % (width, height, max(0, left), max(0, top)))
            root.deiconify()
            root.update_idletasks()
            if not surfaces:
                root.after(100, warm_menus)
        u.SetWindowPos(hw, 0, left, top, width, height, 0x0054)
        if not shown or last[2:] != geo[2:]:
            next_check = 0.0
            drag_zones = []
            paint()
            root.update_idletasks()
        shown = True
        last = geo
    place_edges(pt.x - width, pt.y, width, rect.bottom)
    if (starting == 2 and not has_menu and u.IsWindowVisible(hw)
            and u.GetPropW(owner, FRAME_READY) == 1 and u.GetPropW(owner, STARTING) == 2):
        u.SetPropW(owner, FRAME_READY, 2)
    if zoom or highlight_state:
        show_highlight(frame_checked=True)
    foreground = u.GetForegroundWindow() in (target, hw.value)
    now = time.monotonic()
    if not sizing and now >= next_check and (foreground or not next_check):
        new_zones = gaps()
        if new_zones != drag_zones:
            drag_zones = new_zones
            paint()
        next_check = now + 0.14
    root.after(6 if sizing or moving else (16 if foreground else 120), follow)


def close_request():
    # When the accessory gets Alt+F4, route it through the editor's normal
    # close command, including its unsaved-file dialog.
    if stack:
        dismiss(True)
    elif u.GetForegroundWindow() in (target, hw.value) and valid_frame():
        system(0xF060)


root.protocol("WM_DELETE_WINDOW", close_request)
bar.bind("<Motion>", motion)
bar.bind("<Leave>", motion)
bar.bind("<ButtonPress-1>", press)
bar.bind("<B1-Motion>", move_window)
bar.bind("<Double-Button-1>", toggle_zoom)
bar.bind("<ButtonRelease-1>", release)


def callback_failed(kind, value, tb):
    import traceback

    traceback.print_exception(kind, value, tb)
    root.quit()


root.report_callback_exception = callback_failed
root.bind("<<MirageMenu>>", lambda event: popup())
threading.Thread(target=receive, daemon=True).start()
notify("ready")
follow()
root.mainloop()
