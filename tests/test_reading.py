"""Exercise the reading plugins against an in-memory Sublime view."""
import importlib.util
import sys
import unittest
from collections import namedtuple
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

PRESET = Path(__file__).resolve().parents[1] / "preset"


class Region(namedtuple("Region", "a b")):
    def size(self):
        return abs(self.b - self.a)

    def begin(self):
        return min(self)


class Selection(list):
    add = list.append


class Settings(dict):
    set = dict.__setitem__

    def erase(self, key):
        self.pop(key, None)


def plugin(name):
    api = MagicMock()
    api.Region.side_effect = lambda a, b=None: Region(a, a if b is None else b)
    api.set_timeout.side_effect = api.set_timeout_async.side_effect = lambda fn, delay=0: fn()
    base = SimpleNamespace(EventListener=object, TextCommand=object, WindowCommand=object)
    spec = importlib.util.spec_from_file_location(name, PRESET / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, sublime=api, sublime_plugin=base):
        spec.loader.exec_module(module)
    return module


def document(text, name="test.py", caret=0):
    view = MagicMock()
    view.id.return_value = 1
    view.settings.return_value = Settings(match_brackets=True, color_scheme="ayu-mirage.sublime-color-scheme")
    view.substr.side_effect = lambda region: text[region.a:region.b]
    view.size.return_value = len(text)
    view.file_name.return_value = name
    view.element.return_value = None
    view.sheet.return_value.is_transient.return_value = False
    view.buffer.return_value.views.return_value = [view]
    view.is_loading.return_value = False
    view.sel.return_value = Selection([Region(caret, caret)])
    view.match_selector.return_value = False
    view.find_by_selector.return_value = []
    view.change_count.return_value = 0
    view.regions = {}
    view.add_regions.side_effect = lambda key, spans, scope, icon, flags: view.regions.update({key: spans})
    view.erase_regions.side_effect = lambda key: view.regions.pop(key, None)
    return view


class Decorations(unittest.TestCase):
    def setUp(self):
        self.plugin = plugin("BracketDepthColors")
        self.plugin.plugin_loaded()
        self.listener = self.plugin.BracketDepthColorsListener()

    def test_focus_moves_without_rescanning_or_marking_distant_errors(self):
        view = document("f([x]) ]", caret=2)
        self.listener.on_load(view)
        self.assertEqual(view.regions.get("mirage.pair"), [(2, 3), (4, 5)])
        self.assertNotIn("mirage.unmatched", view.regions)
        view.sel()[0] = Region(8, 8)
        self.listener.on_selection_modified(view)
        self.assertNotIn("mirage.pair", view.regions)
        self.assertEqual(view.regions.get("mirage.unmatched"), [(7, 8)])
        view.sel()[0] = Region(0, 0)
        self.listener.on_selection_modified(view)
        self.assertNotIn("mirage.unmatched", view.regions)
        self.assertEqual(view.substr.call_count, 1)

    def test_markers_require_comment_scope_and_whole_words(self):
        view = document('"TODO (" # NOTE TODO FIXME FIXMES', caret=6)
        view.find_by_selector.return_value = [Region(0, 8), Region(9, 33)]
        view.match_selector.side_effect = lambda point, selector: point >= 9 and selector == "comment"
        self.listener.on_load(view)
        self.assertNotIn("mirage.unmatched", view.regions)
        self.assertEqual(view.regions.get("mirage.comment.tag"), [(11, 15), (16, 20), (21, 26)])

    def test_candidate_limit_releases_native_matching_and_old_overlays(self):
        view = document("([])")
        self.listener.on_load(view)
        self.assertFalse(view.settings().get("match_brackets", True))
        view.change_count.return_value += 1
        with patch.object(self.plugin, "MAX_MARKS", 2):
            self.listener.on_modified(view)
        self.assertTrue(view.settings().get("match_brackets", True))
        self.assertEqual(view.regions, {})

    def test_giant_buffer_skips_all_text_and_scope_queries(self):
        view = document("")
        view.size.return_value = 100 * 1024 * 1024
        self.listener.on_load(view)
        view.substr.assert_not_called()
        view.find_by_selector.assert_not_called()
        view.line.assert_not_called()

    def test_reactivation_reuses_line_and_scope_checks(self):
        view = document("([])\n" * 27000)
        view.line.return_value = Region(0, 4)
        self.listener.on_load(view)
        view.line.reset_mock()
        self.listener.on_activated(view)
        view.line.assert_not_called()
        self.assertEqual(view.substr.call_count, 1)

    def test_edited_buffer_rebuilds_shifted_focus_regions(self):
        view = document("(a)")
        self.listener.on_load(view)
        # Sublime may move or remove a region when it replaces the text.
        view.regions.pop("mirage.pair")
        view.change_count.return_value += 1
        self.listener.on_modified(view)
        self.assertEqual(view.regions.get("mirage.pair"), [(0, 1), (2, 3)])

    def test_minified_long_line_does_not_build_a_pair_map(self):
        view = document("")
        view.size.return_value = 310000
        view.line.return_value = Region(10000, 270000)
        self.listener.on_load(view)
        view.substr.assert_not_called()


class Reading(unittest.TestCase):
    def setUp(self):
        self.plugin = plugin("MirageReading")
        self.listener = self.plugin.MirageReadingListener()

    def test_close_resets_remembered_position_without_hijacking_explicit_jump(self):
        view = document("a\nb\nc", caret=4)
        self.listener.on_load(view)
        self.assertEqual(view.sel(), [(4, 4)])
        view.set_viewport_position.assert_not_called()
        self.listener.on_pre_close(view)
        self.assertEqual(view.sel(), [(0, 0)])
        view.set_viewport_position.assert_called_once_with((0, 0), False)

    def test_transient_previews_leave_the_selection_untouched(self):
        view = document("a\nb", caret=2)
        view.sheet().is_transient.return_value = True
        self.listener.on_pre_close(view)
        self.assertEqual(view.sel(), [(2, 2)])

    def test_sidebar_defaults_to_hidden_and_remembers_explicit_toggle(self):
        prefs = Settings()
        self.plugin.sublime.load_settings.return_value = prefs
        window = MagicMock()
        self.listener.on_new_window(window)
        self.assertFalse(window.set_sidebar_visible.call_args.args[0])
        window.is_sidebar_visible.return_value = True
        self.listener.on_post_window_command(window, "toggle_side_bar", {})
        self.listener.on_new_window(window)
        self.assertTrue(window.set_sidebar_visible.call_args.args[0])

    def test_only_tables_and_logs_opt_out_of_normal_wrapping(self):
        for suffix in (".LOG", ".csv", ".tsv", ".java", ".json", ".md"):
            view = document("hello", "a" + suffix)
            self.listener.on_load(view)
            self.assertEqual(view.settings().get("word_wrap", True), suffix in (".java", ".json", ".md"))

    def test_wrap_guard_uses_line_bounds_without_reading_full_buffer(self):
        view = document("")
        view.size.return_value = 230000
        view.line.side_effect = lambda pos: Region(0, 80000) if pos < 80000 else Region(80001, 230000)
        self.listener.on_load(view)
        self.assertFalse(view.settings().get("word_wrap", True))
        view.substr.assert_not_called()

    def test_giant_files_disable_costly_matching_without_line_probes(self):
        view = document("")
        view.size.return_value = 100 * 1024 * 1024
        self.listener.on_load(view)
        self.assertFalse(view.settings().get("word_wrap", True))
        self.assertFalse(view.settings().get("match_brackets", True))
        view.line.assert_not_called()
        view.substr.assert_not_called()

    def definition(self, offsets):
        view = document("call()\ncall()\ncall()", caret=15)
        view.word.return_value = Region(14, 18)
        view.symbol_regions.return_value = [
            SimpleNamespace(name="call()", region=Region(i, i + 4)) for i in offsets
        ]
        view.rowcol.side_effect = lambda pos: divmod(pos, 7)
        cmd = self.plugin.MirageGotoDefinitionCommand()
        cmd.view = view
        cmd.run(None)
        return view

    def test_single_definition_records_jump_back(self):
        view = self.definition([0])
        self.assertEqual(view.sel(), [(0, 0)])
        view.run_command.assert_any_call("add_jump_record", {"selection": 15})

    def test_duplicates_wait_for_choice_and_reject_stale_target(self):
        view = self.definition([0, 7])
        select = view.window().show_quick_panel.call_args.args[1]
        self.assertEqual(view.sel(), [(15, 15)])
        select(-1)
        self.assertEqual(view.sel(), [(15, 15)])
        select(1)
        self.assertEqual(view.sel(), [(7, 7)])
        view.change_count.return_value += 1
        select(0)
        self.assertEqual(view.sel(), [(7, 7)])

    def test_no_definition_visible_even_with_status_bar_hidden(self):
        view = self.definition([])
        self.assertEqual(view.sel(), [(15, 15)])
        view.show_popup.assert_called_once()


if __name__ == "__main__":
    unittest.main()
