"""Build the optional Windows x64 runtime with PyInstaller in an isolated venv."""

import importlib.metadata
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "build"
out.mkdir(exist_ok=True, parents=True)
subprocess.run(
    [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--log-level",
        "WARN",
        "--noupx",
        "--icon",
        str(root / "preset/CompactFrameSupport/Mirage.ico"),
        "--name",
        "Mirage",
        "--onedir",
        "--distpath",
        str(out / "dist"),
        "--workpath",
        str(out / "work"),
        "--specpath",
        str(out),
        "--hidden-import",
        "tkinter.font",
        "--hidden-import",
        "queue",
        "--hidden-import",
        "ctypes.wintypes",
        "--hidden-import",
        "winreg",
        "--hidden-import",
        "preset.CompactFrameSupport.mirage_tools",
        "--add-data",
        str(root / "preset/CompactFrameSupport/controls.pyw") + ";.",
        str(root / "mirage.py"),
    ],
    check=True,
    cwd=out,
)
licenses = out / "dist/Mirage/_internal/NOTICE"
licenses.mkdir(exist_ok=True)
base = Path(sys.base_prefix)
shutil.copyfile(base / "LICENSE.txt", licenses / "Python.txt")
shutil.copyfile(base / "tcl/tk8.6/license.terms", licenses / "Tcl-Tk.txt")
dist = importlib.metadata.distribution("pyinstaller")
license_file = next(f for f in dist.files if f.name == "COPYING.txt" and ".dist-info" in str(f))
shutil.copyfile(dist.locate_file(license_file), licenses / "PyInstaller.txt")
print("Copy dist/Mirage as runtime/ alongside the source files before zipping.")
