import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


def load(path):
    source = Path(__file__).resolve().parents[1] / "preset" / path
    spec = importlib.util.spec_from_file_location(source.stem, source)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


with patch.dict(sys.modules, sublime=Mock(), sublime_plugin=SimpleNamespace(EventListener=object, WindowCommand=object)):
    env = load("MirageEnvironment.py")
wsl = load("CompactFrameSupport/mirage_wsl.py")
UNC = r"\\wsl.localhost\Ubuntu\home\dev\project"
DRIVE = r"D:\Test Files"


class Routing(unittest.TestCase):
    def setUp(self):
        env._cache.clear()
        env._status.clear()
        env._disabled.clear()
        self.window = Mock()
        self.window.id.return_value = 5
        self.config = SimpleNamespace(name=env.JAVA, settings={}, root_settings={})
        self.context = Mock(configuration=self.config, working_directory=DRIVE)
        self.context.view.window.return_value = self.window
        env.sublime.load_settings.return_value = {}

    def test_policies(self):
        self.assertEqual(env.order("auto", DRIVE), ("windows", "wsl"))
        self.assertEqual(env.order("auto", UNC), ("wsl", "windows"))
        self.assertEqual(env.order("auto", r"\\wsl$\Ubuntu\home"), ("wsl", "windows"))
        self.assertEqual(env.order("windows", UNC), ("windows", "wsl"))
        self.assertEqual(env.order("wsl", DRIVE), ("wsl", "windows"))
        self.assertEqual(env.order("windows_only", UNC), ("windows",))

    def test_windows_first_and_fallback_cached(self):
        with patch.object(env, "local_runtime", return_value=None) as local, \
                patch.object(env, "remote_runtime", return_value={"spec": "Ubuntu"}) as remote:
            for _ in range(2):
                self.assertEqual(next(env.candidates(self.config, DRIVE, {})), {"spec": "Ubuntu"})
            local.assert_called_once()
            self.assertEqual(remote.call_count, 2)
            self.assertIsNone(next(env.candidates(self.config, UNC, {"policy": "windows_only"}), None))
            self.assertEqual(remote.call_count, 2)

    def test_windows_equinox_rejects_unc_installation(self):
        with patch.object(env, "local_runtime") as local, patch.object(env, "remote_runtime", return_value=None):
            self.assertIsNone(next(env.candidates(self.config, DRIVE, {}, local_allowed=False), None))
            local.assert_not_called()

    def test_explicit_jdk_wins(self):
        self.config.settings["java.jdt.ls.java.home"] = "custom"
        with patch.object(env, "java_home", return_value={"home": "custom"}), \
                patch.object(env, "remote_runtime") as remote:
            self.assertEqual(next(env.candidates(self.config, UNC, {}))["home"], "custom")
            remote.assert_not_called()

    def test_cached_probe_cannot_wake_stopped_distribution(self):
        with patch.dict(env.os.environ, SystemRoot="C:/Windows"), \
                patch.object(env, "SUPPORT", Path("C:/Support")), \
                patch.object(env.os.path, "isfile", return_value=True), \
                patch.object(env, "run", side_effect=["Ubuntu", '{"server":null}', "Ubuntu", ""]) as run:
            first = env.remote_runtime(env.JAVA, UNC, {})
            self.assertEqual(first["spec"]["distro"], "Ubuntu")
            self.assertEqual(env.remote_runtime(env.JAVA, UNC, {}), first)
            self.assertIsNone(env.remote_runtime(env.JAVA, UNC, {}))
            self.assertEqual(run.call_count, 4)

    def test_running_distros_only(self):
        with patch.object(env, "run", return_value="Ubuntu\nDocker-Desktop\nDebian\n") as run:
            self.assertEqual(env.distributions("wsl.exe", False), ["Ubuntu", "Debian"])
            run.assert_called_once_with(["wsl.exe", "--list", "--running", "--quiet"])

    def test_missing_environment_stops_before_adapter_and_retries_without_saving(self):
        original = Mock()
        with patch.object(env, "local_runtime", return_value=None), \
                patch.object(env, "remote_runtime", return_value=None), \
                self.assertRaisesRegex(RuntimeError, "基础编辑"):
            env.start(None, original, self.context, RuntimeError)
        original.assert_not_called()
        manager = Mock()
        manager.get_config_manager.return_value._disabled_for_session = {env.JAVA, env.RUFF}
        manager.get_session.return_value = None
        registry = Mock()
        registry.windows.lookup.return_value = manager
        with patch.dict(sys.modules, {"LSP.plugin.core.registry": registry}):
            env.refresh(self.window)
            env.refresh(self.window)
        manager.enable_config_async.assert_called_once_with(env.JAVA)
        env.sublime.save_settings.assert_not_called()

    def test_custom_node_script_still_needs_node(self):
        self.config.name = "LSP-html"
        self.config.root_settings["server_path"] = __file__
        with patch.object(env, "local_runtime", return_value=None):
            self.assertIsNone(next(env.candidates(self.config, DRIVE, {"policy": "windows_only"}), None))

    def test_adapter_failure_tries_other_environment(self):
        self.config.name = "LSP-html"
        with patch.object(env, "local_runtime", return_value={"version": "Node"}), \
                patch.object(env, "remote_runtime", return_value={"spec": {"distro": "Ubuntu"}}), \
                patch.object(env, "prepare_remote") as remote:
            env.start(None, Mock(side_effect=FileNotFoundError()), self.context, RuntimeError)
            remote.assert_called_once()
        self.assertNotIn((5, self.config.name), env._disabled)

    def test_attachment_is_reversible_and_idempotent(self):
        class Adapter:
            @classmethod
            def on_pre_start_async(cls, context):
                pass

        original = Adapter.__dict__["on_pre_start_async"]
        api = SimpleNamespace(get_plugin=lambda n: Adapter if n == env.JAVA else None, PluginStartError=RuntimeError)
        with patch.dict(sys.modules, {"LSP.plugin.api": api}):
            env.plugin_loaded()
            env.attach()
            self.assertEqual(len(env._hooks), 1)
            env.plugin_unloaded()
        self.assertIs(Adapter.__dict__["on_pre_start_async"], original)


class Protocol(unittest.TestCase):
    def test_paths(self):
        self.assertEqual(wsl.linux_path(DRIVE, "Ubuntu"), "/mnt/d/Test Files")
        self.assertEqual(wsl.linux_path(UNC, "ubuntu"), "/home/dev/project")
        for path in (UNC, r"\\files\project"):
            with self.assertRaises(ValueError):
                wsl.linux_path(path, "Debian")

    def test_uri_round_trip_preserves_edits_and_source(self):
        paths = wsl.Paths("Ubuntu", UNC)
        uri = "file://wsl.localhost/Ubuntu/home/dev/%E6%B5%8B%20a.py"
        linux = "file:///home/dev/%E6%B5%8B%20a.py"
        self.assertEqual(paths.convert({"uri": uri, "text": uri}, True), {"uri": linux, "text": uri})
        self.assertEqual(paths.convert({"changes": {linux: [{"newText": linux}]}}, False),
                         {"changes": {uri: [{"newText": linux}]}})
        self.assertEqual(paths.uri("file:///D%3A/Code/a.ts", True), "file:///mnt/d/Code/a.ts")
        self.assertEqual(paths.uri("file:///mnt/d/Code/b.ts", False), "file:///D:/Code/b.ts")
        self.assertEqual(paths.uri("jdt://contents/Example.class", False), "jdt://contents/Example.class")

    def test_utf8_content_length(self):
        paths = wsl.Paths("Ubuntu", DRIVE)
        source = json.dumps({"uri": "file:///C:/foo", "text": "中文"}, ensure_ascii=False).encode()
        frame = b"Content-Length: %d\r\n\r\n" % len(source) + source
        output = io.BytesIO()
        wsl.relay(io.BytesIO(frame), output, paths, True)
        header, body = output.getvalue().split(b"\r\n\r\n")
        self.assertEqual(int(header.split(b":")[1]), len(body))
        self.assertEqual(json.loads(body), {"uri": "file:///mnt/c/foo", "text": "中文"})
        with self.assertRaises(ValueError):
            wsl.relay(io.BytesIO(b"Content-Length: -1\r\n\r\n"), output, paths, True)
