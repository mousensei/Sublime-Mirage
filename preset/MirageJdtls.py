"""Retry interrupted LSP-jdtls dependency downloads without changing global TLS settings."""

import sys
import time

import sublime
import sublime_plugin


_DELAYS = (0, 0.4, 1.2)
_SETTINGS = "LSP-jdtls.sublime-settings"
_hook = None


def _fetch(open_url, url):
    # Only called during a server install on the LSP worker. Keep normal startup lightweight.
    import shutil
    import ssl
    import tempfile
    from http.client import IncompleteRead
    from urllib.error import URLError

    transient = (ssl.SSLEOFError, ConnectionResetError, ConnectionAbortedError, TimeoutError, IncompleteRead)
    for attempt, delay in enumerate(_DELAYS, 1):
        if delay:
            time.sleep(delay)
        # Both latest.txt and the archives are consumed as streams. Publish only a
        # complete response, with larger files spilled to disk instead of RAM.
        stream = tempfile.SpooledTemporaryFile(max_size=1024 * 1024)
        try:
            with open_url(url, timeout=30) as response:
                length = response.headers.get("Content-Length")
                shutil.copyfileobj(response, stream)
                if length is not None and stream.tell() != int(length):
                    raise IncompleteRead(b"", int(length) - stream.tell())
            stream.seek(0)
            return stream
        except BaseException as error:
            stream.close()
            cause = error.reason if isinstance(error, URLError) else error
            if attempt == len(_DELAYS) or not isinstance(cause, transient):
                raise


def _attach():
    global _hook
    # LSP-jdtls 4 imports urlopen into its installer. Leave urllib and other plugins alone.
    installer = sys.modules.get("LSP-jdtls.modules.installer")
    if _hook and installer is _hook[0]:
        return
    _detach()
    original = getattr(installer, "urlopen", None)
    if not callable(original) or not callable(getattr(installer, "download_file", None)):
        return

    def download(url):
        return _fetch(original, url)

    _hook = installer, original, download
    installer.urlopen = download


def _detach():
    global _hook
    if _hook:
        installer, original, download = _hook
        if getattr(installer, "urlopen", None) is download:
            installer.urlopen = original
        _hook = None


def plugin_loaded():
    sublime.load_settings(_SETTINGS).add_on_change("MirageJdtls", _attach)
    _attach()


def plugin_unloaded():
    sublime.load_settings(_SETTINGS).clear_on_change("MirageJdtls")
    _detach()


class MirageJdtlsListener(sublime_plugin.EventListener):
    # Package Control may install or reload the adapter after User plugins have loaded.
    def on_activated(self, view):
        _attach()
