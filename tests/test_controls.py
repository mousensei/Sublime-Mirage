"""Run the Tk helper against a hidden test window, isolated from the editor."""

import os
import runpy
import subprocess
import sys
import unittest
from types import SimpleNamespace
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock, patch


@contextmanager
def helper(root):
    import ctypes as c
    import tkinter as tk

    user = c.WinDLL("user32", use_last_error=True)
    user.CreateWindowExW.restype = c.c_void_p
    hwnd = user.CreateWindowExW(0, "STATIC", "Test owner", 0x40000, 0, 0, 800, 600, None, None, None, None)
    if not hwnd:
        raise c.WinError(c.get_last_error())
    path = root / "preset/CompactFrameSupport/controls.pyw"
    try:
        with (
            patch.object(sys, "argv", [str(path), str(hwnd), str(os.getpid())]),
            patch.object(sys, "stdin", None),
            patch.object(tk.Tk, "mainloop", lambda self: None),
        ):
            module = runpy.run_path(str(path))
        try:
            yield module["follow"].__globals__
        finally:
            module["root"].destroy()
    finally:
        user.DestroyWindow(c.c_void_p(hwnd))


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class Controls(unittest.TestCase):
    def test_hidden_window(self):
        # The helper changes DPI awareness and owns a Tk interpreter.
        subprocess.run([sys.executable, "-I", "-B", __file__], check=True, timeout=20)

    def test_minimize_restore_move(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "restore"], check=True, timeout=20)

    def test_menu_delivery_without_geometry_polling(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "menu"], check=True, timeout=20)

    def test_startup_waits_for_frame_then_acknowledges_first_paint(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "startup"], check=True, timeout=20)

    def test_menu_button_responds_on_press_only(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "press"], check=True, timeout=20)

    def test_reopen_updates_commands_and_clears_selection(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "reuse"], check=True, timeout=20)

    def test_submenu_switch_and_focus_loss(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "focus"], check=True, timeout=20)

    def test_scroll_reopen_and_cross_submenu(self):
        subprocess.run([sys.executable, "-I", "-B", __file__, "scroll"], check=True, timeout=20)


def show_owner(ui):
    user, owner = ui["u"], ui["owner"]
    user.SetWindowLongW(owner, -16, 0x80040000)
    x = user.GetSystemMetrics(76) + user.GetSystemMetrics(78) + 500
    user.SetWindowPos(owner, 0, x, 200, 960, 620, 0x74)
    ui["follow"]()
    assert ui["shown"]
    return x


def check_restore(ui):
    user, owner, highlight = ui["u"], ui["owner"], ui["hover_hw"]
    x = show_owner(ui)
    ui["hot"] = 2
    ui["show_highlight"]()
    assert user.IsWindowVisible(highlight)
    user.ShowWindow(owner, 7)  # SW_SHOWMINNOACTIVE
    ui["follow"]()
    assert user.IsIconic(owner)
    user.ShowWindow(owner, 4)
    ui["follow"]()
    user.SetWindowPos(owner, 0, x + 400, 350, 0, 0, 0x15)
    ui["follow"]()
    assert not user.IsWindowVisible(highlight), "minimize icon left at its previous screen position"
    ui["hot"] = 2
    ui["show_highlight"]()
    assert user.IsWindowVisible(highlight)
    rect = ui["t"].RECT()
    user.GetWindowRect(highlight, ui["c"].byref(rect))
    assert rect.left >= x + 400 and rect.top >= 350


def check_startup(ui):
    user, owner = ui["u"], ui["owner"]
    starting, ready = "SublimeMirage.Starting.v1", "SublimeMirage.FrameReady.v1"
    assert user.SetPropW(owner, starting, 2)
    try:
        user.SetWindowLongW(owner, -16, 0x80040000)
        x = user.GetSystemMetrics(76) + user.GetSystemMetrics(78) + 500
        user.SetWindowPos(owner, 0, x, 200, 960, 620, 0x74)
        ui["follow"]()
        assert not ui["shown"] and not user.GetPropW(owner, ready)
        assert user.SetPropW(owner, ready, 1)
        with patch.dict(ui, paint=Mock(side_effect=RuntimeError("paint failed"))):
            with unittest.TestCase().assertRaisesRegex(RuntimeError, "paint failed"):
                ui["follow"]()
        assert user.GetPropW(owner, ready) == 1
        ui["follow"]()
        assert ui["shown"] and user.IsWindowVisible(ui["hw"])
        assert user.GetPropW(owner, ready) == 2
    finally:
        user.RemovePropW(owner, starting)
        user.RemovePropW(owner, ready)
    ui["follow"]()
    assert ui["shown"] and not user.GetPropW(owner, ready)


def check_menu(ui):
    import io
    import threading

    x = show_owner(ui)
    root = ui["root"]
    for timer in root.tk.call("after", "info"):
        root.after_cancel(timer)
    # Deliver a real helper protocol message with window tracking paused.
    ui["workarea"] = lambda: (x, 0, x + 1200, 900)
    message = '[7, [20, 30], [["Copy", 1, false], ["Paste", 2, false]]]\n'
    receiver = threading.Thread(target=ui["receive"], daemon=True)

    def inspect():
        if ui["stack"]:
            root.quit()
        else:
            root.after(10, inspect)

    with patch.object(sys, "stdin", io.StringIO(message)), patch.object(ui["u"], "SetForegroundWindow", lambda _: 1):
        root.after(0, receiver.start)
        root.after(10, inspect)
        root.after(1500, root.quit)
        root.mainloop()
    assert ui["stack"], "menu delivery waited for a geometry poll"
    menu = ui["stack"][0]
    labels = [menu.cv.itemcget(item, "text") for item in menu.cv.find_all() if menu.cv.type(item) == "text"]
    assert labels == ["Copy", "Paste"]
    label_ids = [item for item in menu.cv.find_all() if menu.cv.type(item) == "text"]
    menu.select(0)
    menu.select(1)
    assert all(menu.cv.type(item) == "text" for item in label_ids), "hover rebuilt the entire menu"
    assert menu.cv.itemcget(label_ids[1], "fill") == ui["accent"]
    assert menu.cv.itemcget(label_ids[0], "fill") != ui["accent"]
    menu.enter(True)
    assert not ui["stack"]


def check_press(ui):
    show_owner(ui)
    events = []
    ui["notify"] = events.append
    event = SimpleNamespace(x=ui["px"](22), y=ui["pad"] + ui["px"](15))
    ui["press"](event)
    assert events == ["menu"], "waiting for mouse release"
    ui["pending"] = 0
    ui["release"](event)
    assert events == ["menu"]


def check_reuse(ui, x):
    events = []
    ui["notify"] = events.append
    ui["menu_token"] = 8
    menu = ui["Menu"]([["Copy", 1, False], ["Paste", 2, False]], x, 100)
    menu.select(1)
    handle = menu.handle.value
    ui["dismiss"]()
    assert not ui["u"].IsWindowVisible(handle)
    ui["menu_token"] = 9
    reopened = ui["Menu"]([["Copy", 4, False], ["Paste", 5, False]], x + 30, 200)
    assert reopened.handle.value == handle, "created a replacement native window"
    assert reopened.idx is None and not reopened.cv.find_withtag("selection")
    assert reopened.cv.itemcget("text1", "fill") != ui["accent"]
    ui["watch_menu"](menu)
    assert ui["stack"] == [reopened]
    reopened.select(1)
    reopened.enter(True)
    assert events == ["choose 9 5"]
    changed = ui["Menu"]([["New file", 7, True]], x, 150)
    assert changed.cv.itemcget("text0", "text") == "New file"
    assert not changed.cv.find_withtag("text1")
    ui["dismiss"]()


def check_focus(ui, x):
    items = [["File", [["New", 1, False]], False], ["Edit", [["Copy", 2, False]], False]]
    menu = ui["Menu"](items, x, 100)
    menu.select(0)
    menu.enter(False)
    first = ui["stack"][1]
    menu.enter(True)
    assert ui["stack"][1] is first, "click reopened the already expanded submenu"
    menu.select(1)
    menu.enter(False)
    assert ui["stack"][1].cv.itemcget("text0", "text") == "Copy"
    with patch.object(ui["u"], "GetForegroundWindow", lambda: ui["target"]):
        menu.top.event_generate("<FocusOut>")
        ui["root"].update_idletasks()
        assert not ui["stack"], "focus loss still requires a polling tick"
    menu = ui["Menu"](items, x, 100)
    user = ui["u"]
    assert user.GetParent(menu.handle) == ui["target"], "popup must return focus to the editor"
    requests = []
    with (
        patch.object(user, "GetForegroundWindow", lambda: menu.handle.value),
        patch.object(user, "SetForegroundWindow", lambda hwnd: requests.append(
            (hwnd.value, bool(user.IsWindowVisible(menu.handle)))
        )),
    ):
        ui["key_event"](SimpleNamespace(keysym="Escape"))
    assert requests == [(ui["target"], False)], "hide the popup before requesting focus"


def check_scroll(ui, x):
    entries = [["Item %d" % n, n, False] for n in range(100)]
    rows = [["File", entries, False], ["Edit", [["Copy", 2, False]], False]]
    menu = ui["Menu"](rows, x, 100)
    menu.select(0)
    menu.enter(False)
    child = ui["stack"][1]
    child.wheel(SimpleNamespace(delta=-120))
    assert child.offset > 0 and not child.cv.find_withtag("text0")
    ui["trim"](1)
    menu.enter(False)
    child = ui["stack"][1]
    assert child.cv.itemcget("text0", "text") == "Item 0"
    ui["root"].update()
    assert child.cv.winfo_ismapped()
    # A diagonal move crosses the next parent row before reaching the open child.
    menu.hover(SimpleNamespace(y=menu.base + ui["px"](40)))
    child.cv.event_generate("<Enter>")
    assert menu.idx == 0 and ui["hover_timer"] is None, "pending switch would dismiss the active child"
    ui["dismiss"]()


if __name__ == "__main__":
    from tkinter import font

    with helper(Path(__file__).resolve().parents[1]) as ui:
        if sys.argv[1:] == ["startup"]:
            check_startup(ui)
            sys.exit(0)
        if sys.argv[1:] == ["press"]:
            check_press(ui)
            sys.exit(0)
        cases = {"reuse": check_reuse, "focus": check_focus, "scroll": check_scroll}
        if sys.argv[1:] and sys.argv[1] in cases:
            x = show_owner(ui)
            ui["workarea"] = lambda: (x, 0, x + 1200, 900)
            with patch.object(ui["u"], "SetForegroundWindow", lambda _: 1):
                cases[sys.argv[1]](ui, x)
            sys.exit(0)
        if sys.argv[1:] == ["restore"]:
            check_restore(ui)
            sys.exit(0)
        if sys.argv[1:] == ["menu"]:
            check_menu(ui)
            sys.exit(0)
        assert ui["workarea"]()
        strip = b"\x32\x26\x20\xab"
        other = b"\xff\x32\x26\x20"
        row = bytearray(strip * 400 + other * 300 + strip * 300)
        assert ui["drag_ranges"](row, 1000, 1) == [(112, 268), (702, 888)]
        assert ui["drag_ranges"](row, 1000, 1.5) == [(168, 202), (703, 832)]
        measure = font.Font(root=ui["root"], family="Microsoft YaHei UI", size=-14).measure
        assert ui["fit_label"]("Open", measure, 420) == "Open"
        text = "D:/" + ("目录/" * 70) + "example.py"
        short = ui["fit_label"](text, measure, 420)
        assert short.startswith("D:/…") and short.endswith("example.py") and measure(short) <= 420
        # A callback from an earlier menu must not dismiss the new menu.
        ui["stack"].append(object())
        ui["watch_menu"](object())
        assert len(ui["stack"]) == 1
