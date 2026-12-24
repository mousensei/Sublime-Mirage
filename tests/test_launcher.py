"""Checks for the optional launcher. Never modify real file associations."""

import importlib.util
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

if sys.platform == "win32":
    import winreg

    file = Path(__file__).resolve().parents[1] / "preset/CompactFrameSupport/launcher.py"
    spec = importlib.util.spec_from_file_location("launcher", file)
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class Launcher(unittest.TestCase):
    def setUp(self):
        sandbox = TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name) / "Space 测试"
        self.root.mkdir()
        self.editor = self.root / "sublime_text.exe"
        self.editor.write_bytes(b"placeholder")
        self.key = r"Software\SublimeMirageTest-" + uuid4().hex
        self.addCleanup(self.clean_registry)
        for attr, value in (
            ("APP", self.key),
            ("notify", lambda: None),
            ("original", lambda: str(self.editor) + ' "%1"'),
        ):
            patcher = patch.object(launcher, attr, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(launcher, "build", lambda editor, out: out.write_bytes(b"launcher"))
        patcher.start()
        self.addCleanup(patcher.stop)

    def clean_registry(self):
        for part in (r"\shell\open\command", r"\shell\open", r"\shell", ""):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, self.key + part)
            except FileNotFoundError:
                pass

    def test_enable_and_restore(self):
        launcher.enable(self.root, self.editor)
        self.assertEqual(
            launcher.current(), '"{}" "%1"'.format(self.root / "MirageLauncher/MirageOpen.exe")
        )
        launcher.disable(self.root)
        self.assertIsNone(launcher.current())
        self.assertFalse((self.root / "MirageLauncher").exists())

    def test_preserves_newer_command(self):
        launcher.enable(self.root, self.editor)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.key + r"\shell\open\command") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "updated")
        launcher.disable(self.root)
        self.assertEqual(launcher.current(), "updated")
        with self.assertRaises(ValueError):
            launcher.enable(self.root, self.editor)

    def test_refuse_other_editor_or_flags(self):
        for cmd in ('"other.exe" "%1"', '"{}" -n "%1"'.format(self.editor)):
            with patch.object(launcher, "original", return_value=cmd), self.assertRaises(ValueError):
                launcher.enable(self.root, self.editor)
        self.assertIsNone(launcher.current())

    def test_failed_build_leaves_no_association(self):
        with patch.object(launcher, "build", side_effect=OSError), self.assertRaises(OSError):
            launcher.enable(self.root, self.editor)
        self.assertIsNone(launcher.current())
        self.assertFalse((self.root / "MirageLauncher").exists())
