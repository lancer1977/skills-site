import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from export_approved_skill import stage


class ApprovedExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        self.out = self.root / "out"
        self.raw = b"---\nname: elicit\ndescription: Choose well\n---\n\n<not markup>\n"
        self.path = "skills/elicit/SKILL.md"
        target = self.repo / self.path
        target.parent.mkdir(parents=True)
        target.write_bytes(self.raw)
        other = self.repo / "skills/private/SKILL.md"
        other.parent.mkdir()
        other.write_text("PRIVATE-FIXTURE")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "fixture")
        self.entry = {
            "visibility": "public-source", "source_path": self.path,
            "source_commit": self.git("rev-parse", "HEAD").strip(),
            "sha256": hashlib.sha256(self.raw).hexdigest(), "category": "Workflow",
        }
        self.manifest = self.root / "manifest.json"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def export(self, slug="elicit"):
        self.manifest.write_text(json.dumps({"schema": 1, "entries": {"elicit": self.entry}}))
        stage(slug, self.repo, self.out, self.manifest)

    def test_only_approved_committed_bytes_are_rendered(self):
        (self.repo / self.path).write_bytes(b"UNREVIEWED-EDIT")
        self.export()
        self.assertEqual({"SKILL.md", "index.html"}, {p.name for p in self.out.iterdir()})
        self.assertEqual(self.raw, (self.out / "SKILL.md").read_bytes())
        page = (self.out / "index.html").read_text()
        self.assertIn('href="./SKILL.md"', page)
        self.assertIn('.claude/skills/elicit/SKILL.md', page)
        self.assertNotIn('~/.claude', page)
        self.assertNotIn('paste the full source block', page)
        self.assertIn("&lt;not markup&gt;", page)
        self.assertNotIn("PRIVATE-FIXTURE", page)
        self.assertNotIn("UNREVIEWED-EDIT", page)

    def test_wrong_digest_or_unlisted_skill_or_path_is_refused(self):
        with self.assertRaises(ValueError):
            self.export("private")
        self.entry["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.export()
        self.entry["source_path"] = "skills/private/SKILL.md"
        with self.assertRaises(ValueError):
            self.export()
        self.assertFalse(self.out.exists())

    def test_existing_output_is_not_replaced(self):
        self.out.mkdir()
        (self.out / "index.html").write_text("Existing page")
        with self.assertRaises(ValueError):
            self.export()
        self.assertEqual("Existing page", (self.out / "index.html").read_text())

    def test_symlink_blob_is_never_followed(self):
        path = self.repo / self.path
        path.unlink()
        path.symlink_to("../private/SKILL.md")
        self.git("add", self.path)
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "symlink fixture")
        self.entry["source_commit"] = self.git("rev-parse", "HEAD").strip()
        with self.assertRaisesRegex(ValueError, "not a regular"):
            self.export()
        self.assertFalse(self.out.exists())
