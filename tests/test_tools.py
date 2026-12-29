import hashlib
import importlib.util
import io
import os
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

_path = Path(__file__).resolve().parents[1] / "preset/CompactFrameSupport/mirage_tools.py"
_spec = importlib.util.spec_from_file_location("mirage_tools", _path)
tools = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tools)


class ToolTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        env = patch.dict(os.environ, PATH="")
        env.start()
        self.addCleanup(env.stop)

    def fake_tool(self, name, code="cat"):
        path = self.root / name
        path.write_text("#!/bin/sh\n" + code + "\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def test_path_never_uses_current_or_relative_folders(self):
        exe = self.fake_tool("ruff.exe" if os.name == "nt" else "ruff")
        with patch.dict(os.environ, PATH=os.pathsep.join(["", ".", "bin"])):
            self.assertIsNone(tools.resolve(self.root, "ruff"))
            self.assertIsNone(tools.resolve(self.root, "ruff", "bin/ruff"))
            self.assertEqual(tools.resolve(self.root, "ruff", str(exe)), str(exe))
        if os.name == "nt":
            system = Path(os.environ["SystemRoot"]) / "System32"
            with patch.dict(os.environ, PATH=str(system)):
                self.assertEqual(tools._path_program("where.exe"), str(system / "where.exe"))
        with patch.dict(os.environ, PATH=str(self.root)):
            if str(self.root).startswith(("//", "\\\\")):
                self.assertIsNone(tools.resolve(self.root, "ruff"))
                self.assertEqual(tools.status(self.root, "ruff"), "missing")
                return
            self.assertEqual(tools.resolve(self.root, "ruff"), str(exe))
            self.assertEqual(tools.status(self.root, "ruff"), "external")
            tools.remove(self.root, "ruff")
            self.assertTrue(exe.exists())

    def test_missing_node_blocks_install_before_network(self):
        for tool in ("prettier", "sql-formatter", "prettier-xml"):
            self.assertIn("Node", tools.missing_dependency(tool))
            with self.assertRaisesRegex(RuntimeError, "Node"):
                tools.install(self.root, tool)

    def test_language_dispatch_and_safe_synthetic_filename(self):
        for tool, langs in {
            "ruff": ["python"], "biome": ["javascript", "typescript", "css"],
            "clang-format": ["java", "c", "cpp"], "prettier": ["html"],
            "sql-formatter": ["sql"], "prettier-xml": ["xml"],
        }.items():
            for lang in langs:
                self.assertEqual(tools.tool_for(lang), tool)
        self.assertIsNone(tools.tool_for("json"))
        for lang, suffix in (("typescript", ".tsx"), ("python", ".pyi"), ("cpp", ".hpp")):
            args = " ".join(tools.command(lang, "/private/user/--write" + suffix))
            self.assertNotIn("private", args)
            self.assertNotIn("--write", args)
            self.assertIn(suffix, args)

    @unittest.skipIf(os.name == "nt", "POSIX shell fixture")
    def test_read_stdin_only_and_isolate_cwd(self):
        fake = self.fake_tool("ruff", '/bin/pwd; /bin/cat')
        result = tools.format_text(str(fake), "python", "中文\n", str(self.root / "secret.py"))
        cwd, content = result.split("\n", 1)
        self.assertFalse(Path(cwd).exists())
        self.assertEqual(content, "中文\n")

    @unittest.skipIf(os.name == "nt", "POSIX shell fixture")
    def test_discard_partial_empty_corrupt_and_late_results(self):
        for script in ("echo partial; exit 1", "exit 0", r"printf '\377'", "/bin/sleep 1"):
            exe = self.fake_tool("ruff", script)
            with patch.object(tools, "TIMEOUT", 0.1):
                with self.assertRaises((ValueError, RuntimeError, subprocess.TimeoutExpired)):
                    tools.format_text(str(exe), "python", "print(42)", "secret.py")

    def test_sql_rejects_templates_routines_and_multiple_statements(self):
        for source in ("CALL x()", "SELECT {{name}}", "SELECT 1; DROP TABLE t", "SELECT ${name}"):
            with self.assertRaises(ValueError):
                tools.format_text(str(self.root / "tool"), "sql", source, "a.sql")

    def install_fixture(self, content=b"version one", *, corrupt=False):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as wheel:
            wheel.writestr("ruff-0.17.8.data/scripts/ruff.exe", content)
            wheel.writestr("../../not-managed", b"bad")
        data = archive.getvalue()
        digest = hashlib.sha256(data).hexdigest()
        with patch.dict(tools.CATALOG["ruff"], size=len(data), sha256=digest), \
                patch.object(tools, "_fetch", return_value=b"x" * len(data) if corrupt else data):
            tools.install(self.root, "ruff")

    def test_corrupt_update_and_offline_install_preserve_existing_version(self):
        self.install_fixture()
        path = Path(tools.managed(self.root, "ruff"))
        self.assertEqual(tools.status(self.root, "ruff"), "managed")
        with patch.dict(tools.CATALOG["ruff"], version="new"):
            self.assertEqual(tools.status(self.root, "ruff"), "update")
        with self.assertRaisesRegex(ValueError, "SHA"):
            self.install_fixture(corrupt=True)
        with patch.object(tools, "_fetch", side_effect=OSError("offline")):
            with self.assertRaises(OSError):
                tools.install(self.root, "ruff")
        self.assertEqual(Path(tools.resolve(self.root, "ruff")), path)
        self.assertEqual(path.read_bytes(), b"version one")
        self.assertEqual(tools.footprint(self.root, "ruff"), 11)
        self.assertFalse(list(self.root.rglob("not-managed")))

    def test_reinstall_and_removal_preserve_foreign_files(self):
        self.install_fixture()
        first = Path(tools.managed(self.root, "ruff"))
        keep = first.with_name("mine.txt")
        keep.write_bytes(b"personal")
        self.install_fixture(b"version two")
        self.assertFalse(first.exists())
        latest = Path(tools.resolve(self.root, "ruff"))
        self.assertEqual(latest.read_bytes(), b"version two")
        tools.remove(self.root, "ruff")
        self.assertFalse(latest.exists())
        self.assertEqual(tools.status(self.root, "ruff"), "missing")
        self.assertEqual(keep.read_bytes(), b"personal")

    def test_no_redirects_or_unbounded_downloads(self):
        with self.assertRaises(ValueError):
            tools._fetch("https://example.org/ruff.whl", 25)
        with self.assertRaises(ValueError):
            tools._fetch("http://files.pythonhosted.org/ruff.whl", 25)
        with self.assertRaises(ValueError):
            tools._fetch("https://files.pythonhosted.org/ruff.whl", 2**40)

    def test_invalid_markup_and_incomplete_blocks_are_rejected_before_invocation(self):
        for language, source in (("java", "class Main { void f() {"),
                                 ("c", "int main( { }"), ("cpp", "std::vector<int> v = {1;"),
                                 ("xml", "<a></b>"), ("xml", "<!DOCTYPE x><x/>")):
            with self.subTest(language=language), self.assertRaises(ValueError):
                tools.validate_input(language, source)
        tools.validate_input("java", 'class Main { /* { */ String v = "}"; // [\n }')
        tools.validate_input("cpp", '#define X(x) ((x)+1)\nint main() { char ch=\'}\'; }')

    def test_xml_preserves_mixed_content_and_space(self):
        before = '<a x="1" xml:space="preserve"> text <b/>  c<![CDATA[ X ]]></a>'
        tools.validate_output("xml", before, before.replace("<b/>", "<b />"))
        with self.assertRaises(ValueError):
            tools.validate_output("xml", before, before.replace("  c", " c"))

    def test_global_module_lookup_does_not_require_node_script_executable_bit(self):
        module = self.root / "node_modules/prettier/index.cjs"
        module.parent.mkdir(parents=True)
        module.write_bytes(b"")
        with patch.dict(os.environ, PATH=str(self.root)):
            if str(self.root).startswith(("//", "\\\\")):
                self.assertIsNone(tools.resolve(self.root, "prettier"))
            else:
                self.assertEqual(tools.resolve(self.root, "prettier"), str(module))


@unittest.skipUnless(os.environ.get("MIRAGE_TOOL_FIXTURES"), "requires isolated local formatter archives")
class FormatterIntegration(unittest.TestCase):
    """Offline. Set MIRAGE_TOOL_FIXTURES to a directory of the pinned downloads.

    Outside Windows, also provide Linux binaries named ruff, biome and clang-format in that directory.
    """

    def test_format_each_language_twice_and_reject_invalid_input(self):
        samples = {
            "python": ("def add(x:int,y=1):return x+y  # 中文", "# 中文", "def abc(a:"),
            "javascript": ("const hi=(name)=>`Hello   ${name}`;", "`Hello   ${name}`", "const ="),
            "typescript": ("type T={x:number};const x:T={x:2}", "x: number", "type T={"),
            "css": (".b {color:red; &:hover { color:green } }", "&:hover", ".a {color: ;"),
            "java": ('@Test\nrecord User(String name,int age){\nString describe(){return """\n  A\n    B\n  """;}\n}',
                     '"""\n  A\n    B\n  """', "class A { void f() {"),
            "html": ('<div>a <b>b</b> c</div><pre>  hi   hello\n world </pre><script>let x=1;</script>'
                     '<style>p{color:red}</style>', '  hi   hello\n world ', '</missing>'),
            "xml": ('<a   x="1" xml:space="preserve">a <b/> c<![CDATA[ here  ]]></a>',
                    ' c<![CDATA[ here  ]]>', '<a></b>'),
            "sql": ("select id,name from users where name='a   b';", "'a   b'", "select ("),
        }
        for language in ("c", "cpp"):
            samples[language] = ('#include "z.h"\n#include "a.h"\n#define SUM(x,y) ((x)+(y))\nint sum(){return SUM(1,2);}',
                                 '#include "z.h"\n#include "a.h"', 'int main( {')
        archives = Path(os.environ["MIRAGE_TOOL_FIXTURES"]).resolve()
        with tempfile.TemporaryDirectory() as folder:
            for tool, info in tools.CATALOG.items():
                def fetch(url, size):
                    return (archives / url.split("/")[-1]).read_bytes()
                with patch.object(tools, "_fetch", fetch):
                    exe = tools.install(folder, tool)
                if os.name != "nt" and not info["requires"]:
                    exe = str(archives / tool)
                for language in info["languages"]:
                    with self.subTest(language=language):
                        source, preserved, invalid = samples[language]
                        output = tools.format_text(exe, language, source, "")
                        self.assertNotEqual(output, source)
                        self.assertIn(preserved, output)
                        self.assertEqual(tools.format_text(exe, language, output, ""), output)
                        with self.assertRaises((ValueError, RuntimeError)):
                            tools.format_text(exe, language, invalid, "")
                tools.remove(folder, tool)
                self.assertIsNone(tools.managed(folder, tool))
