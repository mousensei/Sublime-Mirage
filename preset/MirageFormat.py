"""Format a snapshot on demand. Only the final TextCommand may edit the buffer."""
import importlib.util
import io
import json
from pathlib import Path
import re
import threading

import sublime
import sublime_plugin

MAX_INPUT = 4 * 1024 * 1024
MAX_OUTPUT = 12 * 1024 * 1024
EXTENSIONS = {
    'json': 'json', 'py': 'python', 'pyi': 'python', 'pyw': 'python',
    'js': 'javascript', 'jsx': 'javascript', 'mjs': 'javascript', 'cjs': 'javascript',
    'ts': 'typescript', 'tsx': 'typescript', 'mts': 'typescript', 'cts': 'typescript',
    'css': 'css', 'java': 'java', 'c': 'c', 'h': 'cpp', 'cpp': 'cpp', 'cc': 'cpp',
    'cxx': 'cpp', 'hpp': 'cpp', 'hxx': 'cpp', 'hh': 'cpp', 'html': 'html',
    'htm': 'html', 'xml': 'xml', 'sql': 'sql',
}
SCOPES = {'source.json': 'json', 'source.python': 'python', 'source.js': 'javascript',
          'source.ts': 'typescript', 'source.tsx': 'typescript', 'source.css': 'css',
          'source.java': 'java', 'source.c': 'c', 'source.c++': 'cpp',
          'text.html.basic': 'html', 'text.xml': 'xml', 'source.sql': 'sql'}
SUPPORT = Path(__file__).parent / 'CompactFrameSupport'
_jobs = {}
_results = {}


def language_for(name, syntax):
    ext = Path(name).suffix.lower()[1:]
    return EXTENSIONS.get(ext) or SCOPES.get(getattr(syntax, 'scope', ''))


def invalid_constant(value):
    raise ValueError('JSON 不支持 ' + value)


def pretty_json(text):
    """Validate first, then retain raw tokens including duplicate keys and number spelling."""
    try:
        json.loads(text, parse_constant=invalid_constant, parse_int=str, parse_float=str)
    except json.JSONDecodeError as exc:
        raise ValueError('JSON 第 {} 行第 {} 列有误，已保留原文。'.format(exc.lineno, exc.colno)) from exc
    except RecursionError as exc:
        raise ValueError('JSON 嵌套过深。') from exc
    out = io.StringIO()
    depth = 0
    previous = ''
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|[{}\[\],:]|[^\s{}\[\],:"]+', text):
        token = m.group()
        closing = token in (']', '}')
        after_open = previous in ('[', '{')
        if closing:
            depth -= 1
        if previous == ',' or (after_open != closing):
            out.write('\n' + '    ' * depth)
        if token in ('[', '{'):
            depth += 1
        out.write(': ' if token == ':' else token)
        if depth > 256 or out.tell() > MAX_OUTPUT:
            raise ValueError('展开后内容过大或嵌套过深，已保留原文。')
        previous = token
    if text.endswith('\n'):
        out.write('\n')
    return out.getvalue()


def support_module(name):
    spec = importlib.util.spec_from_file_location(name, SUPPORT / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_tools():
    return support_module('mirage_tools')


def find_wsl(tool, path, settings):
    if tool not in ('ruff', 'clang-format', 'biome') or settings['policy'] == 'windows_only':
        return None
    return support_module('format_bridge').locate(tool, path, settings)


def background(callback):
    # A download must not hold Sublime's shared asynchronous event queue.
    threading.Thread(target=callback, name='MirageFormat', daemon=True).start()


class Request:
    def __init__(self, view):
        self.view = view
        self.key = view.buffer_id()
        self.stamp = view.change_count()
        self.name = view.file_name() or ''
        self.language = language_for(self.name, view.syntax())
        self.root = Path(sublime.packages_path()).parent.resolve()
        settings = sublime.load_settings('MirageEnvironment.sublime-settings')
        self.policy = {k: settings.get(k, v) for k, v in
                       [('policy', 'auto'), ('distribution', ''), ('wake_wsl', False)]}
        self.paths = settings.get('formatters', {})

    def current(self):
        return (self.view.is_valid() and not self.view.is_read_only()
                and self.view.change_count() == self.stamp
                and (self.view.file_name() or '') == self.name
                and self.view.buffer_id() == self.key and _jobs.get(self.key) is self)

    def finish(self, result=None, error=None):
        try:
            if not self.current():
                sublime.status_message('文件已关闭或发生变化，已放弃格式化结果。')
            elif error:
                sublime.error_message('Sublime Mirage\n' + error)
            elif result is not None and result != self.source:
                # Avoid carrying the document in the command history or replaying stale output.
                _results[self.key] = (self, result)
                self.view.run_command('mirage_apply_format', {})
            elif result is not None:
                sublime.status_message('当前文件无需调整。')
        finally:
            _results.pop(self.key, None)
            _jobs.pop(self.key, None)

    def confirm(self, info):
        size = info['size'] / (1024 * 1024)
        message = ('当前文件需要 {} {}（{:.2f} MB）。\n来源：{}\n{}\n'
                   '仅安装到 Mirage 私有目录，完成后继续格式化。').format(
                       info['name'], info['version'], size, info['url'], info.get('requires') or '')
        if self.current() and sublime.ok_cancel_dialog(message, '下载并启用'):
            background(lambda: self.execute(True))
        else:
            self.finish()

    def external(self, tools, tool, install):
        configured = self.paths.get(tool)
        if install:
            tools.install(self.root, tool)
        exe = tools.resolve(self.root, tool, configured)
        policy = self.policy['policy']
        unc = self.name.replace('\\', '/').lower().startswith(('//wsl$/', '//wsl.localhost/'))
        prefer_wsl = policy == 'wsl' or (policy == 'auto' and unc)
        if not install and (not exe or (prefer_wsl and not configured)):
            remote = find_wsl(tool, self.name, self.policy)
            if remote:
                tools.validate_input(self.language, self.source)
                result = remote(tools.command(self.language, self.name), self.source)
                tools.validate_output(self.language, self.source, result)
                return result
        if not exe:
            if install:
                raise RuntimeError('未能找到已安装的格式化工具。')
            dependency = tools.missing_dependency(tool)
            if dependency:
                raise RuntimeError(dependency)
            sublime.set_timeout(lambda: self.confirm(tools.CATALOG[tool]))
            return None
        return tools.format_text(exe, self.language, self.source, self.name)

    def execute(self, install=False):
        try:
            if self.language == 'json':
                result = pretty_json(self.source)
            else:
                tools = load_tools()
                result = self.external(tools, tools.tool_for(self.language), install)
            if result is None:
                return
            if len(result) > MAX_OUTPUT or ('\x00' in result) or (self.source.strip() and not result.strip()):
                raise ValueError('格式化结果无效或过大，已保留原文。')
            clean = result.replace('\r\n', '\n').replace('\r', '\n')
            sublime.set_timeout(lambda: self.finish(clean))
        except Exception as exc:
            sublime.set_timeout(lambda reason=str(exc): self.finish(error=reason or '格式化失败，已保留原文。'))


class MirageFormatCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        view = self.view
        if view.is_read_only() or view.is_loading() or view.size() > MAX_INPUT:
            sublime.error_message('只读、正在加载或超过 4,194,304 字符的文件无法格式化。')
            return
        request = Request(view)
        if not request.language:
            sublime.error_message('暂不支持当前文件类型的格式化。')
            return
        if request.key in _jobs:
            sublime.status_message('正在格式化当前文件，请稍候。')
            return
        request.source = view.substr(sublime.Region(0, view.size()))
        if not request.source.strip():
            return
        _jobs[request.key] = request
        background(request.execute)


class MirageApplyFormatCommand(sublime_plugin.TextCommand):
    def run(self, edit):
        view = self.view
        item = _results.pop(view.buffer_id(), None)
        if not item or not item[0].current():
            return
        selections = [(view.rowcol(r.a), view.rowcol(r.b)) for r in view.sel()]
        view.replace(edit, sublime.Region(0, view.size()), item[1])
        if selections:
            view.sel().clear()
            for start, end in selections:
                view.sel().add(sublime.Region(view.text_point(*start), view.text_point(*end)))
