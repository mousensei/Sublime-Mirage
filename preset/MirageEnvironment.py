"""Resolve runtimes for Mirage's Full profile before the LSP adapters launch."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import sublime
import sublime_plugin

SETTINGS = "MirageEnvironment.sublime-settings"
JAVA = "LSP-jdtls"
RUFF = "LSP-ruff"
NAMES = {JAVA: "Java", "LSP-pyright": "Python · Pyright", RUFF: "Python · Ruff",
         "LSP-typescript": "JavaScript / TypeScript", "LSP-html": "HTML",
         "LSP-css": "CSS", "LSP-json": "JSON"}
POLICIES = {"auto": "自动选择", "windows": "优先 Windows", "wsl": "优先 WSL", "windows_only": "仅 Windows"}
WSL_PATH = re.compile(r"^//(?:wsl\.localhost|wsl\$)/([^/]+)(/.*)?$", re.IGNORECASE)
SUPPORT = Path(__file__).parent / "CompactFrameSupport"
_hooks = {}
_cache = {}
_status = {}
_disabled = set()
_loaded = False


def cached(key, discover):
    now = time.monotonic()
    if key not in _cache or now >= _cache[key][0]:
        result = discover()
        if len(_cache) > 128:
            _cache.clear()
        _cache[key] = (now + (300 if result else 30), result)
    return _cache[key][1]


def run(args, seconds=4):
    try:
        result = subprocess.run(args, check=False, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=seconds, creationflags=0x08000000)
        if result.returncode == 0:
            raw = result.stdout
            return raw.decode("utf-16-le" if b"\0" in raw else "utf-8", errors="replace").strip("\ufeff\r\n ")
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def java_home(explicit):
    candidates = [explicit] if explicit else [os.environ.get("JAVA_HOME")]
    binary = shutil.which("java.exe")
    if binary and not explicit:
        candidates.append(Path(binary).parent.parent)
    for root in (() if explicit else ("ProgramFiles", "LOCALAPPDATA")):
        folder = os.environ.get(root)
        if not folder:
            continue
        base = Path(folder) if root == "ProgramFiles" else Path(folder) / "Programs"
        for pattern in ("Eclipse Adoptium/jdk*", "Java/jdk*", "Microsoft/jdk*",
                        "JetBrains/IntelliJ IDEA*/jbr", "IntelliJ IDEA*/jbr"):
            candidates.extend(sorted(base.glob(pattern), reverse=True))
    for home in filter(None, candidates):
        path = Path(os.path.expandvars(str(home))).expanduser()
        if not path.is_absolute() or not (path / "bin/javac.exe").is_file():
            continue
        output = run([str(path / "bin/java.exe"), "-version"])
        version = re.search(r'version "(\d+)', output)
        if version and int(version[1]) >= 25:
            return {"home": str(path), "version": "JDK " + version[1]}
    return None


def local_runtime(name):
    if name == JAVA:
        return java_home(None)
    if name == RUFF:
        ruff = shutil.which("ruff.exe")
        if ruff:
            return {"ruff": ruff, "version": "Ruff"}
        return None
    manager = sys.modules.get("lsp_utils._node.node_manager")
    if not manager:
        return None
    minimum = {"LSP-typescript": ">=20", "LSP-json": ">=18", "LSP-pyright": ">=14.18.0"}.get(name, ">=14")
    options = sublime.load_settings(manager.SETTINGS_FILENAME).get("nodejs_runtime") or ["system", "local"]
    for kind in options:
        if kind not in ("system", "local", "local-test"):
            continue
        try:
            runner = manager.NodeRunnerPath() if kind == "system" else manager.NodeRunnerLocal(manager.NODE_RUNTIME_DIR)
            runner.check_binary_present()
            runner.check_satisfies_version(manager.NpmSpec(minimum))
            return {"version": "Node.js " + str(runner.resolve_version())}
        except Exception:  # noqa: BLE001 - lsp_utils raises plain Exception on version mismatch.
            # The adapter would offer to download the first missing local runtime.
            if kind != "system":
                break
    return None


def unc(path):
    return WSL_PATH.match(path.replace("\\", "/"))


def order(policy, root):
    if policy == "windows_only":
        return ("windows",)
    if policy == "wsl" or (policy == "auto" and unc(root)):
        return ("wsl", "windows")
    return ("windows", "wsl")


def distributions(exe, wake):
    # A cached list of running distributions could wake one the user just stopped.
    args = [exe, "--list"] + ([] if wake else ["--running"]) + ["--quiet"]
    return [s.strip() for s in run(args).splitlines()
            if re.fullmatch(r"[\w.][\w .-]*", s.strip()) and not s.lower().startswith("docker-desktop")]


def probe_remote(prefix, spec):
    output = run(prefix + ["probe", json.dumps(spec)], 10)
    try:
        details = json.loads(output)
    except ValueError:
        return None
    if isinstance(details, dict):
        return {"prefix": prefix, "spec": dict(spec, **details)}
    return None


def remote_runtime(name, root, settings):
    exe = os.path.join(os.environ["SystemRoot"], "System32", "wsl.exe")
    if not os.path.isfile(exe):
        return None
    match = unc(root)
    if root.startswith("\\\\") and not match:
        return None
    requested = match[1] if match else settings.get("distribution", "")
    support = unc(str(SUPPORT))
    directory = (support[2] or "/") if support else str(SUPPORT)
    running = distributions(exe, False)
    candidates = list(running)
    if settings.get("wake_wsl", False):
        candidates.extend(d for d in distributions(exe, True) if d not in running)
    for distro in candidates:
        if any(value and distro.casefold() != value.casefold()
               for value in (requested, support[1] if support else None)):
            continue
        prefix = [exe, "--distribution", distro, "--cd", directory, "--exec",
                  "/usr/bin/python3", "-I", "-B", "mirage_wsl.py"]
        spec = {"name": name, "distro": distro, "root": root}
        result = cached(("wsl", distro, name, root), lambda p=prefix, s=spec: probe_remote(p, s))
        if result:
            return result
    return None


def configured(config):
    if config.name == JAVA:
        return config.settings.get("java.jdt.ls.java.home") or config.settings.get("java.home")
    return config.root_settings.get("server_path")


def candidates(config, root, settings, *, local_allowed=True):
    name = config.name
    explicit = configured(config)
    if local_allowed and isinstance(explicit, str) and explicit and explicit != "auto":
        if name == JAVA:
            found = cached(("java", explicit), lambda: java_home(explicit))
            if found:
                yield found
                return
        else:
            path = os.path.expandvars(explicit)
            if os.path.isfile(path) or shutil.which(path):
                if name == RUFF:
                    yield {"version": "自定义 Ruff", "ruff": path}
                    return
                found = cached(("windows", name), lambda: local_runtime(name))
                if found:
                    yield dict(found, server_path=path)
                    return
    for side in order(settings.get("policy", "auto"), root):
        if side == "windows":
            if not local_allowed:
                continue
            found = cached((side, name), lambda: local_runtime(name))
        else:
            found = remote_runtime(name, root, settings)
        if found:
            yield found
    # Let the existing adapter use uv only when neither side has Ruff itself.
    if name == RUFF and shutil.which("uv.exe"):
        yield {"version": "Ruff · 插件管理"}


def describe(result):
    if not result:
        return "基础编辑 · 未找到兼容环境或服务"
    if "spec" in result:
        spec = result["spec"]
        return "WSL · " + spec["distro"] + " · " + spec.get("version", "Ruff")
    return "Windows · " + result["version"]


def prepare_remote(context, result, window, adapter):
    config = context.configuration
    spec = dict(result["spec"], window=window.id())
    if config.name == JAVA:
        if not spec["server"]:
            from importlib import import_module
            installer = import_module("LSP-jdtls.modules.installer")
            version = adapter._jdtls_version(config)
            if installer.needs_update_or_installation(version):
                installer.install_or_update(version)
            folder = installer.jdtls_path(version)
            if not (folder / "config_linux/config.ini").is_file() or not any(
                    (folder / "plugins").glob("org.eclipse.equinox.launcher_*.jar")):
                raise FileNotFoundError("JDTLS Linux configuration")
            spec["jdtls"] = str(folder)
        config.settings.remove("java.jdt.ls.java.home")
        config.settings.remove("java.home")
        config.initialization_options.set("workspaceFolders", [x.uri() for x in context.workspace_folders])
        config.initialization_options.set("triggerFiles", adapter._trigger_files(context))
        config.initialization_options.set("settings", config.settings.copy())
    elif spec.get("python") and not config.settings.get("python.pythonPath"):
        config.settings.set("python.pythonPath", spec["python"])
    # Put paths/JSON in variables so Sublime never expands dollar signs in filenames.
    args = result["prefix"] + ["serve", json.dumps(spec)]
    config.command = []
    for i, value in enumerate(args):
        key = "mirage_arg_" + str(i)
        context.variables[key] = value
        config.command.append("${" + key + "}")
    context.working_directory = None


def start(adapter, original, context, error_type):
    config = context.configuration
    window = context.view.window()
    if not window:
        return original(context)
    name = config.name
    key = (window.id(), name)
    command = getattr(config, "command", None)
    if command and not command[0].startswith("$"):
        # Preserve custom launchers, including user-defined remote bridges.
        if not shutil.which(os.path.expandvars(command[0])):
            _status[key] = "基础编辑 · 找不到自定义启动命令"
            _disabled.add(key)
            raise error_type(_status[key])
        _status[key] = "自定义启动命令"
        _disabled.discard(key)
        return
    root = context.working_directory or os.path.dirname(context.view.file_name() or "")
    # The adapter receives a per-session config copy. Never save detected paths
    # into package settings or project files.
    settings = sublime.load_settings(SETTINGS)
    _status[key] = "正在检测…"
    reason = describe(None)
    try:
        # Equinox on Windows rejects non-local file URLs when the server itself
        # is installed on a network share. A WSL project alone is fine.
        storage = str(getattr(adapter, "plugin_storage_path", "")).replace("\\", "/")
        local_allowed = name != JAVA or not storage.startswith("//")
        for result in candidates(config, root, settings, local_allowed=local_allowed):
            try:
                if "spec" in result:
                    prepare_remote(context, result, window, adapter)
                elif name == RUFF and result.get("ruff"):
                    context.variables["server_path"] = result["ruff"]
                    context.working_directory = root or None
                else:
                    if name == JAVA:
                        config.settings.set("java.jdt.ls.java.home", result["home"])
                    else:
                        config.root_settings["server_path"] = result.get("server_path", "auto")
                    original(context)
            except (OSError, subprocess.SubprocessError) as exc:
                reason = "基础编辑 · 启动组件不可用 (" + type(exc).__name__ + ")"
                continue
            _status[key] = describe(result)
            _disabled.discard(key)
            return
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        reason = "基础编辑 · 检测失败 (" + type(exc).__name__ + ")"
    _status[key] = reason
    _disabled.add(key)
    raise error_type(reason)


def attach():
    api = sys.modules.get("LSP.plugin.api")
    if not _loaded or not api or not hasattr(api, "get_plugin") or not hasattr(api, "PluginStartError"):
        return
    for name in NAMES:
        adapter = api.get_plugin(name)
        if not adapter or adapter in _hooks or not hasattr(adapter, "on_pre_start_async"):
            continue
        original = adapter.on_pre_start_async

        def before(cls, context, original=original):
            return start(cls, original, context, api.PluginStartError)

        wrapper = classmethod(before)
        _hooks[adapter] = adapter.__dict__.get("on_pre_start_async"), wrapper
        adapter.on_pre_start_async = wrapper


def plugin_loaded():
    global _loaded
    _loaded = True
    attach()
    for delay in (100, 500, 2000):
        sublime.set_timeout(attach, delay)


def plugin_unloaded():
    global _loaded
    _loaded = False
    for adapter, (old, wrapper) in _hooks.items():
        if adapter.__dict__.get("on_pre_start_async") is wrapper:
            if old is None:
                del adapter.on_pre_start_async
            else:
                adapter.on_pre_start_async = old
    _hooks.clear()
    _cache.clear()


class MirageEnvironmentListener(sublime_plugin.EventListener):
    def on_activated(self, view):
        attach()

    def on_load(self, view):
        attach()

    def on_pre_close_window(self, window):
        for key in list(_status):
            if key[0] == window.id():
                _status.pop(key, None)
                _disabled.discard(key)

    def on_text_command(self, view, command_name, args):
        if command_name not in ("auto_complete", "lsp_format_document", "lsp_format_selection"):
            return
        window = view.window()
        if not window:
            return
        for wid, name in list(_disabled):
            if window.id() != wid or (name == RUFF and command_name == "auto_complete"):
                continue
            if name == "LSP-pyright" and command_name != "auto_complete":
                continue
            selector = sublime.load_settings(name + ".sublime-settings").get("selector")
            if selector and view.match_selector(0, selector):
                tip = "智能补全不可用，仍可使用基础补全" if command_name == "auto_complete" else "格式化服务不可用"
                window.status_message(NAMES[name] + " · " + tip + "，可运行「开发环境检测」")
                break


def refresh(window):
    _cache.clear()
    registry = sys.modules.get("LSP.plugin.core.registry")
    manager = registry and registry.windows.lookup(window)
    if not manager:
        return
    configs = manager.get_config_manager()
    restart = []
    for name in NAMES:
        key = (window.id(), name)
        _status.pop(key, None)
        if key in _disabled:
            _disabled.discard(key)
            # Never turn a deliberate project/global disable into a persistent enable.
            if name in getattr(configs, "_disabled_for_session", ()):
                manager.enable_config_async(name)
        elif manager.get_session(name):
            restart.append(name)
    if restart:
        manager.restart_sessions_async(restart)


class MirageEnvironmentCommand(sublime_plugin.WindowCommand):
    def run(self, rescan=False):
        if rescan:
            self.window.status_message("正在重新检测当前窗口的语言服务…")
            sublime.set_timeout_async(self.rescan)
        else:
            self.show()

    def rescan(self):
        if self.window.is_valid() and _loaded:
            attach()
            refresh(self.window)
            sublime.set_timeout(self.show, 150)

    def show(self):
        if not self.window.is_valid() or not _loaded:
            return
        settings = sublime.load_settings(SETTINGS)
        policy = settings.get("policy", "auto")
        rows = [["重新检测当前窗口", "重试缺失的服务，并重启当前使用的语言服务"],
                ["环境选择策略", POLICIES.get(policy, "自动选择")],
                ["允许唤醒已停止的 WSL", "已开启" if settings.get("wake_wsl", False) else "已关闭"]]
        for name, title in NAMES.items():
            result = _status.get((self.window.id(), name), "尚未请求 · 打开对应文件时检测")
            rows.append([title, result])
        self.window.show_quick_panel(rows, self.choose, placeholder="Mirage 开发环境检测 · 当前窗口")

    def choose(self, index):
        if index == 0:
            self.run(True)
        elif index == 1:
            self.window.show_quick_panel(list(POLICIES.values()), self.set_policy,
                                         placeholder="自动选择会优先使用文件所在的环境")
        elif index == 2:
            self.save("wake_wsl", not sublime.load_settings(SETTINGS).get("wake_wsl", False))
        elif index >= 3:
            self.show()

    def set_policy(self, index):
        if index >= 0:
            self.save("policy", list(POLICIES)[index])

    def save(self, key, value):
        sublime.load_settings(SETTINGS).set(key, value)
        sublime.save_settings(SETTINGS)
        self.run(True)
