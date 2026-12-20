import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WikiTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "wiki"

    def cli(self, action, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-m", "pustaka", action]
            + ([self.root] if action == "new" else ["-C", self.root])
            + list(args),
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, int(error is not None), result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout.strip()

    def test_new_preserves_existing(self):
        self.cli("new", "--name", "Tim: Riset", "--no-git")
        self.cli("check")
        self.cli("new", "--name", "Overwrite", error="File exists")
        self.assertIn("Tim: Riset", (self.root / "wiki.yaml").read_text())

    def test_new_ready_for_agents(self):
        url = "https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOp?usp=sharing"
        self.cli("new", "--name", "Elevance", "--drive", url, "--no-git")
        config = (self.root / "wiki.yaml").read_text()
        self.assertIn('root: "1AbCdEfGhIjKlMnOp"', config)
        self.assertIn("kind: google-drive", config)
        for home in (".claude/skills", ".agents/skills"):
            self.assertTrue((self.root / home / "pustaka/SKILL.md").is_file())
        self.assertIn(
            "# Elevance knowledge base", (self.root / "AGENTS.md").read_text()
        )
        self.assertEqual((self.root / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        self.cli("check")
        (self.root / ".claude/skills/pustaka/SKILL.md").write_text("old")
        self.cli("update-skill")
        self.assertIn(
            "name: pustaka", (self.root / ".claude/skills/pustaka/SKILL.md").read_text()
        )
        shutil.rmtree(self.root)
        self.cli("new", "--drive", "not a folder", error="not a Google Drive folder")
        self.assertFalse(self.root.exists())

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
