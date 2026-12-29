"""Linux side of Mirage's stdio adapter. Invoked by wsl.exe without a shell."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

SERVERS = {
    "LSP-pyright": "pyright-langserver",
    "LSP-typescript": "typescript-language-server",
    "LSP-html": "vscode-html-language-server",
    "LSP-css": "vscode-css-language-server",
    "LSP-json": "vscode-json-language-server",
    "LSP-ruff": "ruff",
    "LSP-jdtls": "jdtls",
}
UNC = re.compile(r"^//(wsl\.localhost|wsl\$)/([^/]+)(/.*)?$", re.IGNORECASE)
DRIVE = re.compile(r"^([a-zA-Z]):/")
URI_FIELDS = {"uri", "targetUri", "rootUri", "oldUri", "newUri", "documentUri",
              "scopeUri", "baseUri", "target", "triggerFiles", "workspaceFolders"}
PATH_FIELDS = {"rootPath", "bundles", "pythonPath", "python.pythonPath", "java.jdt.ls.java.home"}


def linux_path(path, distro):
    name = path.replace("\\", "/")
    match = UNC.match(name)
    if match:
        if match[2].casefold() != distro.casefold():
            raise ValueError("Different WSL distribution")
        return match[3] or "/"
    if DRIVE.match(name):
        return "/mnt/" + name[0].lower() + name[2:]
    if name.startswith("//"):
        raise ValueError("Unmapped network share")
    return name


class Paths:
    def __init__(self, distro, root):
        self.distro = distro
        match = UNC.match(root.replace("\\", "/"))
        self.host = match[1] if match else "wsl.localhost"
        self.original = {}

    def uri(self, value, outgoing):
        if not value.startswith("file:"):
            return value
        if not outgoing and value in self.original:
            return self.original[value]
        parts = urlsplit(value)
        path = unquote(parts.path)
        if outgoing:
            if parts.netloc:
                path = "//" + parts.netloc + path
            elif DRIVE.match(path[1:]):
                path = path[1:]
            path = linux_path(path, self.distro)
            result = "file://" + quote(path, safe="/:")
            if len(self.original) >= 4096:
                self.original.clear()
            self.original[result] = value
        elif re.match(r"^/mnt/[a-z](/|$)", path):
            result = "file:///" + path[5].upper() + ":" + quote(path[6:], safe="/:")
        elif path.startswith("/") and not parts.netloc:
            result = "file://" + self.host + "/" + quote(self.distro) + quote(path, safe="/:")
        else:
            return value
        if parts.fragment:
            result += "#" + parts.fragment
        return result

    def convert(self, value, outgoing, key=""):
        # Never rewrite arbitrary strings such as source code, edits or diagnostics.
        if isinstance(value, dict):
            result = {}
            for field, child in value.items():
                target = self.uri(field, outgoing) if key in ("changes", "relatedDocuments") else field
                if outgoing and field == "processId" and key == "params":
                    child = os.getpid()
                result[target] = self.convert(child, outgoing, field)
            return result
        if isinstance(value, list):
            return [self.convert(item, outgoing, key) for item in value]
        if isinstance(value, str):
            if key in URI_FIELDS:
                return self.uri(value, outgoing)
            if outgoing and key in PATH_FIELDS:
                return linux_path(value, self.distro)
        return value


def tool(name, cwd):
    mise = shutil.which("mise")
    if mise:
        result = subprocess.run([mise, "which", name], cwd=cwd, check=False, timeout=3, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        path = result.stdout.strip()
        if result.returncode == 0 and os.path.isabs(path) and os.access(path, os.X_OK):
            return path
    return shutil.which(name)


def probe(name, cwd):
    executable = SERVERS[name]
    result = {}
    if name != "LSP-ruff":
        runtime = "java" if name == "LSP-jdtls" else "node"
        binary = tool(runtime, cwd)
        if not binary:
            return None
        version = subprocess.run([binary, "-version" if runtime == "java" else "--version"],
                                 check=False, timeout=4, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, cwd=cwd)
        match = re.search(r'(?:version "|^v)(\d+)(?:\.(\d+))?', version.stdout, re.MULTILINE)
        minimum = {"LSP-jdtls": 25, "LSP-typescript": 20, "LSP-json": 18}.get(name, 14)
        if version.returncode or not match or int(match[1]) < minimum:
            return None
        if runtime == "java" and not Path(binary).resolve().with_name("javac").is_file():
            return None
        if name == "LSP-pyright" and int(match[1]) == 14 and int(match[2] or 0) < 18:
            return None
        result[runtime] = binary
        result["version"] = runtime + " " + match[1]
        os.environ["PATH"] = str(Path(binary).parent) + os.pathsep + os.environ["PATH"]
    server = tool(executable, cwd)
    if not server and name != "LSP-jdtls":
        return None
    result["server"] = server
    if name == "LSP-pyright":
        venv = Path(cwd) / ".venv/bin/python"
        result["python"] = str(venv) if venv.is_file() else tool("python", cwd) or shutil.which("python3")
    return result


def command(spec, cwd):
    name = spec["name"]
    server = spec["server"]
    if "node" in spec:
        os.environ["PATH"] = str(Path(spec["node"]).parent) + os.pathsep + os.environ["PATH"]
    if name != "LSP-jdtls":
        return [server, "server" if name == "LSP-ruff" else "--stdio"]
    os.environ["JAVA_HOME"] = str(Path(spec["java"]).resolve().parent.parent)
    os.environ["PATH"] = str(Path(spec["java"]).parent) + os.pathsep + os.environ["PATH"]
    key = hashlib.sha256((cwd + "\0" + str(spec["window"])).encode()).hexdigest()[:20]
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "sublime-mirage" / key
    cache.mkdir(parents=True, exist_ok=True)
    data = ["-data", str(cache / "workspace")]
    if server:
        return [server, *data]
    base = Path(linux_path(spec["jdtls"], spec["distro"]))
    jar = next((base / "plugins").glob("org.eclipse.equinox.launcher_*.jar"))
    config = cache / base.name
    config.mkdir(exist_ok=True)
    shutil.copyfile(base / "config_linux/config.ini", config / "config.ini")
    return [spec["java"], "--add-modules=ALL-SYSTEM", "--add-opens", "java.base/java.util=ALL-UNNAMED",
            "--add-opens", "java.base/java.lang=ALL-UNNAMED", "--add-opens", "java.base/sun.nio.fs=ALL-UNNAMED",
            "-Declipse.application=org.eclipse.jdt.ls.core.id1", "-Dosgi.bundles.defaultStartLevel=4",
            "-Declipse.product=org.eclipse.jdt.ls.core.product", "-Dfile.encoding=UTF-8",
            "-DwatchParentProcess=false", "-Xmx2G", "-jar", str(jar), "-configuration", str(config), *data]


def relay(source, sink, paths, outgoing):
    while True:
        length = None
        while True:
            line = source.readline(8192)
            if not line:
                return
            if not line.strip():
                break
            if line.lower().startswith(b"content-length:"):
                length = int(line.split(b":", 1)[1])
        if not length or not 0 < length <= 128 * 1024 * 1024:
            raise ValueError("Invalid LSP message size")
        payload = json.loads(source.read(length))
        mapped = paths.convert(payload, outgoing)
        raw = json.dumps(mapped, ensure_ascii=False, separators=(",", ":")).encode()
        sink.write(b"Content-Length: %d\r\n\r\n" % len(raw) + raw)
        sink.flush()


def serve(spec, cwd):
    paths = Paths(spec["distro"], spec["root"])
    child = subprocess.Popen(command(spec, cwd), cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def forward():
        try:
            # A server can exit while this thread still waits for the next frame.
            with os.fdopen(os.dup(sys.stdin.fileno()), "rb") as source:
                relay(source, child.stdin, paths, True)
        finally:
            child.stdin.close()

    threading.Thread(target=forward, daemon=True).start()
    try:
        relay(child.stdout, sys.stdout.buffer, paths, False)
    finally:
        try:
            child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
    return child.returncode


def main():
    action, raw = sys.argv[1:]
    spec = json.loads(raw)
    cwd = linux_path(spec["root"], spec["distro"]) or str(Path.home())
    if not os.path.isdir(cwd):
        return 1
    # Non-interactive WSL launches do not source the user's shell configuration.
    bins = [str(Path.home() / ".local/bin"), str(Path.home() / ".local/share/pnpm")]
    bins.extend(p for p in os.get_exec_path() if p.startswith("/") and not p.startswith("/mnt/"))
    os.environ.update(PATH=os.pathsep.join(bins), MISE_AUTO_INSTALL="0", MISE_YES="0")
    if action == "probe":
        print(json.dumps(probe(spec["name"], cwd)))
        return 0
    if action != "serve":
        return 1
    return serve(spec, cwd)


if __name__ == "__main__":
    sys.exit(main())
