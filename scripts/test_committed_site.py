"""Scan every committed site/*/index.html: each published copy block must start
with the SKILL.md frontmatter (issue #25).

A SKILL.md pasted without its `---` frontmatter is not a loadable skill, so a
page whose copy block begins with the body text is a publishing defect. Pages
with no copy block (the redacted, homelab-internal pages) are skipped.

Run: python3 -m unittest discover -s scripts -p 'test_*.py'
"""
import html
import re
import unittest
from pathlib import Path

import yaml

SITE = Path(__file__).resolve().parent.parent / "site"

# The copy block is the <pre> directly under the "SKILL.md — copy everything
# inside" <summary>; the install <pre> above it holds only a shell snippet.
COPY_BLOCK = re.compile(
    r"<summary>SKILL\.md[^<]*</summary>\s*<pre>(.*?)</pre>", re.DOTALL
)


def committed_pages():
    return sorted(p for p in SITE.glob("*/index.html"))


def copy_block(page):
    m = COPY_BLOCK.search(page.read_text())
    return html.unescape(m.group(1)) if m else None


class CommittedCopyBlockTests(unittest.TestCase):
    def test_site_has_pages_to_scan(self):
        self.assertGreater(len(committed_pages()), 0, f"no pages under {SITE}")

    def test_every_copy_block_begins_with_frontmatter(self):
        scanned = 0
        failures = []
        for page in committed_pages():
            block = copy_block(page)
            if block is None:
                continue  # redacted page: no copy block to check
            scanned += 1
            skill = page.parent.name
            if not block.startswith("---\n"):
                failures.append(f"{skill}: copy block does not start with a '---' frontmatter line")
                continue
            parts = block.split("\n---\n", 1)
            if len(parts) != 2:
                failures.append(f"{skill}: frontmatter block is never closed with '---'")
                continue
            try:
                fm = yaml.safe_load(parts[0][len("---\n"):])
            except yaml.YAMLError as e:
                failures.append(f"{skill}: frontmatter is not valid YAML ({e.__class__.__name__})")
                continue
            if not isinstance(fm, dict) or fm.get("name") != skill:
                failures.append(f"{skill}: frontmatter name {fm.get('name') if isinstance(fm, dict) else fm!r} != page dir")
        self.assertGreater(scanned, 0, "no copy blocks found; the scanner regex is stale")
        self.assertEqual(failures, [], "copy blocks missing SKILL.md frontmatter:\n  " + "\n  ".join(failures))


if __name__ == "__main__":
    unittest.main()
