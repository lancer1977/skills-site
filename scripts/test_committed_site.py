"""Scan every committed site/*/index.html: each published copy block must start
with the SKILL.md frontmatter (issue #25).

A SKILL.md pasted without its `---` frontmatter is not a loadable skill, so a
page whose copy block begins with the body text is a publishing defect. Pages
with no copy block (the redacted, homelab-internal pages) are skipped.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import html
import json
import re
import unittest
from pathlib import Path

import yaml

SITE = Path(__file__).resolve().parent.parent / "site"
PENDING = Path(__file__).resolve().parent / "pending_frontmatter.json"

# The copy block is the <pre> directly under the "SKILL.md — copy everything
# inside" <summary>; the install <pre> above it holds only a shell snippet.
COPY_BLOCK = re.compile(
    r"<summary>SKILL\.md[^<]*</summary>\s*<pre>(.*?)</pre>", re.DOTALL
)


def pending_pages():
    """Pages explicitly held back from regeneration (see pending_frontmatter.json)."""
    data = json.loads(PENDING.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def frontmatter_problem(skill, block):
    """Return why `block` is not a valid leading frontmatter block, else None."""
    if not block.startswith("---\n"):
        return f"{skill}: copy block does not start with a '---' frontmatter line"
    parts = block.split("\n---\n", 1)
    if len(parts) != 2:
        return f"{skill}: frontmatter block is never closed with '---'"
    try:
        fm = yaml.safe_load(parts[0][len("---\n"):])
    except yaml.YAMLError as e:
        return f"{skill}: frontmatter is not valid YAML ({e.__class__.__name__})"
    if not isinstance(fm, dict) or fm.get("name") != skill:
        got = fm.get("name") if isinstance(fm, dict) else fm
        return f"{skill}: frontmatter name {got!r} != page dir"
    return None


def committed_pages():
    return sorted(p for p in SITE.glob("*/index.html"))


def copy_block(page):
    m = COPY_BLOCK.search(page.read_text())
    return html.unescape(m.group(1)) if m else None


class CommittedCopyBlockTests(unittest.TestCase):
    def test_site_has_pages_to_scan(self):
        self.assertGreater(len(committed_pages()), 0, f"no pages under {SITE}")

    def test_every_unlisted_copy_block_begins_with_frontmatter(self):
        pending = pending_pages()
        scanned = 0
        failures = []
        for page in committed_pages():
            skill = page.parent.name
            block = copy_block(page)
            if block is None or skill in pending:
                continue  # redacted page (no copy block) or explicitly held page
            scanned += 1
            problem = frontmatter_problem(skill, block)
            if problem:
                failures.append(problem)
        self.assertGreater(scanned, 0, "no copy blocks found; the scanner regex is stale")
        self.assertEqual(failures, [], "copy blocks missing SKILL.md frontmatter:\n  " + "\n  ".join(failures))

    def test_pending_list_only_names_pages_that_still_lack_frontmatter(self):
        problems = []
        for skill, reason in pending_pages().items():
            if len(reason.strip()) < 20:
                problems.append(f"{skill}: needs a documented reason")
            page = SITE / skill / "index.html"
            if not page.is_file():
                problems.append(f"{skill}: listed but the page no longer exists; remove it from pending_frontmatter.json")
                continue
            block = copy_block(page)
            if block is None:
                problems.append(f"{skill}: listed but the page has no copy block; remove it from pending_frontmatter.json")
            elif frontmatter_problem(skill, block) is None:
                problems.append(f"{skill}: already has frontmatter; remove it from pending_frontmatter.json")
        self.assertEqual(problems, [], "stale pending_frontmatter.json entries:\n  " + "\n  ".join(problems))


if __name__ == "__main__":
    unittest.main()
