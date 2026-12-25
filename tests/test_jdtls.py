import io
import runpy
import ssl
import sys
import unittest
from http.client import IncompleteRead
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError


PLUGIN = Path(__file__).resolve().parents[1] / "preset/MirageJdtls.py"
INSTALLER = "LSP-jdtls.modules.installer"


class Downloads(unittest.TestCase):
    def setUp(self):
        self.results = []
        self.url = "https://example.invalid/server"

        def fetch(url, *, timeout=30):
            self.assertEqual(url, self.url)
            self.assertGreater(timeout, 0)
            result = self.results.pop(0)
            if isinstance(result, Exception):
                raise result
            body, size = result
            response = io.BytesIO(body)
            response.headers = {"Content-Length": str(size)} if size is not None else {}
            return response

        self.original = fetch
        self.adapter = SimpleNamespace(urlopen=fetch, download_file=lambda: None)
        self.handlers = {}
        settings = SimpleNamespace(add_on_change=self.handlers.__setitem__,
                                   clear_on_change=lambda name: self.handlers.pop(name, None))
        modules = patch.dict(sys.modules, {
            INSTALLER: self.adapter,
            "sublime": SimpleNamespace(load_settings=lambda name: settings),
            "sublime_plugin": SimpleNamespace(EventListener=object),
        })
        modules.start()
        self.addCleanup(modules.stop)
        self.plugin = runpy.run_path(str(PLUGIN))
        self.plugin["plugin_loaded"]()
        self.addCleanup(self.plugin["plugin_unloaded"])
        delay = patch("time.sleep", return_value=None)
        delay.start()
        self.addCleanup(delay.stop)

    def test_recover_from_ssl_eof_then_truncated_download(self):
        self.results = [URLError(ssl.SSLEOFError()), (b"bad", 7), (b"archive", 7)]
        with self.adapter.urlopen(self.url) as response:
            self.assertEqual(response.read(), b"archive")
        self.assertTrue(response.closed)

    def test_no_content_length(self):
        self.results = [(b"latest", None)]
        with self.adapter.urlopen(self.url) as response:
            self.assertEqual(response.read(), b"latest")

    def test_adapter_reloaded_after_startup(self):
        adapter = SimpleNamespace(urlopen=self.original, download_file=lambda: None)
        sys.modules[INSTALLER] = adapter
        for callback in list(self.handlers.values()):
            callback()
        self.results = [ConnectionResetError(), (b"new", 3)]
        with adapter.urlopen(self.url) as response:
            self.assertEqual(response.read(), b"new")
        self.assertIs(self.adapter.urlopen, self.original)

    def test_exhaustion_cannot_publish_partial_file(self):
        self.plugin["plugin_loaded"]()
        self.results = [(b"a", 7)] * 3 + [(b"archive", 7)]
        with self.assertRaises(IncompleteRead):
            with self.adapter.urlopen(self.url) as response:
                response.read()

    def test_certificate_and_permanent_failures_are_not_retried(self):
        for failure in (ssl.SSLCertVerificationError(), URLError(ssl.SSLCertVerificationError()),
                        URLError("access denied")):
            self.results = [failure, (b"unexpected", None)]
            with self.assertRaises(type(failure)) as raised:
                with self.adapter.urlopen(self.url) as response:
                    response.read()
            self.assertIs(raised.exception, failure)

    def test_unload_restores_only_our_wrapper(self):
        self.plugin["plugin_unloaded"]()
        self.assertIs(self.adapter.urlopen, self.original)
        self.plugin["plugin_loaded"]()
        other = self.adapter.urlopen = lambda url: None
        self.plugin["plugin_unloaded"]()
        self.assertIs(self.adapter.urlopen, other)
