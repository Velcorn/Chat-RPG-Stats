import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent / "site"


def check_node(source: str, name: str):
    """node --check on a module file (import and export allowed)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        path.write_text(source, "utf-8")
        return subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SiteTests(unittest.TestCase):
    def inline_scripts(self) -> list[str]:
        html = (ROOT / "index.html").read_text("utf-8")
        return [body for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", html, re.S)
                if "src=" not in attrs]

    def test_the_page_scripts_parse(self):
        scripts = self.inline_scripts()
        self.assertTrue(scripts, "no inline script in index.html")
        for i, script in enumerate(scripts):
            result = check_node(script, f"page{i}.mjs")  # module syntax, like the page uses it
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_modules_parse(self):
        js = ROOT / "js"
        modules = sorted(js.glob("*.mjs")) if js.exists() else []
        if not modules:
            self.skipTest("no site/js modules yet")
        for mjs in modules:
            result = check_node(mjs.read_text("utf-8"), mjs.name)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_module_tests_run(self):
        tests = ROOT / "tests"
        if not tests.exists():
            self.skipTest("no site/tests directory yet")
        # Node 22 treats a directory argument as a module path.
        modules = sorted(tests.glob("*.test.mjs"))
        self.assertTrue(modules, "no module tests found")
        result = subprocess.run(["node", "--test", *modules], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, (result.stdout + result.stderr)[-2000:])
