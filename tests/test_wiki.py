import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/llm-wiki"


class WikiTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "wiki"
        self.skill = Path(temp.name) / "installed/llm-wiki"
        shutil.copytree(SKILL, self.skill)

    def cli(self, action, *args, error=None):
        result = subprocess.run(
            [sys.executable, self.skill / "scripts/wiki.py", action, self.root, *args],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, int(error is not None), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout.strip()

    def test_init_preserves_existing(self):
        self.cli("init", "--name", "Tim: Riset")
        self.cli("check")
        self.cli("init", "--name", "Overwrite", error="File exists")
        self.assertIn("Tim: Riset", (self.root / "wiki.yaml").read_text())

    def test_dependencies_offline(self):
        shutil.copytree(ROOT / "tests/fixtures/flat/wiki", self.root)
        for key in ["src-hours", "src-groups"]:
            self.assertEqual(self.cli("affected", key), "topics/visit.md")
        self.cli("affected", "unknown", error="unknown source")

    def test_corruption(self):
        shutil.copytree(ROOT / "tests/fixtures/flat/wiki", self.root)
        for name, old, new, error in [
            ("topics/visit.md", "src-hours", "src-none", "unknown source"),
            ("topics/visit.md", "id: visit", "id: src-hours", "duplicate id"),
            ("topics/visit.md", "hours.md", "gone.md", "broken"),
            (
                "sources/groups.md",
                'source_id: "groups.md"',
                'source_id: "hours.md"',
                "duplicate source",
            ),
            (
                "sources/groups.md",
                "provider: notes",
                "provider: elsewhere",
                "unknown provider",
            ),
            ("index.md", "topics/visit.md", "sources/index.md", "unreachable"),
        ]:
            with self.subTest(error=error):
                path = self.root / name
                original = path.read_text()
                path.write_text(original.replace(old, new))
                self.cli("check", error=error)
                path.write_text(original)

    def test_external_link(self):
        shutil.copytree(ROOT / "tests/fixtures/flat/wiki", self.root)
        (self.root.parent / "outside.md").touch()
        (self.root / "index.md").write_text("[external](../outside.md)")
        self.cli("check", error="external wiki link")
