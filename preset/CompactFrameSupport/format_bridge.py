"""One-shot WSL formatter discovery. No shell, document paths or project-side scripts."""
import os
from pathlib import Path
import re
import subprocess

UNC = re.compile(r'^//(?:wsl\.localhost|wsl\$)/([^/]+)(?:/|$)', re.I)
# Use a trusted working directory for mise and a clean temp directory for the formatter.
PROBE = """
import os, pathlib, shutil, subprocess, sys
home = pathlib.Path.home()
paths = [str(home / '.local/bin'), str(home / '.cargo/bin'), '/usr/local/bin', '/usr/bin', '/bin']
os.environ['PATH'] = ':'.join(paths)
tool = sys.argv[1]
exe = shutil.which(tool)
if not exe and shutil.which('mise'):
    result = subprocess.run(['mise','which',tool], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=3, text=True)
    if result.returncode == 0:
        exe = result.stdout.strip()
if exe and os.path.isabs(exe) and os.access(exe, os.X_OK):
    print(exe)
"""
FORMAT = """
import os, pathlib, subprocess, sys, tempfile
with tempfile.TemporaryDirectory() as cwd:
    args = sys.argv[1:]
    if args[1:2] == ['format'] and '--use-editorconfig=false' in args:
        config = pathlib.Path(cwd) / 'biome.json'
        config.write_text('{}')
        args.append('--config-path=' + str(config))
    sys.exit(subprocess.run(args, cwd=cwd, timeout=12).returncode)
"""


def invoke(argv, data=None):
    proc = subprocess.run(argv, input=data if data is not None else b'',
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          timeout=16 if data is not None else 6,
                          creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if proc.returncode:
        if data is not None:
            raise RuntimeError('WSL 格式化失败，请检查语法及工具版本。')
        return ''
    encoding = 'utf-16-le' if data is None and b'\0' in proc.stdout else 'utf-8'
    return proc.stdout.decode(encoding).lstrip('\ufeff')


def distributions(exe, filename, settings):
    path = filename.replace('\\', '/')
    match = UNC.match(path)
    if path.startswith('//') and not match:
        return []
    target = match[1] if match else settings.get('distribution', '')
    flags = [] if settings.get('wake_wsl') else ['--running']
    names = invoke([exe, '--list', '--quiet'] + flags)
    return [d for d in names.splitlines() if re.fullmatch(r'[\w.][\w .-]*', d)
            and not d.lower().startswith('docker-desktop')
            and (not target or d.casefold() == target.casefold())]


def locate(tool, filename, settings, exe=None):
    if exe is None:
        exe = str(Path(os.environ.get('SystemRoot', '')) / 'System32/wsl.exe')
        if not Path(exe).is_absolute() or not Path(exe).is_file():
            return None
    try:
        for distro in distributions(exe, filename, settings):
            args = [exe, '--distribution', distro, '--cd', '/', '--exec',
                    '/usr/bin/python3', '-I', '-B', '-c']
            path = invoke(args + [PROBE, tool]).strip()
            if path.startswith('/') and '\n' not in path:
                return lambda flags, text: invoke(args + [FORMAT, path] + flags, text.encode('utf-8'))
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        pass
    return None
