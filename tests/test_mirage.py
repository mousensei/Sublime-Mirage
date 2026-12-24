import importlib.util
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m = module(ROOT / "mirage.py")
st = MagicMock()
with patch.dict(
    sys.modules,
    sublime=st,
    sublime_plugin=SimpleNamespace(
        EventListener=object, TextCommand=object, ApplicationCommand=object, WindowCommand=object
    ),
):
    b = module(ROOT / "preset/BracketDepthColors.py")
    frame = module(ROOT / "preset/CompactWindowFrame.py")


class Pairs(unittest.TestCase):
    def colors(self, source, skip=lambda _: False):
        return sorted(b.pairs(source, skip, lambda: False))

    def test_mixed(self):
        self.assertEqual([v for _, v in self.colors("([()])")], [0, 0, 1, 1, 0, 0])

    def test_invalid(self):
        self.assertEqual(self.colors("([)]()"), [(4, 0), (5, 0)])

    def test_skipped(self):
        self.assertEqual(self.colors("(()", lambda i: i == 1), [(0, 0), (2, 0)])

    def test_bounded(self):
        self.assertEqual(self.colors("()" * 26000), [])
        self.assertIsNone(b.pairs("()" * 300, lambda _: False, lambda: True))


class Install(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name) / "测试 空格"
        self.user = self.root / m.USER
        self.user.mkdir(parents=True)
        (self.root / "Packages/Package Control").mkdir()
        self.prefs = self.user / m.PREFS
        self.orig = b'// hello\n{"url":"https://test/a//x", "font_size":12, /* hello */}'
        self.prefs.write_bytes(self.orig)
        self.pc = self.user / m.PC
        self.pc.write_bytes(m.dump({"installed_packages": ["custom", "ayu"], "custom": 1}))
        for k, v in [("font_present", False), ("command_python", None)]:
            p = patch.object(m, k, return_value=v)
            p.start()
            self.addCleanup(p.stop)

    def test_full_rollback(self):
        original = {p.name: p.read_bytes() for p in self.user.iterdir()}
        m.install(self.root, "full")
        self.assertTrue(m.decode(self.prefs.read_bytes())["word_wrap"])
        self.assertEqual(m.decode(self.prefs.read_bytes())["url"], "https://test/a//x")
        self.assertEqual(len(list(self.user.glob("LSP*.sublime-settings"))), 8)
        self.assertIn("custom", m.decode(self.pc.read_bytes())["installed_packages"])
        with self.assertRaises(ValueError):
            m.install(self.root, "appearance")
        m.uninstall(self.root)
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.user.iterdir()})

    def test_close_preferences_and_restore(self):
        original = m.dump({"hot_exit": "always", "hot_exit_projects": True,
                           "close_windows_when_empty": False})
        self.prefs.write_bytes(original)
        for mode in ("full", "appearance"):
            with self.subTest(mode=mode):
                m.install(self.root, mode)
                prefs = m.decode(self.prefs.read_bytes())
                self.assertEqual(prefs["hot_exit"], "disabled")
                self.assertIs(prefs["hot_exit_projects"], False)
                self.assertIs(prefs["close_windows_when_empty"], True)
                m.uninstall(self.root)
                self.assertEqual(self.prefs.read_bytes(), original)

    def test_manual_formatting(self):
        ruff = self.user / "LSP-ruff.sublime-settings"
        original = m.dump({"initialization_options": {"settings.lineLength": 100, "settings.lint.enable": True}})
        ruff.write_bytes(original)
        java = self.user / "LSP-jdtls.sublime-settings"
        disabled = m.dump({"disabled_capabilities": {"documentFormattingProvider": True}})
        java.write_bytes(disabled)
        m.install(self.root, "full")
        self.assertIn("LSP-ruff", m.decode(self.pc.read_bytes())["installed_packages"])
        bindings = m.decode((self.user / m.KEYS).read_bytes())
        self.assertIn({"keys": ["ctrl+alt+l"], "command": "lsp_format_document"}, bindings)
        self.assertEqual(len(bindings), 3)
        self.assertIn({"keys": ["alt+/"], "command": "auto_complete",
                       "args": {"disable_auto_insert": True}}, bindings)
        prefs = m.decode(self.prefs.read_bytes())
        self.assertIs(prefs["auto_complete"], False)
        self.assertIs(prefs["auto_complete_include_snippets_when_typing"], False)
        for path in self.user.glob("LSP-*.sublime-settings"):
            caps = m.decode(path.read_bytes())["disabled_capabilities"]
            self.assertFalse(caps.get("documentFormattingProvider"))
            self.assertFalse(caps.get("documentRangeFormattingProvider"))
            self.assertTrue(caps["documentOnTypeFormattingProvider"])
        config = m.decode(ruff.read_bytes())
        for key in ("completionProvider", "diagnosticProvider", "codeActionProvider", "hoverProvider", "executeCommandProvider"):
            self.assertTrue(config["disabled_capabilities"][key])
        options = config["initialization_options"]
        self.assertEqual(options["settings.lineLength"], 100)
        for key in ("lint.enable", "organizeImports", "fixAll", "codeAction.fixViolation.enable",
                    "codeAction.disableRuleComment.enable"):
            self.assertIs(options["settings." + key], False)
        lsp = m.decode((self.user / "LSP.sublime-settings").read_bytes())
        for key in ("lsp_format_on_save", "lsp_format_on_paste", "format_on_type"):
            self.assertIs(lsp[key], False)
        m.uninstall(self.root)
        self.assertEqual(ruff.read_bytes(), original)
        self.assertEqual(java.read_bytes(), disabled)

    def test_preserve_installed_ayu(self):
        theme = self.root / m.AYU
        theme.parent.mkdir(exist_ok=True)
        theme.write_bytes(b"existing")
        m.install(self.root, "appearance")
        self.assertEqual(m.decode(self.prefs.read_bytes())["theme"], "ayu-mirage.sublime-theme")
        self.assertEqual(theme.read_bytes(), b"existing")
        m.uninstall(self.root)
        self.assertEqual(theme.read_bytes(), b"existing")

    def test_window_defaults(self):
        settings = MagicMock()
        state = {}
        settings.get.side_effect = state.get
        settings.set.side_effect = state.__setitem__
        w = MagicMock()
        listener = frame.CompactWindowFrameEvents()
        with patch.object(st, "load_settings", return_value=settings):
            listener.on_new_window(w)
            w.set_status_bar_visible.assert_called_once_with(False)
            w.set_minimap_visible.assert_called_once_with(False)
            w.is_status_bar_visible.return_value = True
            listener.on_post_window_command(w, "toggle_status_bar", {})
            frame.apply_window_defaults(w)
            w.set_status_bar_visible.assert_called_with(True)
            w.set_minimap_visible.assert_called_with(False)
            w.is_minimap_visible.return_value = True
            listener.on_post_window_command(w, "toggle_minimap", {})
            self.assertEqual(state, {"status_bar": True, "minimap": True})

    def test_independent_shortcut_conflicts(self):
        keys = self.user / m.KEYS
        for chord, added in (("alt+ctrl+l", "toggle_compact_window_frame"),
                             ("ctrl+alt+shift+t", "lsp_format_document")):
            with self.subTest(chord=chord):
                original = m.dump([{"keys": [chord], "command": "mine"}])
                keys.write_bytes(original)
                m.install(self.root, "full")
                self.assertEqual([b["command"] for b in m.decode(keys.read_bytes())], ["mine", added, "auto_complete"])
                m.uninstall(self.root)
                self.assertEqual(keys.read_bytes(), original)

    def test_completion_conflict_and_appearance(self):
        keys = self.user / m.KEYS
        original = m.dump([{"keys": ["alt+/"], "command": "mine"}])
        keys.write_bytes(original)
        for mode in ("full", "appearance"):
            m.install(self.root, mode)
            current = m.decode(keys.read_bytes())
            self.assertNotIn("auto_complete", [x["command"] for x in current])
            prefs = m.decode(self.prefs.read_bytes())
            self.assertEqual("auto_complete" in prefs, mode == "full")
            self.assertEqual(prefs["caret_style"], "smooth")
            for name in ("MirageSavePrompt.py", "MirageRoundEnd.py", "MirageLauncher.py",
                         "CompactFrameSupport/MirageOpen.cs", "CompactFrameSupport/launcher.py"):
                self.assertTrue((self.user / name).is_file(), name)
            self.assertFalse((self.root / "MirageLauncher").exists())
            m.uninstall(self.root)
            self.assertEqual(keys.read_bytes(), original)
            self.assertEqual(self.prefs.read_bytes(), self.orig)

    def test_edits_and_key_conflicts(self):
        keys = self.user / m.KEYS
        before = m.dump([{"keys": ["ctrl+alt+shift+t"], "command": "foo"}])
        keys.write_bytes(before)
        m.install(self.root, "appearance")
        self.assertEqual(keys.read_bytes(), before)
        self.assertFalse((self.user / "LSP.sublime-settings").exists())
        self.assertFalse((self.user / "LSP-ruff.sublime-settings").exists())
        self.assertNotIn("LSP-ruff", m.decode(self.pc.read_bytes())["installed_packages"])
        new = m.decode(self.prefs.read_bytes())
        new.update(font_size=20, user_added="ok")
        self.prefs.write_bytes(m.dump(new))
        m.uninstall(self.root)
        self.assertEqual(
            m.decode(self.prefs.read_bytes()),
            {"url": "https://test/a//x", "font_size": 20, "user_added": "ok"},
        )

    def test_error_rolls_back(self):
        real = m.atomic

        def fail_once(path, data):
            if path == self.prefs and data != self.orig:
                raise OSError("simulated failure")
            real(path, data)

        with patch.object(m, "atomic", side_effect=fail_once), self.assertRaises(OSError):
            m.install(self.root, "full")
        self.assertEqual(sorted(p.name for p in self.user.iterdir()), [m.PC, m.PREFS])

    def test_delayed_packages_and_custom_tab_menu(self):
        tab = self.user / "Tab Context.sublime-menu"
        tab.write_bytes(b'[{"command":"mine"}]')
        m.install(self.root, "appearance")
        prefs = m.decode(self.prefs.read_bytes())
        self.assertNotIn("theme", prefs)
        prefs.update(prefs.pop("mirage_pending_assets"))
        self.prefs.write_bytes(m.dump(prefs))
        self.assertEqual(len(m.decode(tab.read_bytes())), 2)
        m.uninstall(self.root)
        self.assertEqual(self.prefs.read_bytes(), self.orig)
        self.assertEqual(tab.read_bytes(), b'[{"command":"mine"}]')

    def test_no_clobber(self):
        (self.user / "CompactWindowFrame.py").write_text("custom")
        with self.assertRaises(ValueError):
            m.install(self.root, "full")
        self.assertEqual(self.prefs.read_bytes(), self.orig)

    def test_bad_path(self):
        for name in ("../x", "Packages/User/../../x", "license.sublime_license"):
            with self.assertRaises(ValueError):
                m.target(self.root, name)


class Frame(unittest.TestCase):
    def test_last_tab_in_folder_window(self):
        listener = frame.CompactWindowFrameEvents()
        view = MagicMock()
        window = view.window.return_value
        window.folders.return_value = ["project"]
        window.get_view_index.return_value = (0, 0)
        window.sheets.return_value = [view.sheet()]
        with patch.object(st, "set_timeout") as timer, patch.object(st, "load_settings") as prefs:
            prefs.return_value.get.return_value = True
            listener.on_pre_close(view)
            window.run_command.assert_not_called()
            check = timer.call_args.args[0]
            check()  # A tab still exists, possibly in another group.
            window.run_command.assert_not_called()
            window.sheets.return_value = []
            prefs.return_value.get.return_value = False
            check()
            window.run_command.assert_not_called()
            prefs.return_value.get.return_value = True
            check()
            window.run_command.assert_called_once_with("close_window")

    def test_panel_close_does_not_close_window(self):
        view = MagicMock()
        view.window.return_value.get_view_index.return_value = (-1, -1)
        view.window.return_value.sheets.return_value = [view.sheet()]
        with patch.object(st, "set_timeout") as timer:
            frame.CompactWindowFrameEvents().on_pre_close(view)
            timer.assert_not_called()

    def test_image_tab_and_close_all(self):
        listener = frame.CompactWindowFrameEvents()
        window = MagicMock()
        window.folders.return_value = ["project"]
        with patch.object(st, "load_settings") as prefs:
            prefs.return_value.get.return_value = True
            window.sheets.return_value = [MagicMock()]
            listener.on_post_window_command(window, "close_all", {})
            window.sheets.return_value = []
            listener.on_post_window_command(window, "close_panel", {})
            window.run_command.assert_not_called()
            listener.on_post_window_command(window, "close_by_index", {"group": 0, "index": 0})
            window.run_command.assert_called_once_with("close_window")

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_dark_frame_write_only_colors(self):
        writes = {}

        def record(hwnd, key, value, size):
            writes[key] = frame.c.cast(value, frame.c.POINTER(frame.wt.DWORD)).contents.value
            return 0

        saved = {}
        with (
            patch.object(frame, "attribute", side_effect=lambda h, k: 0 if k == 20 else None),
            patch.object(frame.dwm, "DwmSetWindowAttribute", side_effect=record),
        ):
            frame.paint_frame(1, saved)
            self.assertEqual(writes, frame.DARK_FRAME)
            writes.clear()
            frame.paint_frame(1, saved, restore=True)
            self.assertEqual(writes, {34: 0xFFFFFFFF, 35: 0xFFFFFFFF, 36: 0xFFFFFFFF})

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_preserve_newer_theme(self):
        with (
            patch.object(frame, "attribute", return_value=0x123456),
            patch.object(frame.dwm, "DwmSetWindowAttribute") as write,
        ):
            frame.paint_frame(1, {35: 0x112233}, restore=True)
            write.assert_not_called()

    def test_caption(self):
        self.assertEqual(frame.menu_label({"command": "copy"}), "Copy")
        self.assertEqual(frame.menu_label({"command": "copy", "caption": "复制"}), "复制")

    def test_theme_rules(self):
        rules = m.decode((ROOT / "preset/ayu-mirage.sublime-theme").read_bytes())
        for rule in rules:
            self.assertIn("mirage_frame_ready", rule["settings"])
            for value in rule.values():
                if isinstance(value, str) and value.startswith("User/"):
                    self.assertTrue((ROOT / "preset" / value[5:]).is_file())

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_frame_transitions(self):
        w = MagicMock()
        w.id.return_value = 8
        w.num_groups.return_value = 1
        proc = MagicMock(ready=False)
        proc.poll.return_value = None
        st.windows.return_value = [w]
        st.find_resources.return_value = ["Packages/ayu/ayu-mirage.sublime-theme"]
        with (
            patch.object(frame, "alive", True),
            patch.object(frame, "helpers", {8: proc}),
            patch.object(frame, "requested", return_value=True),
            patch.object(frame, "native") as native,
            patch.object(frame, "mark") as mark,
        ):
            frame.sync()
            native.assert_not_called()
            proc.ready = True
            frame.sync()
            mark.assert_called_with(True)
            native.assert_called_with(w, True)
            w.num_groups.return_value = 2
            frame.sync()
            mark.assert_called_with(False)
            proc.terminate.assert_called_once()
