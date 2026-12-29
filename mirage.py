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
MOUSE = "Default (Windows).sublime-mousemap"
MODES = ("light", "full", "appearance")
FULL = [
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
VERSION = "2.0.0"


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
        if (entry.get("command") == binding["command"]
                and binding["command"] not in ("mirage_goto_definition", "toggle_setting")):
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


def mouse_taken(current, binding):
    def chord(item):
        return item.get("button"), item.get("count", 1), sorted(item.get("modifiers", []))
    return any(chord(item) == chord(binding) for item in current if isinstance(item, dict))


def prepare(root, mode, originals=None, detached=()):
    if mode not in MODES:
        raise ValueError("Invalid profile")
    reading = mode != "appearance"
    plan = {}

    def prior(name):
        if originals is not None and str(name) in originals:
            return originals[str(name)]
        return read(target(root, name))

    def add(name, data, original=MISSING):
        # Preserve the same snapshot that was used to compute a settings merge.
        managed = original is not MISSING
        if not managed:
            path = target(root, name)
            original = prior(name)
            if original is not None and original != data:
                raise ValueError("Custom file already exists. Move it aside first: " + str(path))
        if original != data:
            plan[str(name)] = (original, data, managed)

    def settings(name, changes):
        raw = prior(USER / name)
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
        if not reading and f.name in {
            "MirageReading.py", "MirageReading.sublime-commands", "MirageFormat.py",
            "mirage_tools.py", "format_bridge.py",
        }:
            continue
        if mode != "full" and f.name in {
            "MirageJdtls.py", "MirageEnvironment.py", "MirageEnvironment.sublime-commands",
            "mirage_wsl.py", "Main.sublime-menu",
        }:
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
            if f.name == "Tab Context.sublime-menu" and prior(USER / f.name) is not None:
                raw = prior(USER / f.name)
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
        if originals is None and (root / "MirageRuntime").exists() and any((root / "MirageRuntime").iterdir()):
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
                if originals is not None and str(Path("MirageRuntime/MirageStart.exe")) in originals:
                    raise ValueError("Cannot rebuild startup helper")
                print("Startup helper unavailable")
            else:
                add(Path("MirageRuntime/MirageStart.exe"), payload)
                print("@starter", hashlib.sha256(payload).hexdigest())
    keymap = prior(USER / KEYS)
    current = decode(keymap) if keymap is not None else []
    if not isinstance(current, list):
        raise ValueError("Bad keymap")
    updated = current.copy()
    for binding in config("keys.json"):
        command = binding["command"]
        if command != "toggle_compact_window_frame" and not reading:
            continue
        if shortcut_taken(updated, binding):
            label = {"mirage_format": "Format File", "mirage_goto_definition": "Local Definition",
                     "toggle_setting": "Word Wrap", "jump_back": "Jump Back",
                     "jump_forward": "Jump Forward", "auto_complete": "Show Completions",
                     "toggle_compact_window_frame": "Toggle Title Bar"}[command]
            print("Existing shortcut preserved. Use command palette:", label)
        else:
            updated.append(binding)
    if updated != current:
        add(USER / KEYS, dump(updated), keymap)
    if reading:
        original = prior(USER / MOUSE)
        buttons = decode(original) if original else []
        if not isinstance(buttons, list):
            raise ValueError("Bad mousemap")
        extra = [item for item in config("mouse.json") if not mouse_taken(buttons, item)]
        if extra:
            add(USER / MOUSE, dump(buttons + extra), original)
    settings(PC, COMMON + (FULL if mode == "full" else []))
    settings("LocalizedMenu.sublime-settings", {"locale": "zh_CN"})
    settings("MirageWindow.sublime-settings", {
        "status_bar": False, "minimap": False, "close_folder_on_last_tab": reading,
        "reading": reading,
    })
    prefs = {
        "color_scheme": "ayu-mirage.sublime-color-scheme",
        "theme": "ayu-mirage.sublime-theme",
        "file_icon_theme": "A File Icon.sublime-file-icons",
        "font_size": 16,
        "line_padding_top": 1,
        "line_padding_bottom": 1,
        "draw_indent_guides": True,
        "indent_guide_options": ["draw_normal", "draw_active_single"],
        "caret_style": "smooth",
        "caret_extra_width": 1,
        "caret_extra_top": 2,
        "caret_extra_bottom": 2,
        "compact_window_frame": True,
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
    if reading:
        prefs.update(fallback_encoding="Chinese (GB18030)", show_encoding=True, show_line_endings=True, indent_subsequent_lines=True)
        prefs.update(close_windows_when_empty=True, hot_exit="disabled", hot_exit_projects=False)
        prefs.update(word_wrap=True, wrap_width=0, index_files=True, show_definitions=False)
        prefs.update(auto_complete=False, auto_complete_delay=300, auto_complete_include_snippets=True,
                     auto_complete_include_snippets_when_typing=False, auto_complete_commit_on_tab=True)
    if detached:
        # Package Control can leave downloads installed after a profile switch.
        # Disable only adapters we added, never the user's original packages.
        original = prior(USER / PREFS)
        ignored = decode(original).get("ignored_packages", []) if original else []
        prefs["ignored_packages"] = list(dict.fromkeys([*ignored, *sorted(detached)]))
    if mode == "full":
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


def write_backup(staged, plan, mode):
    entries = {}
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
    atomic(staged / "profile.txt", (VERSION + " " + mode).encode("ascii"))


def transition(before, after, current):
    """Apply only the differences between presets, leaving subsequent user changes alone."""
    if before == current:
        return after
    if isinstance(before, dict) and isinstance(current, dict) and (after is MISSING or isinstance(after, dict)):
        desired = {} if after is MISSING else after
        result = current.copy()
        for key in dict.fromkeys([*before, *desired]):
            value = transition(before.get(key, MISSING), desired.get(key, MISSING), current.get(key, MISSING))
            if value is MISSING:
                result.pop(key, None)
            else:
                result[key] = value
        return result
    if isinstance(before, list) and isinstance(current, list) and (after is MISSING or isinstance(after, list)):
        desired = [] if after is MISSING else after
        result = [v for v in current if v not in before or v in desired]
        for item in desired:
            if item in before or item in result:
                continue
            if isinstance(item, dict) and item.get("keys") and "command" in item and shortcut_taken(result, item):
                continue
            if isinstance(item, dict) and item.get("button") and mouse_taken(result, item):
                continue
            result.append(item)
        return result
    return current


def update_settings(name, applied, desired, actual):
    before = decode(applied)
    current = decode(actual)
    after = decode(desired) if desired is not None else MISSING
    if Path(name).name == PREFS:
        current.pop("mirage_frame_ready", None)
        for key, value in before.pop("mirage_pending_assets", {}).items():
            if key not in current.get("mirage_pending_assets", {}):
                before[key] = value
        current.pop("mirage_pending_assets", None)
        # Sublime may create ignored_packages after installation (e.g. Vintage).
        # Merge newly disabled adapters with that list instead of treating it as a replacement.
        if isinstance(after, dict) and "ignored_packages" in after and "ignored_packages" in current:
            before.setdefault("ignored_packages", [])
    result = transition(before, after, current)
    return desired if result == after else dump(result)


def maintain(root, mode):
    """Prepare the replacement against the original files, then commit with a recovery point."""
    step(31, "check")
    backup = root / STATE
    if backup.resolve() != backup.absolute():
        raise ValueError("Linked backup")
    metadata = backup / "profile.txt"
    if metadata.exists():
        version, installed = metadata.read_text(encoding="ascii").split()
        if tuple(map(int, version.split("."))) > tuple(map(int, VERSION.split("."))):
            raise ValueError("Already installed a newer version")
        if installed not in MODES:
            raise ValueError("Invalid profile")
    entries = decode((backup / "manifest.json").read_bytes())
    if not isinstance(entries, dict) or not entries or mode not in MODES:
        raise ValueError("Invalid installation record")
    originals, snapshot = {}, {}
    for name, entry in entries.items():
        path = target(root, name)
        if path == root / AYU:
            continue  # Package Control may have updated the bundled third-party theme.
        if not FROZEN and path.is_relative_to(root / "MirageRuntime"):
            raise ValueError("Use the Windows installer to update this runtime")
        actual = read(path)
        if actual is not None and not entry["managed"] and hashlib.sha256(actual).hexdigest() != entry["after"]:
            raise ValueError("Custom file already exists: " + name)
        snapshot[name] = actual
        originals[name] = (backup / "before" / name).read_bytes() if entry["existed"] else None

    detached = set()
    if mode != "full":
        for filename, key in ((PC, "installed_packages"), (PREFS, "ignored_packages")):
            name = str(USER / filename)
            if name not in originals:
                continue
            applied = (backup / "applied" / name).read_bytes()
            if hashlib.sha256(applied).hexdigest() != entries[name]["after"]:
                raise ValueError("Invalid applied settings: " + name)
            old = decode(originals[name] or b"{}")
            added = set(decode(applied).get(key, [])) - set(old.get(key, []))
            detached.update(added.intersection(FULL))
    plan = prepare(root, mode, originals, detached)
    starter = str(Path("MirageRuntime/MirageStart.exe"))
    if starter in originals and starter not in plan:
        raise ValueError("Cannot rebuild startup helper")
    changes = {}
    for name in dict.fromkeys([*plan, *originals]):
        if name in plan:
            old, desired, _ = plan[name]
        else:
            old = desired = originals[name]
        actual = snapshot.get(name, old)
        if name in originals and entries[name]["managed"] and actual is not None:
            applied = (backup / "applied" / name).read_bytes()
            if hashlib.sha256(applied).hexdigest() != entries[name]["after"]:
                raise ValueError("Invalid applied settings: " + name)
            if actual != applied:
                desired = update_settings(name, applied, desired, actual)
        if desired != actual:
            changes[target(root, name)] = actual, desired

    refresh_launcher(root, entries, plan, starter, changes)
    commit_update(root, backup, plan, mode, changes)


def refresh_launcher(root, entries, plan, starter, changes):
    # Both entry points use the same launcher template. Keep the existing association.
    state = root / "MirageLauncher/state.json"
    if state.exists() and starter in plan and str(USER / "MirageLauncher.py") in entries:
        exe = state.with_name("MirageOpen.exe")
        if any(p.resolve() != p.absolute() for p in (state, exe)):
            raise ValueError("Linked launcher")
        record = state.read_bytes()
        info = decode(record)
        if not isinstance(info, dict) or not info.get("sha256") or not info.get("command"):
            raise ValueError("Invalid launcher record")
        payload = read(exe)
        if payload is not None and hashlib.sha256(payload).hexdigest() != info["sha256"]:
            raise ValueError("Custom file already exists: " + str(exe))
        updated = plan[starter][1]
        info["sha256"] = hashlib.sha256(updated).hexdigest()
        changes[exe] = payload, updated
        changes[state] = record, dump(info)


def commit_update(root, backup, plan, mode, changes):
    step(38, "backup")
    pending = Path(tempfile.mkdtemp(prefix=STATE + "-pending-", dir=root))
    # Archive the previous manifest and originals just as uninstall does.
    previous = backup.with_name(STATE + "-" + str(time.time_ns()))
    staged = pending / "next"
    written = []
    cleanup = True
    archived = False
    try:
        write_backup(staged, plan, mode)
        for path, (actual, _) in changes.items():
            if actual is not None:
                atomic(pending / "rollback" / path.relative_to(root), actual)
        step(44, "write")
        try:
            for i, (path, (actual, desired)) in enumerate(changes.items(), 1):
                if read(path) != actual:
                    raise ValueError("Changed during installation: " + str(path))
                atomic(path, desired)
                written.append(path)
                if i % 16 == 0 or i == len(changes):
                    step(44 + 54 * i // len(changes), "write")
            backup.rename(previous)
            archived = True
            staged.rename(backup)
        except BaseException:
            cleanup = False
            if archived:
                previous.rename(backup)
            incomplete = []
            for path in reversed(written):
                try:
                    if read(path) != changes[path][1]:
                        incomplete.append(path)
                    else:
                        atomic(path, changes[path][0])
                except OSError:
                    incomplete.append(path)
            if incomplete:
                raise ValueError("Rollback incomplete. Recovery files: " + str(pending))
            cleanup = True
            raise
    finally:
        if cleanup:
            shutil.rmtree(pending, ignore_errors=True)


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
    with tempfile.TemporaryDirectory(prefix=STATE + "-pending-", dir=root) as tmp:
        staged = Path(tmp)
        write_backup(staged, plan, mode)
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


def tool_action(root, mode, tool):
    record = root / STATE / "profile.txt"
    if not record.is_file() or record.read_text(encoding="ascii").split()[-1:] not in (["light"], ["full"]):
        raise ValueError("请先安装轻量体验。")
    # Use the bundled manager, never load code from the selected data directory.
    manager = runpy.run_path(str(BASE / "preset/CompactFrameSupport/mirage_tools.py"))
    catalog = manager["CATALOG"]
    if mode == "tools":
        for key, info in catalog.items():
            size = "{:.2f} MB".format(info["size"] / (1024 * 1024))
            state = manager["status"](root, key)
            source = info["url"]
            if state == "external":
                source = manager["resolve"](root, key) or "PATH"
            elif state in ("managed", "update"):
                mb = manager["footprint"](root, key) / (1024 * 1024)
                size = "占用 {:.2f} MB，下载 {}".format(mb, size)
            print("\t".join((key, info["name"], info["version"], state, size, source)))
    elif tool not in catalog:
        raise ValueError("未知的格式化工具。")
    elif mode == "tool-install":
        manager["install"](root, tool)
    elif mode == "tool-remove":
        manager["remove"](root, tool)
    else:
        raise ValueError("未知组件操作。")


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
    actions = ("tools", "tool-install", "tool-remove")
    parser.add_argument("mode", choices=[*MODES, *actions, "uninstall", "launcher", *("update-" + m for m in MODES)])
    parser.add_argument("--tool", help="Optional formatter identifier")
    parser.add_argument("--data", type=Path, help="Sublime data directory containing Packages")
    args = parser.parse_args()
    if sys.platform != "win32" or sys.getwindowsversion().build < 22000:
        raise ValueError("Windows 11 required.")
    root = (args.data or Path(os.environ["APPDATA"]) / "Sublime Text").resolve()
    if not (root / "Packages").is_dir():
        raise ValueError("Start Sublime Text 4 once first. Missing " + str(root))
    if args.mode.startswith("update-") or not args.data or root == (Path(os.environ["APPDATA"]) / "Sublime Text").resolve():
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
    if args.mode in actions:
        tool_action(root, args.mode, args.tool)
    elif args.mode == "uninstall":
        uninstall(root)
    elif args.mode.startswith("update-"):
        maintain(root, args.mode[7:])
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
