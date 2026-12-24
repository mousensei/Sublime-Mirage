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
            yield module
        finally:
            module["root"].destroy()
    finally:
        user.DestroyWindow(c.c_void_p(hwnd))


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class Controls(unittest.TestCase):
    def test_hidden_window(self):
        # The helper changes DPI awareness and owns a Tk interpreter.
        subprocess.run([sys.executable, "-I", "-B", __file__], check=True, timeout=20)


if __name__ == "__main__":
    from tkinter import font

    with helper(Path(__file__).resolve().parents[1]) as ui:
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
