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
class LauncherBuild(unittest.TestCase):
    def test_both_launchers_use_setup_icon_and_offline_sunset(self):
        # Compile without touching file associations or starting an editor.
        from setup_icon import write_icon

        with TemporaryDirectory() as tmp:
            editor = Path(tmp) / "sublime_text.exe"
            editor.write_bytes(b"test editor")
            icon = Path(tmp) / "test.ico"
            write_icon(icon)
            for name, installed in (("MirageOpen.exe", None), ("MirageStart.exe", editor)):
                output = Path(tmp) / name
                launcher.build(editor, output, installed)
                self.assertEqual(launcher.editor_icon(output), icon.read_bytes())
                self.assertTrue(file.with_name("sunset.png").read_bytes() in output.read_bytes())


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

    def write_command(self, value):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, self.key + launcher.OPEN) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, value)

    def test_toggle_restores_repaired_user_command(self):
        direct = launcher.command(self.editor)
        self.write_command(direct)
        with patch.object(launcher, "original", return_value=direct):
            launcher.enable(self.root, self.editor)
            self.assertIn("MirageOpen.exe", launcher.current())
            launcher.disable(self.root)
        self.assertEqual(launcher.current(), direct)

    def test_moved_profile_releases_only_its_stale_command(self):
        launcher.enable(self.root, self.editor)
        moved = self.root.rename(self.root.with_name("Moved"))
        launcher.disable(moved)
        self.assertIsNone(launcher.current())
        self.assertFalse((moved / "MirageLauncher").exists())

    def test_moved_profile_preserves_repair(self):
        launcher.enable(self.root, self.editor)
        moved = self.root.rename(self.root.with_name("Moved"))
        direct = launcher.command(moved / "sublime_text.exe")
        self.write_command(direct)
        launcher.disable(moved)
        self.assertEqual(launcher.current(), direct)

    def test_does_not_override_user_flags(self):
        original = '"{}" -n "%1"'.format(self.editor)
        self.write_command(original)
        with self.assertRaises(ValueError):
            launcher.enable(self.root, self.editor)
        self.assertEqual(launcher.current(), original)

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

    def test_reenable_with_unrelated_files(self):
        launcher.enable(self.root, self.editor)
        note = self.root / "MirageLauncher/keep.txt"
        note.write_bytes(b"mine")
        launcher.disable(self.root)
        launcher.enable(self.root, self.editor)
        launcher.disable(self.root)
        self.assertEqual(note.read_bytes(), b"mine")
        self.assertIsNone(launcher.current())

    def test_never_overwrite_existing_launcher_files(self):
        folder = self.root / "MirageLauncher"
        folder.mkdir()
        for name in ("MirageOpen.exe", "state.json"):
            path = folder / name
            path.write_bytes(b"custom")
            with self.assertRaises(FileExistsError):
                launcher.enable(self.root, self.editor)
            self.assertEqual(path.read_bytes(), b"custom")
            self.assertIsNone(launcher.current())
            path.unlink()
