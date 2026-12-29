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
    if sys.platform == "win32":
        caret = module(ROOT / "preset/MirageRoundEnd.py")
        prompt = module(ROOT / "preset/MirageSavePrompt.py")


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class Dialogs(unittest.TestCase):
    def dialog(self, title, actions, icon):
        ui = prompt.ui
        # Use real Win32 controls off the virtual desktop, without moving focus.
        x = ui.GetSystemMetrics(76) + ui.GetSystemMetrics(78) + 500
        hwnd = prompt.P(ui.CreateWindowExW(0x80, "#32770", title, 0x80000000,
                                          x, 100, 600, 300, None, None, None, None))
        self.assertTrue(hwnd)
        self.addCleanup(ui.DestroyWindow, hwnd)

        def child(kind, name, key, left, top, width, height, style=0):
            handle = prompt.P(ui.CreateWindowExW(0, kind, name, 0x50000000 | style,
                                                 left, top, width, height, hwnd, key, None, None))
            self.assertTrue(handle)
            return handle

        if icon:
            image = child("Static", "", 20, 16, 60, 32, 32, 3)
            ui.SendMessageW(image, 0x170, ui.LoadIconW(None, 32515), 0)
        text = ("QA.java has been modified, save changes?" if 6 in actions
                else "Failed to start LSP-jdtls\n\n--- Error: ---\nSSL: unexpected EOF")
        child("Static", text, 65535, 64 if icon else 16, 40, 490, 140)
        for index, key in enumerate(actions):
            child("Button", "OK", key, 160 + index * 130, 230, 110, 36, int(index == 0))
        ui.ShowWindow(hwnd, 4)
        return hwnd, x

    def test_dialog_surface_follows_native_move_without_timer(self):
        ui = prompt.ui
        for title, actions, icon in (("Save Changes?", (6, 7, 2), True),
                                     ("Sublime Text", (2,), False),
                                     ("Sublime Text", (1,), True)):
            with self.subTest(title=title, actions=actions):
                hwnd, x = self.dialog(title, actions, icon)
                painter = prompt.Painter(prompt.pid_of(hwnd))

                def move(delay):
                    painter.stop.set()
                    layer = prompt.P(ui.GetWindow(hwnd, 5))
                    self.assertTrue(ui.IsChild(hwnd, layer))
                    self.assertEqual(ui.GetWindowLongW(layer, -20) & 0x80020, 0x80020)
                    for delta in (0, 60, 15):
                        ui.SetWindowPos(hwnd, None, x + delta, 100 + delta, 0, 0, 0x15)
                        self.assertEqual(prompt.rect(layer, hwnd), (0, 0, 600, 300))
                    self.assertEqual(prompt.controls(hwnd, layer)[1], actions)

                with patch.object(prompt, "high_contrast", return_value=False), patch.object(
                    painter, "pump", side_effect=move
                ) as pump:
                    painter.paint(hwnd)
                    pump.assert_called_once()

    def test_unknown_question_and_high_contrast_keep_native_controls(self):
        hwnd, _ = self.dialog("Sublime Text", (1, 2), False)
        with self.assertRaises(ValueError):
            prompt.controls(hwnd, prompt.P())
        with patch.object(prompt, "high_contrast", return_value=True), patch.object(prompt, "draw") as draw:
            prompt.Painter(prompt.pid_of(hwnd)).paint(hwnd)
            draw.assert_not_called()

    def test_message_ready_before_first_show(self):
        hwnd, _ = self.dialog("Sublime Text", (2,), False)
        prompt.ui.ShowWindow(hwnd, 0)
        painter = prompt.Painter(prompt.pid_of(hwnd))
        with patch.object(prompt, "high_contrast", return_value=False), patch.object(
            prompt, "draw", wraps=prompt.draw
        ) as draw:
            def show(delay):
                self.assertTrue(draw.call_args.args[-1], "first frame still has no button")
                prompt.ui.ShowWindow(hwnd, 4)
                painter.stop.set()

            with patch.object(painter, "pump", side_effect=show):
                painter.paint(hwnd)

    def test_package_control_visible_before_hook_is_styled_without_another_event(self):
        ui = prompt.ui
        hwnd, _ = self.dialog("Sublime Text", (2,), False)
        body = "Package Control\r\n\r\nSublime Text needs to be restarted for installed or updated libraries to take effect."
        ui.SetWindowTextW(prompt.P(ui.GetDlgItem(hwnd, 65535)), body)
        painter = prompt.Painter(prompt.pid_of(hwnd))
        frames = []

        def first_wait(delay):
            layer = prompt.P(ui.GetWindow(hwnd, 5))
            frames.append((painter.current, ui.GetWindowLongW(layer, -20) & 0x80020))
            painter.stop.set()

        with (
            patch.object(ui, "SetThreadDpiAwarenessContext"),
            patch.object(prompt, "high_contrast", return_value=False),
            patch.object(prompt, "draw", wraps=prompt.draw) as draw,
            patch.object(painter, "pump", side_effect=first_wait),
        ):
            painter.run()
        self.assertEqual(frames, [(hwnd.value, 0x80020)])
        self.assertEqual(draw.call_args.args[3][1], body)
        self.assertEqual(len(draw.call_args.args[-1]), 1)

    def test_busy_editor_retries_reading_the_message_on_the_same_surface(self):
        hwnd, _ = self.dialog("Sublime Text", (2,), False)
        painter = prompt.Painter(prompt.pid_of(hwnd))
        original = prompt.label
        reads = []

        def read(child):
            reads.append(child.value)
            if len(reads) == 1:
                raise OSError("Dialog unavailable")
            return original(child)

        with (
            patch.object(prompt, "high_contrast", return_value=False),
            patch.object(prompt, "label", side_effect=read),
            patch.object(painter, "new_layer", wraps=painter.new_layer) as create,
            patch.object(painter, "pump", side_effect=lambda delay: painter.stop.set()),
        ):
            painter.paint(hwnd)
        self.assertEqual(reads, [prompt.ui.GetDlgItem(hwnd, key) for key in (65535, 65535, 2)])
        create.assert_called_once()

    def test_mouse_down_does_not_flash_the_hover_color_before_bm_setstate(self):
        hwnd, _ = self.dialog("Save Changes?", (6, 7, 2), True)
        painter = prompt.Painter(prompt.pid_of(hwnd))

        def cursor_on_cancel(ptr):
            point = prompt.C.cast(ptr, prompt.C.POINTER(prompt.W.POINT)).contents
            point.x, point.y = 445, 240
            return prompt.ui.ClientToScreen(hwnd, ptr)

        with (
            patch.object(prompt, "high_contrast", return_value=False),
            patch.object(prompt.ui, "GetCursorPos", side_effect=cursor_on_cancel),
            patch.object(prompt.ui, "GetAsyncKeyState", return_value=0x8000),
            patch.object(prompt, "draw", wraps=prompt.draw) as draw,
            patch.object(painter, "pump", side_effect=lambda ms: painter.stop.set()),
        ):
            painter.paint(hwnd)
            buttons = draw.call_args.args[-1]
            self.assertEqual([bool(b[2] & 4) for b in buttons], [False, False, True])

    def test_next_dialog_already_queued_during_close(self):
        first, _ = self.dialog("Sublime Text", (2,), False)
        second, _ = self.dialog("Save Changes?", (6, 7, 2), True)
        painter = prompt.Painter(prompt.pid_of(first))
        shown = []

        def wait_for_event(delay):
            self.assertIsNone(painter.pending, "idle wait before an already queued message")
            painter.pending = first

        def paint(hwnd):
            shown.append(hwnd.value)
            if hwnd == first:
                painter.pending = second
            else:
                painter.stop.set()

        with (
            patch.object(prompt.ui, "SetThreadDpiAwarenessContext"),
            patch.object(painter, "existing_prompt", return_value=None),
            patch.object(painter, "pump", side_effect=wait_for_event),
            patch.object(painter, "paint", side_effect=paint),
        ):
            painter.run()
        self.assertEqual(shown, [first.value, second.value])

    def test_hidden_surface_cleaned_up_after_close_not_during_it(self):
        hwnd, _ = self.dialog("Sublime Text", (2,), False)
        painter = prompt.Painter(prompt.pid_of(hwnd))
        active = []
        closing = []

        def pump(delay):
            if not painter.current:
                if active:
                    painter.stop.set()
                else:
                    painter.pending = hwnd
                return
            active.append(prompt.P(prompt.ui.GetWindow(hwnd, 5)))
            prompt.ui.ShowWindow(hwnd, 0)

        def paint(target):
            prompt.Painter.paint(painter, target)
            closing.append((bool(prompt.ui.IsWindow(active[0])), bool(prompt.ui.IsWindowVisible(active[0]))))

        with patch.object(prompt.ui, "SetThreadDpiAwarenessContext"), patch.object(
            prompt, "high_contrast", return_value=False
        ), patch.object(painter, "pump", side_effect=pump), patch.object(painter, "paint", side_effect=paint):
            painter.run()
        self.assertEqual(closing, [(True, False)])
        self.assertFalse(prompt.ui.IsWindow(active[0]))


@unittest.skipUnless(sys.platform == "win32", "Windows only")
class Caret(unittest.TestCase):
    def test_window_message_wakes_idle_caret(self):
        surface = caret.Surface()
        # Use an actual message queue. No focus change or real editor needed.
        surface.hwnd = caret.create(0, "STATIC", "", 0x80000000, 0, 0, 1, 1, None, None, None, None)
        self.assertTrue(surface.hwnd)
        try:
            surface.wake()
            # The timeout would return WAIT_TIMEOUT rather than WAIT_OBJECT_0.
            self.assertEqual(surface.wait(100), 0)
            message = caret.W.MSG()
            self.assertTrue(caret.peek(caret.C.byref(message), surface.hwnd, 0, 0, 1))
            self.assertEqual(message.message, 0)
        finally:
            caret.destroy(surface.hwnd)

    def test_disabled_caret_stops_worker_and_pending_watch(self):
        prefs = {"mirage_round_end": False}
        view = MagicMock()
        win = view.window.return_value
        win.active_view.return_value = view
        view.settings.return_value = prefs
        view.style.return_value = {"block_caret": "#ced0d600"}
        view.element.return_value = None
        view.overwrite_status.return_value = view.is_read_only.return_value = False
        with patch.object(caret, "sublime") as api, patch.object(caret, "Surface") as surface:
            api.active_window.return_value = win
            surface.return_value.ready = False
            try:
                caret.plugin_loaded()
                surface.assert_not_called()
                api.set_timeout.assert_not_called()
                refresh = api.load_settings.return_value.add_on_change.call_args.args[1]
                prefs["mirage_round_end"] = True
                refresh()
                surface.return_value.start.assert_called_once()
                check = api.set_timeout.call_args.args[0]
                prefs["mirage_round_end"] = False
                refresh()
                self.assertIsNone(caret.worker)
                self.assertTrue(surface.return_value.done)
                api.set_timeout.reset_mock()
                check()
                api.set_timeout.assert_not_called()
            finally:
                caret.plugin_unloaded()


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

    def test_limit_includes_skipped_candidates(self):
        with patch.object(b, "MAX_MARKS", 4):
            self.assertEqual(self.colors("([])"), [(0, 0), (1, 0), (2, 0), (3, 0)])
            self.assertEqual(self.colors("中([])]", self.fail), [])
            self.assertIsNone(b.pairs("()" * 9, self.fail, lambda: True))

    def test_sparse_unicode_positions(self):
        src = "中" * 60000 + "[🌲({})]"
        self.assertEqual(self.colors(src), [(60000 + i, 0) for i in (0, 2, 3, 4, 5, 6)])
        self.assertEqual(self.colors("a" * 60000), [])

    def test_colorize_uses_one_scope_list_and_keeps_comment_boundaries(self):
        source = '(")")/* ( */[]' * 250
        view = MagicMock()
        view.id.return_value = 71
        view.is_loading.return_value = False
        view.element.return_value = None
        view.size.return_value = len(source)
        view.substr.return_value = source
        view.settings.return_value = {"color_scheme": "ayu-mirage.sublime-color-scheme"}
        view.match_selector.side_effect = lambda pos, _: self.fail("per-bracket scope query at %d" % pos)
        spans = [(1, 4), (5, 12)]
        view.find_by_selector.return_value = [
            SimpleNamespace(a=i + a, b=i + end) for i in range(0, len(source), 14) for a, end in spans
        ]
        stamp = object()
        with (
            patch.object(b, "sublime") as api, patch.object(b, "active", True),
            patch.object(b, "pending", {71: stamp}), patch.object(b, "rendered", {}),
        ):
            api.Region.side_effect = lambda a, end: (a, end)
            api.set_timeout.side_effect = lambda callback: callback()
            b.colorize(view, stamp)
        expected = [(i + pos, i + pos + 1) for i in range(0, len(source), 14) for pos in (0, 4, 12, 13)]
        self.assertEqual(view.add_regions.call_args.args[1], expected)
        view.find_by_selector.assert_called_once_with(b.SKIP)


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

    def test_light_profile_cycle(self):
        original = self.pc.read_bytes()
        m.install(self.root, "light")
        prefs = m.decode(self.prefs.read_bytes())
        self.assertTrue(prefs["word_wrap"] and prefs["indent_subsequent_lines"])
        self.assertEqual(prefs["indent_guide_options"], ["draw_normal", "draw_active_single"])
        self.assertEqual((prefs["line_padding_top"], prefs["line_padding_bottom"]), (1, 1))
        self.assertFalse(prefs["auto_complete"])
        self.assertTrue(prefs["close_windows_when_empty"])
        self.assertNotIn("match_brackets", prefs)
        self.assertEqual(m.decode(self.pc.read_bytes())["installed_packages"],
                         ["custom", "ayu", "A File Icon", "LocalizedMenu"])
        self.assertEqual(prefs["fallback_encoding"], "Chinese (GB18030)")
        self.assertFalse(list(self.user.glob("LSP*")))
        self.assertFalse((self.user / "MirageEnvironment.py").exists())
        bindings = m.decode((self.user / m.KEYS).read_bytes())
        self.assertIn({"keys": ["ctrl+alt+l"], "command": "mirage_format"}, bindings)
        self.assertIn({"keys": ["f12"], "command": "mirage_goto_definition"}, bindings)
        m.maintain(self.root, "full")
        self.assertTrue((self.user / "MirageEnvironment.py").exists())
        m.maintain(self.root, "light")
        self.assertFalse((self.user / "MirageEnvironment.py").exists())
        self.assertNotIn("LSP", m.decode(self.pc.read_bytes())["installed_packages"])
        m.maintain(self.root, "appearance")
        self.assertNotIn("word_wrap", m.decode(self.prefs.read_bytes()))
        m.uninstall(self.root)
        self.assertEqual(self.pc.read_bytes(), original)
        self.assertEqual(self.prefs.read_bytes(), self.orig)

    def test_merge_disabled_packages_added_after_full_install(self):
        m.install(self.root, "full")
        prefs = m.decode(self.prefs.read_bytes())
        self.assertNotIn("ignored_packages", prefs)
        prefs["ignored_packages"] = ["Vintage"]
        self.prefs.write_bytes(m.dump(prefs))
        m.maintain(self.root, "light")
        ignored = m.decode(self.prefs.read_bytes())["ignored_packages"]
        self.assertEqual(set(ignored), {"Vintage", *m.FULL})
        m.maintain(self.root, "full")
        self.assertEqual(m.decode(self.prefs.read_bytes())["ignored_packages"], ["Vintage"])

    def test_disable_only_mirage_lsp_packages(self):
        self.pc.write_bytes(m.dump({"installed_packages": ["LSP", "LSP-css", "personal"]}))
        self.prefs.write_bytes(m.dump({"ignored_packages": ["Vintage"]}))
        m.install(self.root, "full")
        m.maintain(self.root, "light")
        for _ in range(2):
            ignored = m.decode(self.prefs.read_bytes())["ignored_packages"]
            self.assertTrue({"Vintage", "LSP-pyright", "LSP-ruff"}.issubset(ignored))
            self.assertTrue(set(ignored).isdisjoint({"LSP", "LSP-css", "personal"}))
            m.maintain(self.root, "light")
        m.maintain(self.root, "full")
        self.assertEqual(m.decode(self.prefs.read_bytes())["ignored_packages"], ["Vintage"])
        m.uninstall(self.root)
        self.assertEqual(m.decode(self.prefs.read_bytes())["ignored_packages"], ["Vintage"])

    def test_light_preserves_custom_chords(self):
        keys = self.user / m.KEYS
        personal = [{"keys": ["alt+ctrl+l"], "command": "my_format"},
                    {"keys": ["f12"], "command": "my_jump"}]
        keys.write_bytes(m.dump(personal))
        m.install(self.root, "light")
        bindings = m.decode(keys.read_bytes())
        self.assertEqual(bindings[:2], personal)
        self.assertNotIn("mirage_format", [x["command"] for x in bindings])
        self.assertEqual([x for x in bindings if x["keys"] == ["f12"]], personal[1:])

    def test_mouse_and_navigation_shortcuts(self):
        mouse = self.user / "Default (Windows).sublime-mousemap"
        personal = [{"button": "button4", "modifiers": [], "command": "personal"}]
        mouse.write_bytes(m.dump(personal))
        m.install(self.root, "light")
        shortcuts = m.decode(mouse.read_bytes())
        self.assertEqual([s for s in shortcuts if s["button"] == "button4"], personal)
        self.assertIn("jump_forward", [s["command"] for s in shortcuts])
        bindings = m.decode((self.user / m.KEYS).read_bytes())
        self.assertIn({"keys": ["ctrl+b"], "command": "mirage_goto_definition"}, bindings)
        m.maintain(self.root, "appearance")
        self.assertEqual(m.decode(mouse.read_bytes()), personal)

    def test_context_keeps_appearance_native(self):
        view = MagicMock()
        view.file_name.return_value = "file.py"
        view.is_read_only.return_value = False
        view.substr.return_value = "hello"
        nodes = [{"command": "goto_definition"}, {"command": "copy"}]
        with patch.object(frame, "menu_source", return_value=nodes):
            for reading in (True, False):
                with patch.object(st, "load_settings", return_value={"reading": reading}):
                    _, cmds = frame.context_tree(MagicMock(), view, {"x": 1, "y": 2})
                    names = [k for k, _ in cmds.values()]
                    self.assertEqual("mirage_format" in names, reading)
                    self.assertEqual("mirage_goto_definition" in names, reading)
                    self.assertEqual("goto_definition" in names, not reading)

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
                self.assertEqual(prefs["hot_exit"], "disabled" if mode == "full" else "always")
                self.assertIs(prefs["hot_exit_projects"], mode != "full")
                self.assertIs(prefs["close_windows_when_empty"], mode == "full")
                m.uninstall(self.root)
                self.assertEqual(self.prefs.read_bytes(), original)

    def test_legacy_upgrade_and_switch(self):
        m.install(self.root, "full")
        backup = self.root / m.STATE
        (backup / "profile.txt").unlink()
        java = self.user / "LSP-jdtls.sublime-settings"
        old = m.decode(java.read_bytes())
        old["disabled_capabilities"]["definitionProvider"] = True
        raw = m.dump(old)
        java.write_bytes(raw)
        (backup / "applied" / m.USER / java.name).write_bytes(raw)
        manifest = m.decode((backup / "manifest.json").read_bytes())
        manifest[str(m.USER / java.name)]["after"] = m.hashlib.sha256(raw).hexdigest()
        (backup / "manifest.json").write_bytes(m.dump(manifest))
        prefs = m.decode(self.prefs.read_bytes())
        prefs.update(font_size=20, custom="keep", word_wrap=False)
        self.prefs.write_bytes(m.dump(prefs))
        m.maintain(self.root, "full")
        self.assertFalse(m.decode(java.read_bytes())["disabled_capabilities"]["definitionProvider"])
        m.maintain(self.root, "full")
        self.assertEqual(m.decode(self.prefs.read_bytes())["font_size"], 20)
        self.assertFalse(m.decode(self.prefs.read_bytes())["word_wrap"])
        m.maintain(self.root, "appearance")
        self.assertFalse(java.exists())
        self.assertNotIn("hot_exit", m.decode(self.prefs.read_bytes()))
        self.assertTrue((self.user / "CompactWindowFrame.py").exists())
        m.uninstall(self.root)
        self.assertEqual(m.decode(self.prefs.read_bytes()), dict(m.decode(self.orig), font_size=20,
                                                                custom="keep", word_wrap=False))

    def test_switch_roundtrip_and_repair(self):
        m.install(self.root, "appearance")
        plugin = self.user / "CompactWindowFrame.py"
        plugin.unlink()
        m.maintain(self.root, "full")
        self.assertTrue(plugin.exists())
        full_files = ["MirageJdtls.py", "MirageEnvironment.py", "MirageEnvironment.sublime-commands",
                      "CompactFrameSupport/mirage_wsl.py", "CompactFrameSupport/Main.sublime-menu"]
        for name in full_files:
            self.assertTrue((self.user / name).is_file(), name)
        m.maintain(self.root, "appearance")
        for name in full_files:
            self.assertFalse((self.user / name).exists(), name)
        m.uninstall(self.root)
        self.assertEqual(self.prefs.read_bytes(), self.orig)

    def test_update_rollback_on_write_failure(self):
        m.install(self.root, "appearance")
        def snapshot():
            return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        before = snapshot()
        write = m.atomic
        def fail(path, data):
            if path == self.prefs and data and b'word_wrap' in data:
                raise OSError("simulated failure")
            write(path, data)
        with patch.object(m, "atomic", side_effect=fail), self.assertRaises(OSError):
            m.maintain(self.root, "full")
        self.assertEqual(before, snapshot())

    def test_maintenance_protects_files_and_newer_versions(self):
        m.install(self.root, "full")
        plugin = self.user / "CompactWindowFrame.py"
        plugin.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "Custom file"):
            m.maintain(self.root, "appearance")
        self.assertEqual(plugin.read_bytes(), b"local")
        (self.root / m.STATE / "profile.txt").write_text("9.0.0 full")
        with self.assertRaisesRegex(ValueError, "newer"):
            m.maintain(self.root, "full")

    def test_legacy_appearance_restores_session_preferences(self):
        self.prefs.write_bytes(m.dump({"hot_exit": "always", "close_windows_when_empty": False}))
        m.install(self.root, "appearance")
        backup = self.root / m.STATE
        (backup / "profile.txt").unlink()
        prefs = m.decode(self.prefs.read_bytes())
        prefs.update(hot_exit="disabled", hot_exit_projects=False, close_windows_when_empty=True)
        raw = m.dump(prefs)
        self.prefs.write_bytes(raw)
        (backup / "applied" / m.USER / m.PREFS).write_bytes(raw)
        manifest = m.decode((backup / "manifest.json").read_bytes())
        manifest[str(m.USER / m.PREFS)]["after"] = m.hashlib.sha256(raw).hexdigest()
        (backup / "manifest.json").write_bytes(m.dump(manifest))
        prefs["font_size"] = 19
        self.prefs.write_bytes(m.dump(prefs))
        m.maintain(self.root, "appearance")
        result = m.decode(self.prefs.read_bytes())
        self.assertEqual(result["hot_exit"], "always")
        self.assertFalse(result["close_windows_when_empty"])
        self.assertNotIn("hot_exit_projects", result)
        self.assertEqual(result["font_size"], 19)
        self.assertFalse(m.decode((self.user / "MirageWindow.sublime-settings").read_bytes())["close_folder_on_last_tab"])

    def test_new_key_conflict_during_switch(self):
        m.install(self.root, "appearance")
        keys = self.user / m.KEYS
        custom = {"keys": ["alt+/"], "command": "custom"}
        keys.write_bytes(m.dump(m.decode(keys.read_bytes()) + [custom]))
        m.maintain(self.root, "full")
        bindings = m.decode(keys.read_bytes())
        self.assertIn(custom, bindings)
        self.assertNotIn("auto_complete", [item["command"] for item in bindings])
        m.uninstall(self.root)
        self.assertEqual(m.decode(keys.read_bytes()), [custom])

    def test_launcher_refresh_obeys_recorded_hash(self):
        folder = self.root / "MirageLauncher"
        folder.mkdir()
        exe = folder / "MirageOpen.exe"
        state = folder / "state.json"
        exe.write_bytes(b"old")
        info = {"sha256": m.hashlib.sha256(b"old").hexdigest(), "command": "keep", "before": "original"}
        state.write_bytes(m.dump(info))
        args = (self.root, {str(m.USER / "MirageLauncher.py"): {}}, {"starter": (None, b"new", False)}, "starter")
        changes = {}
        m.refresh_launcher(*args, changes)
        self.assertEqual(changes[exe], (b"old", b"new"))
        self.assertEqual(m.decode(changes[state][1]), dict(info, sha256=m.hashlib.sha256(b"new").hexdigest()))
        exe.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "Custom file"):
            m.refresh_launcher(*args, {})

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
        self.assertIn({"keys": ["ctrl+alt+l"], "command": "mirage_format"}, bindings)
        self.assertIn({"keys": ["f12"], "command": "mirage_goto_definition"}, bindings)
        self.assertIn({"keys": ["alt+/"], "command": "auto_complete",
                       "args": {"disable_auto_insert": True}}, bindings)
        prefs = m.decode(self.prefs.read_bytes())
        self.assertIs(prefs["auto_complete"], False)
        self.assertIs(prefs["auto_complete_include_snippets_when_typing"], False)
        for path in self.user.glob("LSP-*.sublime-settings"):
            caps = m.decode(path.read_bytes())["disabled_capabilities"]
            self.assertIs(caps["definitionProvider"], False)
            self.assertIs(caps["referencesProvider"], False)
            for provider in ("renameProvider", "hoverProvider", "diagnosticProvider"):
                self.assertIs(caps[provider], True)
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
                             ("ctrl+alt+shift+t", "mirage_format")):
            with self.subTest(chord=chord):
                original = m.dump([{"keys": [chord], "command": "mine"}])
                keys.write_bytes(original)
                m.install(self.root, "full")
                commands = [b["command"] for b in m.decode(keys.read_bytes())]
                self.assertEqual(commands[:3], ["mine", added, "auto_complete"])
                self.assertEqual(sum(set(b["keys"][0].split("+")) == set(chord.split("+"))
                                     for b in m.decode(keys.read_bytes())), 1)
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
            self.assertEqual((self.user / "MirageJdtls.py").is_file(), mode == "full")
            self.assertEqual(prefs["caret_style"], "smooth")
            for name in ("MirageSavePrompt.py", "MirageRoundEnd.py", "MirageLauncher.py",
                         "CompactFrameSupport/MirageOpen.cs", "CompactFrameSupport/launcher.py"):
                self.assertTrue((self.user / name).is_file(), name)
            self.assertFalse((self.root / "MirageLauncher").exists())
            m.uninstall(self.root)
            self.assertFalse((self.user / "MirageJdtls.py").exists())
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

    def test_rollback_ignores_unwritten_concurrent_changes(self):
        real = m.atomic
        external = b'{"font_size":16, "custom":true}'

        def change_during_install(path, data):
            if path == self.pc:
                self.prefs.write_bytes(external)
            real(path, data)

        before = self.pc.read_bytes()
        with patch.object(m, "atomic", side_effect=change_during_install):
            with self.assertRaisesRegex(ValueError, "Changed during installation"):
                m.install(self.root, "full")
        self.assertEqual(self.prefs.read_bytes(), external)
        self.assertEqual(self.pc.read_bytes(), before)
        self.assertFalse((self.root / m.STATE).exists())

    def test_backup_failure_leaves_no_partial_backup(self):
        with patch.object(m, "atomic", side_effect=OSError("disk full")), self.assertRaises(OSError):
            m.install(self.root, "full")
        self.assertFalse(list(self.root.glob(m.STATE + "*")))
        self.assertEqual(self.prefs.read_bytes(), self.orig)

    def test_invalid_package_control_has_clear_error(self):
        self.pc.write_bytes(b"[]")
        with self.assertRaisesRegex(ValueError, "Package Control"):
            m.install(self.root, "full")

    def test_settings_plan_uses_single_snapshot(self):
        real = m.read
        reads = []

        def count(path):
            reads.append(path)
            return real(path)

        with patch.object(m, "read", side_effect=count):
            plan = m.prepare(self.root, "full")
        self.assertEqual(reads.count(self.pc), 1)
        self.assertEqual(reads.count(self.prefs), 1)
        self.assertEqual(plan[str(m.USER / m.PREFS)][0], self.orig)
        for lang in ("json", "typescript"):
            data = plan[str(m.USER / ("LSP-" + lang + ".sublime-settings"))][1]
            self.assertEqual("completionProvider" in m.decode(data)["disabled_capabilities"], lang == "json")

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
    def setUp(self):
        frame.menu_cache.clear()

    def test_menu_reuses_unchanged_resources_and_reloads_translations(self):
        with patch.object(frame, "sublime") as api, patch.object(frame.time, "monotonic", return_value=0) as now:
            api.find_resources.return_value = ["Default", "Localized"]
            sources = {"Default": "Open", "Localized": "打开"}
            api.load_resource.side_effect = sources.__getitem__
            api.decode_value.side_effect = lambda text: [{"id": "open", "caption": text}]
            self.assertEqual(frame.menu_source()[0]["caption"], "打开")
            self.assertEqual(frame.menu_source()[0]["caption"], "打开")
            self.assertEqual(api.decode_value.call_count, 2)
            self.assertEqual(api.load_resource.call_count, 2)
            sources["Localized"] = "開啟"
            view = MagicMock()
            view.file_name.return_value = "Main.sublime-menu"
            frame.CompactWindowFrameEvents().on_post_save(view)
            self.assertEqual(frame.menu_source()[0]["caption"], "開啟")
            api.find_resources.return_value = ["Default"]
            now.return_value = 2
            self.assertEqual(frame.menu_source()[0]["caption"], "Open")

    def test_repository_cache_is_short_and_directory_specific(self):
        with patch.object(frame, "last_repo", None), patch.object(frame.time, "monotonic", return_value=0) as now:
            with TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / ".git").mkdir()
                self.assertTrue(frame.in_repository(str(root / "file")))
                (root / ".git").rmdir()
                self.assertTrue(frame.in_repository(str(root / "another")))
                now.return_value = 3
                self.assertFalse(frame.in_repository(str(root / "another")))
                (root / ".git").mkdir()
                self.assertTrue(frame.in_repository(str(root / "subdir" / "file")))
                self.assertFalse(frame.in_repository(None))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_acknowledge_only_after_frame_is_applied(self):
        with (
            patch.object(frame, "api") as api,
            patch.object(frame, "alive", True),
            patch.object(frame, "desired", {42: True}),
            patch.object(frame, "get_style", return_value=frame.CAPTION | frame.RESIZABLE),
            patch.object(frame, "set_style", return_value=1),
            patch.object(frame, "update_frame", side_effect=[False, True]),
        ):
            api.GetPropW.return_value = 2
            frame.change_frame(42, True)
            api.SetPropW.assert_not_called()
            frame.change_frame(42, True)
            self.assertEqual(api.SetPropW.call_args.args[1:], (frame.FRAME_READY, 1))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_launcher_recovery_preserves_unrelated_styles(self):
        with (
            patch.object(frame, "api") as api,
            patch.object(frame, "get_style", return_value=0x80080),
            patch.object(frame, "set_style") as style,
            patch.object(frame.dwm, "DwmSetWindowAttribute") as dwm,
        ):
            api.GetPropW.side_effect = [0, 1, 2, 0]
            frame.recover_launcher(42)
            style.assert_not_called()
            api.RemovePropW.assert_not_called()
            frame.recover_launcher(42)
            dwm.assert_not_called()
            style.assert_called_once_with(42, -20, 0x80)
            api.RemovePropW.reset_mock()
            frame.recover_launcher(42)
            self.assertEqual([call.args[1] for call in dwm.call_args_list], [2, 3])
            self.assertEqual([call.args[1] for call in api.RemovePropW.call_args_list],
                             [frame.STARTING, frame.FRAME_READY])
            self.assertEqual(api.SetLayeredWindowAttributes.call_args.args[1:], (0, 255, 2))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_launcher_recovery_restores_deferred_taskbar_button(self):
        with (
            patch.object(frame, "api") as api,
            patch.object(frame, "get_style", return_value=0x80190),
            patch.object(frame, "set_style") as style,
            patch.object(frame, "update_frame", return_value=True) as update,
            patch.object(frame.dwm, "DwmSetWindowAttribute"),
        ):
            api.GetPropW.side_effect = [2, 1]
            frame.recover_launcher(42)
            style.assert_called_once_with(42, -20, 0x110)
            self.assertEqual([c.args[-1] for c in update.call_args_list], [0x97, 0x57])
            self.assertEqual([c.args[1] for c in api.RemovePropW.call_args_list],
                             [frame.DEFERRED_TAB, frame.STARTING, frame.FRAME_READY])

    def test_menu_order_and_localized_children(self):
        first = {"id": "file", "children": [{"id": "a", "caption": "Open"}, {"command": "save"}]}
        second = {"id": "file", "children": [{"id": "a", "caption": "打开"}, {"command": "save"}]}
        with patch.object(frame, "sublime") as api:
            api.find_resources.return_value = ["base", "override"]
            api.decode_value.side_effect = [[first, {"caption": "-"}], [second, {"platform": "Linux"}]]
            menu = frame.menu_source()
        self.assertEqual(menu, [
            {"id": "file", "children": [{"id": "a", "caption": "打开"}, {"command": "save"}, {"command": "save"}]},
            {"caption": "-"},
        ])

    def test_empty_submenu_does_not_edit_previous_mnemonic(self):
        entries = [{"caption": "第一项(A)", "command": "first"},
                   {"caption": "空菜单", "mnemonic": "A", "children": []}]
        with patch.object(frame, "menu_source", return_value=entries):
            rows, _ = frame.popup_tree(MagicMock())
        self.assertEqual(rows[0][0], "第一项(A)")

    def test_file_types_read_active_syntax_once(self):
        window = MagicMock()
        syntax = SimpleNamespace(name="C", path="C.sublime-syntax", hidden=False)
        window.active_view.return_value.syntax.return_value = syntax
        with (
            patch.object(frame, "sublime") as api,
            patch.object(frame, "menu_source", return_value=[{"command": "$file_types"}]),
        ):
            api.list_syntaxes.return_value = [syntax, SimpleNamespace(name="B", path="b", hidden=False)]
            rows, _ = frame.popup_tree(window)
        self.assertEqual([r[2] for r in rows], [False, True])
        window.active_view.return_value.syntax.assert_called_once_with()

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
    def test_mirage_window_icons_are_reversible(self):
        hwnd = caret.create(0, "STATIC", "", 0x00CF0000, 0, 0, 1, 1, None, None, None, None)
        self.assertTrue(hwnd)
        try:
            before = [frame.icon_message(hwnd, k) for k in (0, 1)]
            icons = frame.set_icons(hwnd)
            self.assertEqual(set(icons), {0, 1})
            self.assertEqual(frame.api.GetPropW(hwnd, "SublimeMirage.IconsReady.v1"), 1)
            for kind in icons:
                self.assertEqual(frame.icon_message(hwnd, kind), icons[kind][0])
            frame.restore_icons(hwnd, icons)
            self.assertFalse(frame.api.GetPropW(hwnd, "SublimeMirage.IconsReady.v1"))
            self.assertEqual([frame.icon_message(hwnd, k) for k in (0, 1)], before)
        finally:
            caret.destroy(hwnd)

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_partial_icons_do_not_release_taskbar(self):
        hwnd = caret.create(0, "STATIC", "", 0x00CF0000, 0, 0, 1, 1, None, None, None, None)
        self.assertTrue(hwnd)
        try:
            load = frame.api.LoadImageW
            with patch.object(frame.api, "LoadImageW", side_effect=lambda *a: load(*a) if a[3] > 24 else 0):
                with patch.object(frame.api, "GetDpiForWindow", return_value=96):
                    icons = frame.set_icons(hwnd)
            try:
                self.assertEqual(set(icons), {1})
                self.assertFalse(frame.api.GetPropW(hwnd, "SublimeMirage.IconsReady.v1"))
            finally:
                frame.restore_icons(hwnd, icons)
        finally:
            caret.destroy(hwnd)

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_window_does_not_restore_expired_launcher_icons(self):
        hwnd = caret.create(0, "STATIC", "", 0x00CF0000, 0, 0, 1, 1, None, None, None, None)
        self.assertTrue(hwnd)
        try:
            temporary = frame.set_icons(hwnd)
            for kind, (handle, _) in temporary.items():
                self.assertTrue(frame.api.SetPropW(
                    hwnd, "SublimeMirage.StartIcon.v1." + str(kind), frame.wt.HICON(handle)
                ))
            active = frame.set_icons(hwnd)
            for kind in temporary:
                frame.api.RemovePropW(hwnd, "SublimeMirage.StartIcon.v1." + str(kind))
            frame.restore_icons(None, temporary)
            self.assertEqual([frame.icon_message(hwnd, k) for k in (0, 1)], [active[k][0] for k in (0, 1)])
            frame.restore_icons(hwnd, active)
            self.assertEqual([frame.icon_message(hwnd, k) for k in (0, 1)], [0, 0])
        finally:
            caret.destroy(hwnd)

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
