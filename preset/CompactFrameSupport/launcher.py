"""Optional per-profile launcher. Preserve UserChoice and custom open commands."""

import ctypes as c
import hashlib
import json
import os
import struct
import subprocess
import tempfile
import winreg
from pathlib import Path

APP = r"Software\Classes\Applications\sublime_text.exe"
OPEN = r"\shell\open\command"
USER = winreg.HKEY_CURRENT_USER


def read_command(hive, path):
    try:
        with winreg.OpenKey(hive, path) as key:
            return winreg.QueryValueEx(key, "")[0]
    except FileNotFoundError:
        return None


def current():
    return read_command(USER, APP + OPEN)


def original():
    return read_command(winreg.HKEY_CLASSES_ROOT, r"Applications\sublime_text.exe" + OPEN)


def notify():
    c.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def editor_icon(editor):
    # Keep every size and the original alpha channel. ExtractAssociatedIcon
    # can return only a 16-color 32px bitmap on Windows.
    ptr = c.c_void_p
    k = c.WinDLL("kernel32", use_last_error=True)
    for fn in (k.LoadLibraryExW, k.FindResourceW, k.LoadResource, k.LockResource):
        fn.restype = ptr
    module = ptr(k.LoadLibraryExW(str(editor), None, 0x22))  # data / image resources only
    if not module:
        raise c.WinError(c.get_last_error())

    def read(identifier, kind):
        resource = ptr(k.FindResourceW(module, identifier, kind))
        if not resource:
            raise c.WinError(c.get_last_error())
        size = k.SizeofResource(module, resource)
        address = k.LockResource(ptr(k.LoadResource(module, resource)))
        if not address or size <= 0:
            raise ValueError("Invalid icon resource")
        return c.string_at(address, size)

    groups = []

    @c.WINFUNCTYPE(c.c_int, ptr, ptr, ptr, c.c_ssize_t)
    def visit(handle, kind, name, unused):
        groups.append(c.wstring_at(name) if name > 65535 else name)
        return True

    try:
        if not k.EnumResourceNamesW(module, 14, visit, 0) or not groups:
            raise ValueError("Missing editor icon")
        group = read(groups[0], 14)
        count = struct.unpack_from("<H", group, 4)[0]
        header = bytearray(group[:6])
        images = bytearray()
        for index in range(count):
            start = 6 + 14 * index
            length, identifier = struct.unpack_from("<IH", group, start + 8)
            data = read(identifier, 3)
            if len(data) != length:
                raise ValueError("Invalid icon size")
            header += group[start : start + 12] + struct.pack("<I", 6 + 16 * count + len(images))
            images += data
        return bytes(header + images)
    finally:
        k.FreeLibrary(module)


def build(editor, output, installed_editor=None):
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    support = Path(__file__).parent
    template = (support / "MirageOpen.cs").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source = folder / "MirageOpen.cs"
        cover = folder / "StartupCover.cs"
        cover.write_bytes((support / cover.name).read_bytes())
        (folder / "sunset.png").write_bytes((support / "sunset.png").read_bytes())
        icon = folder / "Mirage.ico"
        template = template.replace("__MIRAGE_SHA256__", hashlib.sha256(editor.read_bytes()).hexdigest())
        source.write_text(template.replace("__MIRAGE_EDITOR__", str(installed_editor or editor)), encoding="utf-8")
        expected = (support / icon.name).read_bytes()
        icon.write_bytes(expected)
        subprocess.run(
            [
                str(compiler),
                "/nologo",
                "/target:winexe",
                "/platform:x64",
                "/optimize+",
                "/codepage:65001",
                "/resource:sunset.png,Mirage.Sunset",
                "/win32icon:" + str(icon),
                "/out:" + str(output),
                str(source),
                str(cover),
            ],
            cwd=tmp,
            capture_output=True,
            timeout=45,
            creationflags=0x08000000,
            check=True,
        )
        if editor_icon(output) != expected:
            raise ValueError("Launcher icon verification failed")


def command(exe):
    return '"{}" "%1"'.format(exe)


def location(root):
    path = root / "MirageLauncher"
    if path.resolve() != path.absolute():
        raise ValueError("Unexpected launcher directory")
    return path


def enable(root, editor):
    folder = location(root)
    editor = Path(editor)
    expected = (command(editor).casefold(), (str(editor) + ' "%1"').casefold())
    user_command = current()
    old = original()
    if (
        not editor.is_absolute()
        or editor.name.lower() != "sublime_text.exe"
        or not editor.is_file()
        or (user_command is not None and user_command != old)
        or not isinstance(old, str)
        or old.casefold() not in expected
    ):
        raise ValueError("需要当前 Sublime Text 的标准文件打开命令。已有自定义命令将保留。")
    folder.mkdir(exist_ok=True)
    exe = folder / "MirageOpen.exe"
    state = folder / "state.json"
    created = []
    try:
        # Publish without replacing a user file or a concurrent launcher's state.
        if os.path.lexists(exe) or os.path.lexists(state):
            raise FileExistsError("启动器文件已存在，请先检查或移走冲突文件：" + str(folder))
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            staged = Path(tmp) / exe.name
            build(editor, staged)
            staged.rename(exe)  # Windows rename fails if the destination exists.
            created.append(exe)
        record = {
            "before": old,
            "user_override": user_command is not None,
            "command": command(exe),
            "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
        }
        with state.open("x", encoding="utf-8") as stream:
            created.append(state)
            json.dump(record, stream, ensure_ascii=False)
        if current() != user_command or original() != old:
            raise ValueError("File association changed")
        with winreg.CreateKey(USER, APP + OPEN) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command(exe))
    except Exception:
        if current() != command(exe):
            for item in reversed(created):
                item.unlink(missing_ok=True)
            if not any(folder.iterdir()):
                folder.rmdir()
        raise
    notify()


def command_path(value):
    suffix = ' "%1"'
    if not isinstance(value, str) or not value.endswith(suffix):
        return None
    raw = value[:-len(suffix)]
    path = Path(raw.strip('"'))
    if not path.is_absolute() or raw not in (str(path), '"{}"'.format(path)):
        return None
    return path


def previous_command(info):
    # Older states only ever overrode the machine registration. Never put a
    # stale path or a command with extra arguments back into the registry.
    before = info.get("before")
    path = command_path(before)
    if info.get("user_override") and path and path.name.lower() == "sublime_text.exe" and path.is_file():
        return before
    return None


def disable(root):
    folder = location(root)
    exe = folder / "MirageOpen.exe"
    state = folder / "state.json"
    info = json.loads(state.read_text(encoding="utf-8"))
    recorded = info["command"]
    target = command_path(recorded)
    if (not target or target.parts[-2:] != ("MirageLauncher", "MirageOpen.exe")
            or recorded != command(target)):
        raise ValueError("Invalid launcher record")
    # A copied profile must not unregister a launcher in the original folder.
    active = current()
    if active == command(exe) or (active == recorded and not target.exists()):
        restore = previous_command(info)
        with winreg.OpenKey(USER, APP + OPEN, 0, winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
            if winreg.QueryValueEx(key, "")[0] == active:
                if restore is None:
                    winreg.DeleteValue(key, "")
                else:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, restore)
        for suffix in (OPEN, r"\shell\open", r"\shell", ""):
            with winreg.OpenKey(USER, APP + suffix) as key:
                if winreg.QueryInfoKey(key)[:2] != (0, 0):
                    break
            winreg.DeleteKey(USER, APP + suffix)
        notify()
    if str(exe).casefold() in str(current()).casefold():
        raise ValueError("Custom command still uses MirageOpen.exe")
    if exe.is_file() and hashlib.sha256(exe.read_bytes()).hexdigest() == info["sha256"]:
        exe.unlink()
    state.unlink()
    if not any(folder.iterdir()):
        folder.rmdir()
