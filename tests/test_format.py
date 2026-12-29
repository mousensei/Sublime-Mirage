import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Formatter(unittest.TestCase):
    def setUp(self):
        self.api = MagicMock()
        self.api.set_timeout.side_effect = lambda fn: fn()
        self.api.packages_path.return_value = str(ROOT / "Packages")
        self.api.load_settings.return_value = {}
        with patch.dict(sys.modules, sublime=self.api, sublime_plugin=SimpleNamespace(TextCommand=object)):
            self.f = load(ROOT / "preset/MirageFormat.py")

    def test_json_only_changes_whitespace(self):
        data = r' {"中":"a: , [] \" \\ \u0041","x":-0.00100e+04,"x":12345678901234567890123,"a":[true,false,null,{},[]]} '
        expected = r'''{
    "中": "a: , [] \" \\ \u0041",
    "x": -0.00100e+04,
    "x": 12345678901234567890123,
    "a": [
        true,
        false,
        null,
        {},
        []
    ]
}'''
        self.assertEqual(self.f.pretty_json(data), expected)
        self.assertEqual(self.f.pretty_json(expected + "\n"), expected + "\n")
        for scalar in ['"a b"', 'null', '-0', '1.23e4', '[]']:
            self.assertEqual(self.f.pretty_json(scalar), scalar)

    def test_invalid_or_excessive_input(self):
        for raw in ['[1,]', 'NaN', '{"x": Infinity}', '{}{}', '/*comment*/{}',
                    '1\n2', '[', ' ']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.f.pretty_json(raw)
        with self.assertRaises(ValueError):
            self.f.pretty_json('[' * 400 + ']' * 400)

    def test_language_detection(self):
        for name, lang in [('dir/a.JSON', 'json'), ('x.tsx', 'typescript'), ('a.CPP', 'cpp'),
                           ('foo.py', 'python'), ('schema.sql', 'sql'), ('page.xml', 'xml')]:
            self.assertEqual(self.f.language_for(name, None), lang)
        self.assertEqual(self.f.language_for('', SimpleNamespace(scope='source.json')), 'json')
        self.assertIsNone(self.f.language_for('x.txt', None))

    def make_view(self, source):
        view = MagicMock()
        view.file_name.return_value = 'example.json'
        view.change_count.return_value = 1
        view.is_valid.return_value = True
        view.is_read_only.return_value = False
        view.is_loading.return_value = False
        view.size.return_value = len(source)
        view.substr.return_value = source
        view.settings.return_value = {}
        view.sel.return_value = []
        def apply(name, args):
            self.assertEqual(name, 'mirage_apply_format')
            op = self.f.MirageApplyFormatCommand()
            op.view = view
            op.run(object(), **args)
        view.run_command.side_effect = apply
        return view

    def start(self, view):
        work = []
        self.f.background = work.append
        cmd = self.f.MirageFormatCommand()
        cmd.view = view
        cmd.run(None)
        return work

    def test_single_edit_no_save_no_change_on_repeat(self):
        view = self.make_view('[1]')
        self.start(view)[0]()
        view.replace.assert_called_once()
        self.assertEqual(view.replace.call_args.args[-1], '[\n    1\n]')
        view = self.make_view('[]')
        self.start(view)[0]()
        view.replace.assert_not_called()

    def test_changed_during_job_or_read_only(self):
        for cause in ('edit', 'closed', 'renamed', 'locked'):
            view = self.make_view('[1]')
            job = self.start(view)[0]
            if cause == 'edit':
                view.change_count.return_value = 2
            elif cause == 'closed':
                view.is_valid.return_value = False
            elif cause == 'renamed':
                view.file_name.return_value = 'replacement.json'
            else:
                view.is_read_only.return_value = True
            job()
            view.replace.assert_not_called()

    def test_failed_parse_and_large_input_never_write(self):
        view = self.make_view('[1,]')
        self.start(view)[0]()
        view.replace.assert_not_called()
        self.api.error_message.assert_called()
        view.size.return_value = 100_000_000
        view.substr.reset_mock()
        self.assertFalse(self.start(view))
        view.substr.assert_not_called()

    def test_missing_tool_cancel_or_accept(self):
        for accept in [False, True]:
            view = self.make_view('x=1')
            view.file_name.return_value = 'demo.py'
            self.api.ok_cancel_dialog.return_value = accept
            tools = MagicMock()
            tools.tool_for.return_value = 'ruff'
            tools.resolve.side_effect = [None, 'ruff.exe']
            tools.missing_dependency.return_value = None
            tools.CATALOG = {'ruff': {'name': 'Ruff', 'version': '1', 'size': 1234,
                                      'url': 'https://example.org/ruff', 'requires': ''}}
            tools.format_text.return_value = 'x = 1\n'
            self.f.load_tools = lambda: tools
            self.f.find_wsl = lambda *args: None
            tasks = self.start(view)
            while tasks:
                tasks.pop(0)()
            self.assertEqual(tools.install.call_count, int(accept))
            self.assertEqual(view.replace.call_count, int(accept))
            self.assertIn('Ruff', self.api.ok_cancel_dialog.call_args.args[0])


class ToolCLI(unittest.TestCase):
    def test_catalog_and_unknown_id(self):
        m = load(ROOT / 'mirage.py')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / m.STATE).mkdir()
            (root / m.STATE / 'profile.txt').write_text('2.0.0 light')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                m.tool_action(root, 'tools', None)
            rows = [line.split('\t') for line in out.getvalue().splitlines()]
            self.assertIn('ruff', [r[0] for r in rows])
            for row in rows:
                self.assertEqual(len(row), 6)
                self.assertIn(row[3], ['missing', 'external', 'managed', 'update'])
            with self.assertRaises(ValueError):
                m.tool_action(root, 'tool-remove', '../escape')


class Bridge(unittest.TestCase):
    def test_restrict_to_file_distribution(self):
        bridge = load(ROOT / 'preset/CompactFrameSupport/format_bridge.py')
        settings = {'distribution': '', 'wake_wsl': False}
        with patch.object(bridge, 'invoke', return_value='Ubuntu\nUbuntu-26.04\ndocker-desktop\n') as run:
            self.assertEqual(bridge.distributions('wsl', r'\\wsl.localhost\Ubuntu\demo.py', settings),
                             ['Ubuntu'])
            self.assertIn('--running', run.call_args.args[0])
            self.assertEqual(bridge.distributions('wsl', r'\\wsl$\Stopped\demo.py', settings), [])
            self.assertEqual(bridge.distributions('wsl', r'\\remote\other\demo.py', settings), [])
            self.assertEqual(bridge.distributions('wsl', 'file.py', settings), ['Ubuntu', 'Ubuntu-26.04'])

    def test_lookup_never_uses_working_directory(self):
        bridge = load(ROOT / 'preset/CompactFrameSupport/format_bridge.py')
        with patch.object(bridge, 'invoke', side_effect=['Ubuntu', '/usr/bin/ruff', 'a = 1\n']) as run:
            fn = bridge.locate('ruff', r'C:\project\a.py', {'distribution': '', 'wake_wsl': False}, 'wsl')
            self.assertEqual(fn(['format', '-'], 'a=1'), 'a = 1\n')
            argv = run.call_args.args[0]
            self.assertEqual(argv[argv.index('--cd') + 1], '/')
            self.assertNotIn('project', str(argv))
            self.assertNotIn('a=1', str(argv))
