"""One-shot formatters shared by the editor and the optional component manager."""

import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener

TIMEOUT = 12
NODE = "需要已安装的 Node.js 18 或更高版本（PATH）"
NPM = "https://registry.npmjs.org/"
PYPI = "https://files.pythonhosted.org/packages/"


def _npm(name, version, size, sha256):
    url = NPM + name + "/-/" + name.split("/")[-1] + "-" + version + ".tgz"
    return dict(package=name, version=version, size=size, sha256=sha256, url=url)


_PRETTIER = _npm("prettier", "3.10.3", 3320483, "ffa3b7561988ecf005bf73684c2a04364470f11c8c12834224bc8915d797467c")
_XML_DEPS = (
    _PRETTIER,
    _npm("@xml-tools/parser", "1.0.12", 10934, "cd301c11544f5f4da0272f6d3623ea39cfa68c85efe92e696d6d0be0fe629a84"),
    _npm("chevrotain", "7.1.1", 387384, "9cbea943f1aef15a1054d3e3d8f0cfb3736720ae77a926df9a83207f6bf522af"),
    _npm("regexp-to-ast", "0.5.0", 9035, "19a7f98b1610fb450eb0f584374ecae2d200f84c102f1ea6860c249b2c910c08"),
)


def _javascript(name, language, package, entry, deps=()):
    return dict(package, name=name, languages=(language,), requires=NODE, deps=deps,
                license="MIT + Apache-2.0" if deps else "MIT", entry="node_modules/" + package["package"] + "/" + entry,
                size=package["size"] + sum(dep["size"] for dep in deps))


CATALOG = {
    "ruff": dict(
        name="Ruff", version="0.17.8", languages=("python",), requires="", license="MIT",
        url=PYPI + "78/5d/dea1523ad4c93242561f12253f1abf8007da8f065670190e1262fc6144a5/ruff-0.17.8-py3-none-win_amd64.whl",
        size=10492674, sha256="8113402adfdac5d658656755bc8c56f457d28a9396aa6668c97d14df7f6a46d2",
        member="ruff-0.17.8.data/scripts/ruff.exe", entry="ruff.exe",
    ),
    "clang-format": dict(
        name="clang-format", version="23.1.8", languages=("c", "cpp", "java"), requires="",
        license="Apache-2.0 WITH LLVM-exception",
        url=PYPI + "8a/e1/810fcf95de967f8c47a9bdbc0f40193da8f18682d330a4f808f9e6d7c177/clang_format-23.1.8-py2.py3-none-win_amd64.whl",
        size=1536596, sha256="3d78c191de383c77c5e43d7405e15a2851220a1e2b99fb8626033612556d35f7",
        member="clang_format/data/bin/clang-format.exe", entry="clang-format.exe",
    ),
    "biome": dict(
        _npm("@biomejs/cli-win32-x64", "2.6.12", 35869961,
             "9ff3a33fc7b01fa7fe084708199983c869cc3b7fab5e7256eae189768955f194"),
        name="Biome", languages=("javascript", "typescript", "css"), requires="", license="MIT OR Apache-2.0",
        member="package/biome.exe", entry="biome.exe",
    ),
    "prettier": _javascript("Prettier", "html", _PRETTIER, "index.cjs"),
    "sql-formatter": _javascript(
        "sql-formatter", "sql",
        _npm("sql-formatter", "15.10.1", 560992, "5383940473026666d930731d49a8f764257362ccc7890c1a9443b4c4de54daea"),
        "dist/sql-formatter.min.cjs",
    ),
    "prettier-xml": _javascript(
        "Prettier + XML", "xml",
        _npm("@prettier/plugin-xml", "3.4.2", 13703, "20578d34ee77eb301bfbb837f3e655704df73a33c51fef097ea620ed3e848d2b"),
        "src/plugin.js", _XML_DEPS,
    ),
}


def tool_for(language):
    return next((key for key, spec in CATALOG.items() if language in spec["languages"]), None)


def _path_program(name, access=os.X_OK):
    # shutil.which may implicitly search the document's working directory on Windows.
    for directory in os.get_exec_path():
        base = Path(directory)
        if not base.is_absolute() or directory.startswith(("//", "\\\\")):
            continue
        path = base / name
        if path.is_file() and os.access(path, access):
            return str(path)
    return None


def _node():
    return _path_program("node.exe" if os.name == "nt" else "node")


def _run(argv, cwd, data=b""):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("NODE_", "BIOME_", "RUFF_"))}
    return subprocess.run(
        argv, cwd=cwd, env=env, input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=TIMEOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def missing_dependency(tool):
    if CATALOG[tool]["requires"]:
        node = _node()
        if node:
            with tempfile.TemporaryDirectory() as cwd:
                version = _run([node, "--version"], cwd)
            if not version.returncode and re.match(rb"v(1[89]|[2-9][0-9])\.", version.stdout):
                return None
        return NODE
    return None


def resolve(root, tool, configured=None):
    spec = CATALOG[tool]
    if configured:
        path = Path(configured)
        if path.is_absolute() and path.is_file() and (os.name != "nt" or path.suffix.lower() == Path(spec["entry"]).suffix):
            return str(path)
    local = managed(root, tool)
    if local:
        return local
    if not spec["requires"]:
        return _path_program(spec["entry"] if os.name == "nt" else tool)
    # Global npm modules only. Never invoke cmd wrappers, npx or package scripts.
    return _path_program(spec["entry"], os.R_OK) or _path_program("../lib/" + spec["entry"], os.R_OK)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("组件下载不接受重定向")


def _fetch(url, size):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc not in ("files.pythonhosted.org", "registry.npmjs.org")
            or not 0 < size <= 48 * 1024 * 1024):
        raise ValueError("不允许的组件来源或大小")
    with build_opener(_NoRedirect).open(url, timeout=35) as stream:
        return stream.read(size + 1)


def _unpack(package, size, folder):
    data = _fetch(package["url"], size)
    if len(data) != size or hashlib.sha256(data).hexdigest() != package["sha256"]:
        raise ValueError("组件大小或 SHA-256 校验失败")
    source = io.BytesIO(data)
    if package["url"].endswith(".whl"):
        with zipfile.ZipFile(source) as wheel:
            member = wheel.getinfo(package["member"])
            if member.file_size > 128 * 1024 * 1024:
                raise ValueError("组件文件过大")
            (folder / package["entry"]).write_bytes(wheel.read(member))
        return

    remaining = 128 * 1024 * 1024
    with tarfile.open(fileobj=source, mode="r:gz") as archive:
        for item in archive:
            if not item.isfile():
                continue
            if "member" in package:
                if item.name != package["member"]:
                    continue
                target = folder / package["entry"]
            else:
                # No extractall, filesystem links, platform paths or package lifecycle hooks.
                parts = item.name.split("/")
                if parts[0] != "package" or any(not re.fullmatch(r"[\w@-][\w.-]*", part) for part in parts):
                    raise ValueError("组件包路径异常")
                if not item.name.endswith((".js", ".mjs", ".cjs", "/package.json", "/LICENSE", "/LICENSE.txt",
                                           "/THIRD-PARTY-NOTICES.md")):
                    continue
                target = folder.joinpath("node_modules", package["package"], *parts[1:])
            remaining -= item.size
            if remaining < 0:
                raise ValueError("组件文件过大")
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(item) as src, target.open("xb") as dest:
                dest.write(src.read())


def _private(root, tool):
    if tool not in CATALOG:
        raise ValueError("未知格式化工具")
    base = Path(root).resolve()
    path = base / "Mirage Tools" / tool
    if path.resolve() != path:
        raise ValueError("组件目录不能包含重定向")
    return path


def _installed(folder):
    marker = folder / "current.json"
    if not marker.is_file():
        return None
    data = json.loads(marker.read_text(encoding="utf-8"))
    if not re.fullmatch(r"build-[a-z0-9_]+", data["folder"]):
        raise ValueError("组件记录异常")
    return data


def managed(root, tool):
    folder = _private(root, tool)
    data = _installed(folder)
    if data:
        path = folder / data["folder"] / CATALOG[tool]["entry"]
        if path.resolve() == path and path.is_file():
            return str(path)
    return None


def status(root, tool):
    if managed(root, tool):
        version = _installed(_private(root, tool))["version"]
        return "managed" if version == CATALOG[tool]["version"] else "update"
    return "external" if resolve(root, tool) else "missing"


def footprint(root, tool):
    folder = _private(root, tool)
    data = _installed(folder)
    if not data:
        return 0
    base = folder / data["folder"]
    paths = (base / name for name in data["files"])
    return sum(p.stat().st_size for p in paths if base in p.parents and p.resolve() == p and p.is_file())


def _cleanup(folder, data):
    if not data:
        return
    base = folder / data["folder"]
    if base.resolve() != base:
        return
    directories = {base}
    for relative, digest in data["files"].items():
        path = base / relative
        if base not in path.parents or path.resolve() != path or not path.is_file():
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            path.unlink()
        directories.update(p for p in path.parents if base in p.parents)
    for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
        try:
            directory.rmdir()
        except OSError:
            pass  # Foreign files must survive uninstall.


def install(root, tool):
    spec = CATALOG[tool]
    problem = missing_dependency(tool)
    if problem:
        raise RuntimeError(problem)
    folder = _private(root, tool)
    folder.mkdir(exist_ok=True, parents=True)
    previous = _installed(folder)
    # Activate the new directory with a single pointer replacement after all downloads.
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)
        deps = spec.get("deps", ())
        _unpack(spec, spec["size"] - sum(dep["size"] for dep in deps), stage)
        for dep in deps:
            _unpack(dep, dep["size"], stage)
        if not (stage / spec["entry"]).is_file():
            raise ValueError("组件缺少入口文件")
        files = {p.relative_to(stage).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in stage.rglob("*") if p.is_file()}
        active = folder / ("build-" + stage.name)
        data = dict(version=spec["version"], folder=active.name, files=files)
        marker = stage / "current.json"
        marker.write_text(json.dumps(data), encoding="utf-8")
        stage.rename(active)
        try:
            (active / "current.json").replace(folder / "current.json")
        except OSError:
            active.rename(stage)
            raise
    _cleanup(folder, previous)
    return managed(root, tool)


def remove(root, tool):
    folder = _private(root, tool)
    data = _installed(folder)
    if data:
        _cleanup(folder, data)
        (folder / "current.json").unlink()


_EXTENSIONS = {
    "python": ("py", "pyi"), "javascript": ("js", "jsx", "mjs", "cjs"),
    "typescript": ("ts", "tsx", "mts", "cts"), "css": ("css",), "java": ("java",),
    "c": ("c", "h"), "cpp": ("cpp", "hpp", "cc", "cxx", "hxx", "hh"),
}


def command(language, filename):
    extensions = _EXTENSIONS[language]
    suffix = Path(filename or "").suffix.lower().lstrip(".")
    name = "stdin." + (suffix if suffix in extensions else extensions[0])
    tool = tool_for(language)
    if tool == "ruff":
        return ["format", "--isolated", "--no-cache", "--stdin-filename", name, "-"]
    if tool == "biome":
        return ["format", "--use-editorconfig=false", "--stdin-file-path=" + name]
    return ["--style={BasedOnStyle: Google, SortIncludes: false, SortUsingDeclarations: false}",
            "--fail-on-incomplete-format", "--assume-filename=" + name]


_JS = """
const {createRequire} = require('node:module');
const {pathToFileURL} = require('node:url');
const [file, parser] = process.argv.slice(1);
const input = require('node:fs').readFileSync(0, 'utf8');
async function run() {
    // Resolve relative to this component, avoiding a package.json search above a UNC temp directory.
    const load = createRequire(file);
    if (parser === 'sql') return load(file).format(input, {language: 'sql'});
    const xml = parser === 'xml';
    const prettier = xml ? load('prettier') : load(file);
    const options = xml ? {
        plugins: [(await import(pathToFileURL(file))).default],
        xmlWhitespaceSensitivity: 'strict',
        embeddedLanguageFormatting: 'off'
    } : {htmlWhitespaceSensitivity: 'strict'};
    return prettier.format(input, {parser, ...options});
}
run().then(output => process.stdout.write(output)).catch(() => process.exitCode = 1);
"""


# clang-format can return success on a truncated compilation unit. Ignore
# comments and literals, including Java text blocks, when checking delimiters.
_TOKENS = re.compile(
    r'//[^\n]*|/\*.*?(?:\*/|\Z)|"""(?:\\.|(?!""")[^\\])*"""|'
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[(){}\[\]]', re.S,
)


def _xml(text):
    from xml.etree.ElementTree import ParseError, canonicalize

    if "<!DOCTYPE" in text:
        raise ValueError("为保护实体及外部引用，不处理含 DOCTYPE 的 XML")
    try:
        return canonicalize(text, with_comments=True)
    except ParseError as exc:
        raise ValueError("XML 结构不完整或标签不匹配") from exc


def validate_input(language, text):
    if language == "xml":
        _xml(text)
    if language in ("java", "cpp", "c"):
        stack = []
        pairs = {"(": ")", "[": "]", "{": "}"}
        for match in _TOKENS.finditer(text):
            token = match.group()
            if token in pairs:
                stack.append(pairs[token])
            elif token in pairs.values() and (not stack or stack.pop() != token):
                raise ValueError("源码括号不配对，请检查后再格式化")
        if stack:
            raise ValueError("源码括号不配对，请检查后再格式化")
    if language == "sql" and (not re.match(r"\s*(select|with)\b", text, re.I)
                              or re.search(r"[{}$]|<%|%>|;\s*\S|\b(procedure|function|begin|delimiter)\b", text, re.I)):
        raise ValueError("仅支持单条标准 SQL 查询，不处理模板或存储过程")



def validate_output(language, source, output):
    if language == "xml" and _xml(source) != _xml(output):
        raise ValueError("XML 格式化改变了文档内容，已保留原文")
    if "\x00" in output or (source.strip() and not output.strip()):
        raise ValueError("格式化结果异常")


def format_text(executable, language, text, filename):
    tool = tool_for(language)
    validate_input(language, text)
    if not Path(executable).is_absolute():
        raise ValueError("格式化工具必须使用绝对路径")
    if CATALOG[tool]["requires"]:
        problem = missing_dependency(tool)
        if problem:
            raise RuntimeError(problem)
        argv = [_node(), "-e", _JS, executable, language]
    else:
        argv = [executable] + command(language, filename)
    with tempfile.TemporaryDirectory() as cwd:
        if tool == "biome":
            config = Path(cwd) / "biome.json"
            config.write_text("{}", encoding="utf-8")
            argv.append("--config-path=" + str(config))
        result = _run(argv, cwd, text.encode("utf-8"))
    if result.returncode:
        raise RuntimeError(CATALOG[tool]["name"] + " 格式化失败，请检查语法和工具版本")
    output = result.stdout.decode("utf-8").replace("\r\n", "\n")
    validate_output(language, text, output)
    return output
