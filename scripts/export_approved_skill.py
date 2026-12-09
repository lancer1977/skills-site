"""Stage one approved public skill from a pinned Workstation Kit Git blob."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import yaml

from generate import install_block, render_skill_page

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "publishing" / "public-skills.json"
ENTRY_FIELDS = {"visibility", "source_commit", "source_path", "sha256", "category"}
MAX_BYTES = 64 * 1024


def checked_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate publication manifest key")
            result[key] = value
        return result

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)


def approved_entry(slug, manifest):
    catalog = checked_json(manifest)
    if not isinstance(catalog, dict) or set(catalog) != {"schema", "entries"}:
        raise ValueError("invalid publication manifest")
    if type(catalog["schema"]) is not int or catalog["schema"] != 1:
        raise ValueError("unsupported publication manifest")
    entries = catalog["entries"]
    if not isinstance(entries, dict):
        raise TypeError("publication entries must be an object")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", slug) or slug not in entries:
        raise ValueError("skill is not approved for public source")
    entry = entries[slug]
    if not isinstance(entry, dict):
        raise TypeError("publication entry must be an object")
    if set(entry) != ENTRY_FIELDS:
        raise ValueError("invalid publication entry")
    if (
        entry["visibility"] != "public-source"
        or entry["source_path"] != f"skills/{slug}/SKILL.md"
        or not isinstance(entry["source_commit"], str)
        or not re.fullmatch("[0-9a-f]{40}", entry["source_commit"])
        or not isinstance(entry["sha256"], str)
        or not re.fullmatch("[0-9a-f]{64}", entry["sha256"])
        or not isinstance(entry["category"], str)
        or not entry["category"].strip()
    ):
        raise ValueError("skill has no valid public-source approval")
    return entry


def git(repo, *args):
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False, timeout=10,
    )
    if proc.returncode:
        raise ValueError("approved Workstation Kit commit or file is unavailable")
    return proc.stdout


def source_bytes(repo, entry):
    commit, path = entry["source_commit"], entry["source_path"]
    if git(repo, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("approval must name a commit")
    tree = git(repo, "ls-tree", commit, "--", path).split(None, 3)
    if len(tree) != 4 or tree[0:2] != [b"100644", b"blob"]:
        raise ValueError("approved input is not a regular, non-executable file")
    obj = tree[2].decode("ascii")
    if int(git(repo, "cat-file", "-s", obj)) > MAX_BYTES:
        raise ValueError("approved input is too large")
    raw = git(repo, "cat-file", "blob", obj)
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError("approved skill digest does not match")
    return raw


def stage(slug, repo, out, manifest=MANIFEST):
    entry = approved_entry(slug, manifest)
    raw = source_bytes(repo, entry)
    text = raw.decode("utf-8")
    start, front, _ = text.split("---\n", 2)
    fields = yaml.safe_load(front)
    if start or not isinstance(fields, dict) or fields.get("name") != slug:
        raise ValueError("approved frontmatter does not match the skill")
    description = fields.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("approved skill needs a description")
    rendered = render_skill_page(slug, description, text, entry["category"], False, None)
    legacy_install = install_block(slug, text)
    if rendered.count(legacy_install) != 1:
        raise ValueError("publication template does not expose the install section")
    project_install = (
        '<div class="install"><p><a href="./SKILL.md">Open raw SKILL.md</a>'
        f' and save it as <code>.claude/skills/{slug}/SKILL.md</code> in your project.'
        f' Then run <code>/{slug}</code> in Claude Code.</p></div>'
    )
    rendered = rendered.replace(legacy_install, project_install, 1)
    if out.exists() or out.is_symlink():
        raise ValueError("staging output already exists")
    with tempfile.TemporaryDirectory(prefix=".public-skill-", dir=out.parent) as temp:
        staged = Path(temp) / "page"
        staged.mkdir()
        (staged / "index.html").write_text(rendered, encoding="utf-8")
        (staged / "SKILL.md").write_bytes(raw)
        # Reserve the target atomically: never replace an existing directory.
        out.mkdir()
        for name in ("index.html", "SKILL.md"):
            (staged / name).rename(out / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--workstation-kit", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        stage(args.slug, args.workstation_kit, args.out)
    except (OSError, TypeError, ValueError, subprocess.TimeoutExpired, yaml.YAMLError) as exc:
        parser.exit(1, f"Export refused: {exc}\n")
    print(f"Staged one approved skill: {args.slug}")


if __name__ == "__main__":
    main()
