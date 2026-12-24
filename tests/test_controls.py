"""Run the Tk helper against a hidden test window, isolated from the editor."""

import os
import runpy
import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch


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


if __name__ == "__main__":
    from tkinter import font

    with helper(Path(__file__).resolve().parents[1]) as ui:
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
