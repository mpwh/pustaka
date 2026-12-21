import shutil
import tempfile
import unittest
from pathlib import Path

from pustaka.core import Wiki, load

BASE = Path(__file__).resolve().parents[1]
MEETING = "src-staff-meeting-2026-11-12"


class SourceLifecycle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "harbor"
        shutil.copytree(BASE / "examples/01-local-notes", self.root)
        self.wiki = Wiki(self.root)
        self.pages = self.root / "wiki"

    def test_sources_list(self):
        sources = {s["id"]: s for s in self.wiki.query("sources")["sources"]}
        self.assertEqual(len(sources), 4)
        self.assertEqual(
            sources[MEETING]["used_by"],
            ["decisions/saturday-opening-time.md", "topics/planning-a-visit.md"],
        )
        self.assertEqual(sources["src-group-visits"]["provider"], "local")

    def test_archive_source(self):
        result = self.wiki.archive(MEETING, "Superseded by the 2027 hours notice")
        self.assertEqual(result["archived"], [MEETING, "saturday-opening-time"])
        self.assertEqual(result["stale"], ["topics/planning-a-visit.md"])
        load(self.root)

        moved = self.pages / f"archive/sources/{MEETING}.md"
        decision = self.pages / "archive/decisions/saturday-opening-time.md"
        self.assertFalse((self.pages / f"sources/{MEETING}.md").exists())
        self.assertIn(
            "archived_reason: Superseded by the 2027 hours notice", moved.read_text()
        )
        self.assertIn("status: archived", decision.read_text())
        self.assertIn(
            f"](../sources/{MEETING}.md)", decision.read_text()
        )  # both moved together

        topic = (self.pages / "topics/planning-a-visit.md").read_text()
        self.assertIn("status: stale", topic)
        self.assertIn("../archive/decisions/saturday-opening-time.md", topic)

        index = (self.pages / "index.md").read_text()
        self.assertNotIn("saturday-opening-time", index)
        self.assertIn("](archive/index.md)", index)
        archive = (self.pages / "archive/index.md").read_text()
        self.assertIn("Superseded by the 2027 hours notice", archive)
        self.assertIn(f"relied only on {MEETING}", archive)
        sources = (self.pages / "sources/index.md").read_text()
        self.assertNotIn(MEETING, sources)
        self.assertIn("src-group-visits.md", sources)

        self.assertEqual(self.wiki.query("index")["archived"], 2)
        self.assertFalse(self.wiki.query("search", "volunteer")["results"])
        self.assertTrue(
            self.wiki.query("search", "volunteer", include_archived=True)["results"]
        )
        self.assertEqual(len(self.wiki.query("sources")["sources"]), 3)
        self.assertIn("status: archived", self.wiki.query("read", MEETING)["markdown"])
        self.assertIn(f"archive {MEETING}", (self.pages / "log.md").read_text())

        with self.assertRaisesRegex(ValueError, "already archived"):
            self.wiki.archive(MEETING, "again")

        # The agent rewrites the stale page without the retired source.
        page = self.wiki.query("read", "planning-a-visit")
        self.wiki.write(
            "update",
            id="planning-a-visit",
            title="Planning a visit",
            etag=page["etag"],
            body="Saturday opens at 10:00 ([hours](../sources/src-opening-hours.md)).",
            sources=["src-opening-hours"],
        )
        self.assertIn(
            "status: current", self.wiki.query("read", "planning-a-visit")["markdown"]
        )
        load(self.root)

    def test_archive_rules(self):
        with self.assertRaisesRegex(ValueError, "reason"):
            self.wiki.archive("src-group-visits", " ")
        with self.assertRaisesRegex(ValueError, "unknown page"):
            self.wiki.archive("nope", "x")
        flat = self.root.parent / "flat"
        shutil.copytree(BASE / "tests/fixtures/flat/wiki", flat)
        with self.assertRaisesRegex(ValueError, "nested"):
            Wiki(flat).archive("src-hours", "x")

    def test_new_source_listed_in_sources_index(self):
        (self.root / "raw/bikes.md").write_text("Bikes park in the north lot.")
        self.wiki.write(
            "ingest",
            id="src-bikes",
            title="Bicycle parking",
            body="North lot.",
            provider="local",
            source_id="bikes.md",
            locator="bikes.md",
        )
        self.assertNotIn("src-bikes", (self.pages / "index.md").read_text())
        self.assertIn(
            "[Bicycle parking](src-bikes.md)",
            (self.pages / "sources/index.md").read_text(),
        )
        self.assertIn("](sources/index.md)", (self.pages / "index.md").read_text())
        load(self.root)
