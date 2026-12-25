"""Sublime Mirage installer. Standard library only. Run with Python 3.10+ on Windows."""

import argparse
import hashlib
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
BASE = Path(sys.executable).resolve().parent.parent if FROZEN else Path(__file__).resolve().parent
USER = Path("Packages/User")
KEYS = "Default (Windows).sublime-keymap"
PC = "Package Control.sublime-settings"
PREFS = "Preferences.sublime-settings"
AYU = Path("Installed Packages/ayu.sublime-package")
COMMON = ["ayu", "A File Icon", "LocalizedMenu"]
FULL = [
    "ConvertToUTF8",
    "LSP",
    "LSP-css",
    "LSP-html",
    "LSP-jdtls",
    "LSP-json",
    "LSP-pyright",
    "LSP-ruff",
    "LSP-typescript",
]
MISSING = object()
# Match quoted strings first, so paths, escaped quotes and URLs remain intact.
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|//[^\r\n]*|/\*.*?\*/|,(?=\s*[}\]])', re.S)
STATE = "Sublime-Mirage-Backup"


def step(value, phase):
    """Line-based progress messages only when launched by the graphical setup."""
    if os.environ.get("MIRAGE_SETUP_PROGRESS") == "1":
        print("@step", value, phase, flush=True)


def decode(raw):
    text = raw.decode("utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass  # Sublime also accepts comments and trailing commas.

    def clean(m):
        v = m[0]
        return v if v.startswith('"') else " "

    # Remove comments before testing for trailing commas.
    return json.loads(TOKEN.sub(clean, TOKEN.sub(clean, text)))


def dump(obj):
    return (json.dumps(obj, indent=4, ensure_ascii=False) + "\n").encode("utf8")


def merge(old, new):
    if not isinstance(old, dict) or not isinstance(new, dict):
        return new
    result = old.copy()
    for key, value in new.items():
        result[key] = merge(old.get(key), value)
    return result


def revert(old, applied, current):
    """Undo just our values. A subsequent user edit wins on conflict."""
    if current == applied:
        return old
    if (
        isinstance(current, dict)
        and isinstance(applied, dict)
        and (old is MISSING or isinstance(old, dict))
    ):
        out = current.copy()
        for key in applied:
            prior = old.get(key, MISSING) if old is not MISSING else MISSING
            restored = revert(prior, applied[key], current.get(key, MISSING))
            if restored is MISSING:
                out.pop(key, None)
            else:
                out[key] = restored
        return out
    if (
        isinstance(current, list)
        and isinstance(applied, list)
        and (old is MISSING or isinstance(old, list))
    ):
        return [v for v in current if v not in applied or (old is not MISSING and v in old)]
    return current


def atomic(path, data):
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    f = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(f.name)
    try:
        with f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def read(path):
    return path.read_bytes() if path.is_file() else None


def target(root, name):
    rel = Path(name)
    if (
        rel.is_absolute()
        or rel.drive
        or ".." in rel.parts
        or not (rel.is_relative_to(USER) or rel.is_relative_to("MirageRuntime") or rel == AYU)
    ):
        raise ValueError("Unexpected target: " + str(name))
    path = root / rel
    if path.resolve() != path.absolute():
        raise ValueError("Linked location: " + str(path))
    return path


def font_present():
    import winreg

    for hive in [winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE]:
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    if "maple mono nf cn" in winreg.EnumValue(key, i)[0].lower():
                        return True
        except OSError:
            pass
    return False


def command_python():
    if FROZEN:
        return None
    try:
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                "import tkinter; t=tkinter.Tcl(); t.eval('info patchlevel')",
            ],
            check=True,
            timeout=8,
            capture_output=True,
        )
        return str(Path(sys.executable).resolve())
    except (OSError, subprocess.SubprocessError):
        print("Python/Tk missing. Using native title bar. See README.")
        return None


def shortcut_taken(current, binding):
    # Preserve user shortcuts, including the first key of multi-step bindings.
    chord = set(binding["keys"][0].split("+"))
    for entry in current:
        if not isinstance(entry, dict):
            continue
        if entry.get("command") == binding["command"]:
            return True
        keys = entry.get("keys")
        if (
            isinstance(keys, list)
            and keys
            and isinstance(keys[0], str)
            and set(keys[0].lower().split("+")) == chord
        ):
            return True
    return False


def prepare(root, mode):
    plan = {}

    def add(name, data, original=MISSING):
        # Preserve the same snapshot that was used to compute a settings merge.
        managed = original is not MISSING
        if not managed:
            path = target(root, name)
            original = read(path)
            if original is not None and original != data:
                raise ValueError("Custom file already exists. Move it aside first: " + str(path))
        if original != data:
            plan[str(name)] = (original, data, managed)

    def settings(name, changes):
        raw = read(target(root, USER / name))
        current = decode(raw) if raw is not None else {}
        if not isinstance(current, dict):
            raise ValueError("Expected settings object: " + name)
        if name == PC:
            installed = current.get("installed_packages", [])
            if not isinstance(installed, list):
                raise ValueError("Invalid installed_packages")
            changes = {"installed_packages": installed + [p for p in changes if p not in installed]}
        updated = merge(current, changes)
        if current != updated:
            add(USER / name, dump(updated), raw)

    def config(name):
        return decode((BASE / "config" / name).read_bytes())

    for f in sorted((BASE / "preset").rglob("*")):
        if f.name == "MirageJdtls.py" and mode != "full":
            continue
        if f.is_file() and f.suffix in {
            ".py",
            ".pyw",
            ".cs",
            ".png",
            ".ico",
            ".sublime-menu",
            ".sublime-commands",
            ".sublime-theme",
            ".sublime-color-scheme",
        }:
            if f.name == "Tab Context.sublime-menu" and (root / USER / f.name).exists():
                raw = target(root, USER / f.name).read_bytes()
                tabs = decode(raw)
                if not isinstance(tabs, list):
                    raise ValueError("Invalid Tab Context menu")
                if not any(
                    isinstance(item, dict) and item.get("command") == "compact_tab_popup" for item in tabs
                ):
                    add(USER / f.name, dump(tabs + decode(f.read_bytes())), raw)
            else:
                add(USER / f.relative_to(BASE / "preset"), f.read_bytes())
    if FROZEN:
        if (root / "MirageRuntime").exists() and any((root / "MirageRuntime").iterdir()):
            raise ValueError("MirageRuntime already exists. Uninstall previous release first.")
        runtime = Path(sys.executable).parent
        for f in sorted(runtime.rglob("*")):
            if f.is_file() and (
                f == Path(sys.executable) or f.relative_to(runtime).parts[0] == "_internal"
            ):
                add(Path("MirageRuntime") / f.relative_to(runtime), f.read_bytes())
        editor = Path(os.environ.get("MIRAGE_SETUP_EDITOR", ""))
        if editor.is_absolute() and editor.name.lower() == "sublime_text.exe":
            # A new portable installation is still staged under a temporary name.
            source = root.parent / editor.name if root.name.lower() == "data" else editor
            try:
                manager = runpy.run_path(str(BASE / "preset/CompactFrameSupport/launcher.py"))
                with tempfile.TemporaryDirectory() as tmp:
                    output = Path(tmp) / "MirageStart.exe"
                    manager["build"](source, output, editor)
                    payload = output.read_bytes()
            except (OSError, ValueError, subprocess.SubprocessError):
                print("Startup helper unavailable")
            else:
                add(Path("MirageRuntime/MirageStart.exe"), payload)
                print("@starter", hashlib.sha256(payload).hexdigest())
    keymap = read(target(root, USER / KEYS))
    current = decode(keymap) if keymap is not None else []
    if not isinstance(current, list):
        raise ValueError("Bad keymap")
    updated = current.copy()
    for binding in config("keys.json"):
        command = binding["command"]
        if command != "toggle_compact_window_frame" and mode != "full":
            continue
        if shortcut_taken(updated, binding):
            label = {"lsp_format_document": "LSP: Format File", "auto_complete": "Show Completions",
                     "toggle_compact_window_frame": "Toggle Title Bar"}[command]
            print("Existing shortcut preserved. Use command palette:", label)
        else:
            updated.append(binding)
    if updated != current:
        add(USER / KEYS, dump(updated), keymap)
    settings(PC, COMMON + (FULL if mode == "full" else []))
    settings("LocalizedMenu.sublime-settings", {"locale": "zh_CN"})
    settings("MirageWindow.sublime-settings", {"status_bar": False, "minimap": False})
    prefs = {
        "color_scheme": "ayu-mirage.sublime-color-scheme",
        "theme": "ayu-mirage.sublime-theme",
        "file_icon_theme": "A File Icon.sublime-file-icons",
        "font_size": 16,
        "match_brackets": False,
        "caret_style": "smooth",
        "caret_extra_width": 1,
        "caret_extra_top": 2,
        "caret_extra_bottom": 2,
        "compact_window_frame": True,
        "close_windows_when_empty": True,
        "hot_exit": "disabled",
        "hot_exit_projects": False,
        "themed_title_bar": False,
        "ui_native_titlebar": True,
    }
    if font_present():
        prefs["font_face"] = "Maple Mono NF CN"
    else:
        print("Optional Maple Mono NF CN not detected. Keeping your current font.")
    python = command_python()
    if python:
        prefs["mirage_python"] = python
    elif not FROZEN:
        prefs["compact_window_frame"] = False
    if mode == "full":
        prefs.update(word_wrap=True, wrap_width=0, index_files=True, show_definitions=False)
        prefs.update(auto_complete=False, auto_complete_delay=300, auto_complete_include_snippets=True,
                     auto_complete_include_snippets_when_typing=False, auto_complete_commit_on_tab=True)
        settings("LSP.sublime-settings", config("lsp.json"))
        capabilities = config("capabilities.json")
        for pkg in FULL:
            if not pkg.startswith("LSP-"):
                continue
            options = capabilities
            if pkg == "LSP-json":
                options = merge(options, {
                    "disabled_capabilities": {"completionProvider": {"triggerCharacters": True}}
                })
            elif pkg == "LSP-ruff":
                options = merge(options, config("ruff.json"))
            settings(pkg + ".sublime-settings", options)
        for program in ["node", "java"]:
            if not shutil.which(program):
                print(program + " missing from PATH. See README for language server requirements.")
    # The Windows bundle includes the unmodified upstream theme for the first frame.
    seed = BASE / "runtime" / AYU.name
    if seed.is_file() and not (root / AYU).exists() and not (root / "Packages/ayu").exists():
        add(AYU, seed.read_bytes())
    # Source installs and optional icon packages may still need Package Control.
    for package, fields in (("ayu", ("theme", "color_scheme")), ("A File Icon", ("file_icon_theme",))):
        if not (
            (package == "ayu" and str(AYU) in plan)
            or (root / "Installed Packages" / (package + ".sublime-package")).is_file()
            or (root / "Packages" / package).is_dir()
        ):
            pending = prefs.setdefault("mirage_pending_assets", {})
            for key in fields:
                pending[key] = prefs.pop(key)
    settings(PREFS, prefs)
    return plan


def install(root, mode):
    step(31, "check")
    backup = root / STATE
    if backup.exists():
        raise ValueError("Backup exists. Uninstall before reinstalling: " + str(backup))
    if not (
        (root / "Installed Packages/Package Control.sublime-package").is_file()
        or (root / "Packages/Package Control").is_dir()
    ):
        raise ValueError("In Sublime: Ctrl+Shift+P > Install Package Control. Exit Sublime, then retry.")
    plan = prepare(root, mode)
    step(38, "backup")
    entries = {}
    # Publish the restore point only after every original has been backed up.
    with tempfile.TemporaryDirectory(prefix=STATE + "-pending-", dir=root) as tmp:
        staged = Path(tmp)
        for name, (old, new, managed) in plan.items():
            if old is not None:
                atomic(staged / "before" / name, old)
            entries[name] = {
                "after": hashlib.sha256(new).hexdigest(),
                "managed": managed,
                "existed": old is not None,
            }
            if managed:
                atomic(staged / "applied" / name, new)
        atomic(staged / "manifest.json", dump(entries))
        staged.rename(backup)
    written = set()
    try:
        step(44, "write")
        for i, (name, (old, new, _)) in enumerate(plan.items(), 1):
            path = target(root, name)
            if read(path) != old:
                raise ValueError("Changed during installation: " + name)
            atomic(path, new)
            written.add(name)
            if i % 16 == 0 or i == len(plan):
                step(44 + 54 * i // len(plan), "write")
    except BaseException:
        uninstall(root, written=written)
        raise
    print("Installed", mode, "| Backup:", backup)
    print("Open Sublime and let Package Control finish. Restart once after packages install.")


def uninstall(root, *, written=None):
    rollback = written is not None
    if not rollback:
        step(31, "restore")
    backup = root / STATE
    if backup.resolve() != backup.absolute():
        raise ValueError("Linked backup: " + str(backup))
    manifest = backup / "manifest.json"
    if not manifest.is_file():
        raise ValueError("No active Mirage installation at " + str(root))
    entries = decode(manifest.read_bytes())
    changes = {}
    for name, entry in entries.items():
        if rollback and name not in written:
            continue
        path = target(root, name)
        actual = read(path)
        if actual is None:
            continue
        old = (backup / "before" / name).read_bytes() if entry["existed"] else None
        if actual == old:
            continue
        if path == root / AYU and not rollback:
            # Package Control owns this third-party package after installation.
            continue
        if hashlib.sha256(actual).hexdigest() == entry["after"]:
            changes[path] = old
        elif entry["managed"]:
            prior = decode(old) if old is not None else MISSING
            applied = decode((backup / "applied" / name).read_bytes())
            current = decode(actual)
            if path.name == PREFS:
                current.pop("mirage_frame_ready", None)
                for key, value in applied.pop("mirage_pending_assets", {}).items():
                    if key not in current.get("mirage_pending_assets", {}):
                        applied[key] = value
                current.pop("mirage_pending_assets", None)
            result = revert(prior, applied, current)
            changes[path] = old if result == prior else dump(result)
        else:
            print("Kept locally edited file:", path)
    if not rollback:
        # Restore only a launcher installed by this profile, before deleting its files.
        if str(USER / "MirageLauncher.py") in entries and (root / "MirageLauncher/state.json").is_file():
            manager = runpy.run_path(str(BASE / "preset/CompactFrameSupport/launcher.py"))
            manager["disable"](root)
        step(48, "restore")
    for path, data in changes.items():
        if data is not None:
            atomic(path, data)
    for i, (path, data) in enumerate(changes.items(), 1):
        if data is None:
            atomic(path, None)
        if not rollback and (i % 16 == 0 or i == len(changes)):
            step(48 + 50 * i // len(changes), "restore")
    parents = {d for path in changes for d in path.parents if d != root and root in d.parents}
    for d in sorted(parents, key=lambda x: len(x.parts), reverse=True):
        if d in [root / USER, root / "Packages"]:
            continue
        try:
            d.rmdir()
        except OSError:
            pass
    archive = backup.with_name(STATE + "-" + str(time.time_ns()))
    backup.rename(archive)
    print("Restored settings. Archived backup:", archive)
    print("Third-party packages and fonts are not deleted by this script.")


def main():
    if os.environ.get("MIRAGE_SETUP_PROGRESS") == "1":
        for stream in (sys.stdout, sys.stderr):
            if stream is not None:
                stream.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["--window"] and FROZEN:
        sys.argv.pop(1)
        runpy.run_path(str(Path(sys._MEIPASS) / "controls.pyw"), run_name="__main__")
        return
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["full", "appearance", "uninstall", "launcher"])
    parser.add_argument("--data", type=Path, help="Sublime data directory containing Packages")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.getwindowsversion().build < 22000:
        raise ValueError("Windows 11 required.")
    root = (args.data or Path(os.environ["APPDATA"]) / "Sublime Text").resolve()
    if not (root / "Packages").is_dir():
        raise ValueError("Start Sublime Text 4 once first. Missing " + str(root))
    if not args.data or root == (Path(os.environ["APPDATA"]) / "Sublime Text").resolve():
        processes = subprocess.check_output(
            [
                str(Path(os.environ["SystemRoot"]) / "System32/tasklist.exe"),
                "/FI",
                "IMAGENAME eq sublime_text.exe",
                "/NH",
            ],
            creationflags=0x08000000,
        )
        if b"sublime_text.exe" in processes.lower():
            raise ValueError("Save your documents and exit Sublime Text before continuing.")
    if args.mode == "uninstall":
        uninstall(root)
    elif args.mode == "launcher":
        if not (root / STATE / "manifest.json").is_file():
            raise ValueError("No active Mirage installation")
        manager = runpy.run_path(str(BASE / "preset/CompactFrameSupport/launcher.py"))
        manager["enable"](root, Path(os.environ["MIRAGE_SETUP_EDITOR"]))
    else:
        install(root, args.mode)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("Mirage:", exc, file=sys.stderr)
        sys.exit(1)
