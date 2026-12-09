# skills-site: durable context

Last updated: 2026-12-08. Keep this file current so the discussion does not
restart from zero. Each session appends to "Decisions" and "Open" rather than
rewriting history.

## What this covers

The `skills-site` repo generates the static site served at skills.polyhydra.app (plain `nginx:alpine`, deployed through the `skills-site` stack in `homelab-gitops`). `scripts/generate.py` reads each skill's `SKILL.md` under `~/.claude/skills/` on the machine it runs on and writes `site/`. Source notes: `README.md`, `AGENTS.md`, `.mfd/project.yaml`.

## Repos

| Repo | Where | Role |
| --- | --- | --- |
| skills-site | `~/code/skills-site` | Catalog generator and generated site output |
| homelab-gitops | referenced by `README.md` | Holds the `skills-site` stack that serves `site/` |

## Decisions

- 2026-11-12: publication fails closed for unclassified skills ([#4](https://github.com/lancer1977/skills-site/issues/4), closed).
- 2026-11-10: catalog generation fails visibly on malformed skill sources, with no skip-and-continue mode ([#3](https://github.com/lancer1977/skills-site/issues/3), closed).
- 2026-11-14: Tier 1 CI runs the unit tests and an offline fixture build ([#11](https://github.com/lancer1977/skills-site/issues/11), closed).
- 2026-12-01: the owner approved publishing only the reviewed standalone `/elicit` file, bound to an exact export commit, path and SHA-256 ([#18](https://github.com/lancer1977/skills-site/issues/18), open).

## Open

- The `/elicit` pilot has not landed; see [#18](https://github.com/lancer1977/skills-site/issues/18).
- The agent-policy profile move is open: [#15](https://github.com/lancer1977/skills-site/issues/15).
