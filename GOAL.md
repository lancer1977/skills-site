---
goal: "Publish a public catalog of the Claude Code skills the owner uses at skills.polyhydra.app, failing closed so no unclassified skill is ever published."
status: active
owner: lancer1977
updated: "2026-12-08"
scope: repo
---

# Goal

`skills-site` is the static site generator for [skills.polyhydra.app](https://skills.polyhydra.app), a public catalog of the Claude Code skills the owner actually uses. Each published skill gets a copy-paste page with an install snippet and its `SKILL.md` source, plus a searchable index grouped by category.

Publication fails closed: a skill with no entry in `scripts/categories.json` is not published at all, and a skill that talks to private infrastructure is listed in `scripts/redacted.json` so only a generic description is published.

## Now

- [#18](https://github.com/lancer1977/skills-site/issues/18): publish `/elicit` from a pinned, allowlisted Workstation Kit export, as an additive staging output that does not rebuild the live catalog.
- [#15](https://github.com/lancer1977/skills-site/issues/15): move the DevStudio agent-policy profile from `experimental` to `polyhydra-standard`.
- [#5](https://github.com/lancer1977/skills-site/issues/5): health remediation epic (milestone "Health remediation").

## Done when

- Every published page comes from a skill that has a `categories.json` entry; unclassified skills are skipped, and malformed `SKILL.md` sources fail the build visibly (closed work: [#3](https://github.com/lancer1977/skills-site/issues/3), [#4](https://github.com/lancer1977/skills-site/issues/4)).
- `bash scripts/ci-check.sh` (unit tests plus an offline fixture build) passes in CI on `dev`.

## Not now

- No access, credential or DNS changes, no full-site overwrite, and no new automation in the `/elicit` slice ([#18](https://github.com/lancer1977/skills-site/issues/18)).
- Integration and smoke test tiers are not implemented (`.mfd/project.yaml`).

## References

- [README.md](README.md)
- [.mfd/project.yaml](.mfd/project.yaml)
- Hub: `~/projects/skills-site/workspace.yaml`
