"""Tests for scripts/generate.py malformed-source handling (issue #3) and
copy-block frontmatter retention (issue #23).

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
SCRIPT = SCRIPT_DIR / "generate.py"

VALID_SKILL = """---
name: good-skill
description: A well-formed fixture skill.
---
# Good skill

Body text.
"""

NO_FRONTMATTER = "# Broken skill\n\nNo frontmatter block at all.\n"

MISSING_NAME = """---
description: Frontmatter without a name key.
---
Body.
"""


class MalformedSourceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.skills = self.root / "skills"
        self.out = self.root / "site"
        self.skills.mkdir()
        # Run against a private copy of scripts/ so the test controls categories.json.
        self.script_dir = self.root / "scripts"
        shutil.copytree(SCRIPT_DIR, self.script_dir, ignore=shutil.ignore_patterns("test_*.py", "__pycache__"))

    def tearDown(self):
        self._tmp.cleanup()

    def add_skill(self, dirname, text):
        d = self.skills / dirname
        d.mkdir()
        (d / "SKILL.md").write_text(text)
        return d / "SKILL.md"

    def run_generator(self):
        return subprocess.run(
            [sys.executable, str(self.script_dir / "generate.py"), "--skills-dir", str(self.skills), "--out", str(self.out)],
            capture_output=True,
            text=True,
        )

    def test_single_malformed_source_fails_with_path_and_error(self):
        bad = self.add_skill("broken-skill", NO_FRONTMATTER)
        self.add_skill("good-skill", VALID_SKILL)

        result = self.run_generator()
        output = result.stdout + result.stderr

        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn(f"{bad}: ValueError: {bad} has no frontmatter", output)

    def test_all_malformed_sources_are_reported_before_exit(self):
        bad_a = self.add_skill("broken-a", NO_FRONTMATTER)
        bad_b = self.add_skill("broken-b", MISSING_NAME)
        self.add_skill("good-skill", VALID_SKILL)

        result = self.run_generator()
        output = result.stdout + result.stderr

        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn(f"{bad_a}: ValueError: {bad_a} has no frontmatter", output)
        self.assertIn(f"{bad_b}: KeyError: 'name'", output)

    def test_failed_run_does_not_create_index_or_partial_pages(self):
        self.add_skill("broken-skill", NO_FRONTMATTER)
        self.add_skill("good-skill", VALID_SKILL)

        result = self.run_generator()

        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.out / "index.html").exists())
        self.assertFalse((self.out / "good-skill").exists())

    def test_failed_run_leaves_existing_site_untouched(self):
        self.out.mkdir(parents=True)
        sentinel = self.out / "sentinel.txt"
        sentinel.write_text("keep me")
        index = self.out / "index.html"
        index.write_text("previous good index")
        self.add_skill("broken-skill", NO_FRONTMATTER)
        self.add_skill("good-skill", VALID_SKILL)

        result = self.run_generator()

        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sentinel.read_text(), "keep me")
        self.assertEqual(index.read_text(), "previous good index")
        self.assertFalse((self.out / "good-skill").exists())

    def test_all_valid_sources_exit_zero(self):
        self.add_skill("good-skill", VALID_SKILL)
        # Fail-closed: a skill must be classified in categories.json to publish.
        cats_path = self.script_dir / "categories.json"
        cats = json.loads(cats_path.read_text())
        cats["good-skill"] = "Dev Tools"
        cats_path.write_text(json.dumps(cats))

        result = self.run_generator()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.out / "good-skill" / "index.html").exists())

    def test_copy_block_keeps_skill_frontmatter(self):
        self.add_skill("good-skill", VALID_SKILL)
        cats_path = self.script_dir / "categories.json"
        cats = json.loads(cats_path.read_text())
        cats["good-skill"] = "Dev Tools"
        cats_path.write_text(json.dumps(cats))

        result = self.run_generator()

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        page = (self.out / "good-skill" / "index.html").read_text()
        self.assertIn(
            "<pre>---\nname: good-skill\ndescription: A well-formed fixture skill.\n---\n# Good skill\n",
            page,
        )


class CommittedStraightenTheRoadPageTests(unittest.TestCase):
    """The published copy block must start with the real SKILL.md frontmatter."""

    PAGE = SCRIPT_DIR.parent / "site" / "straighten-the-road" / "index.html"

    def test_copy_block_begins_with_frontmatter(self):
        page = self.PAGE.read_text()
        self.assertIn(
            "<pre>---\nname: straighten-the-road\ndescription: &quot;Prep repos across ~/projects",
            page,
        )
        self.assertIn("\n---\n\n# Straighten the Road\n", page)


if __name__ == "__main__":
    unittest.main()
