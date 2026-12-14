---
id: "BOOKS-001"
title: "Link .claude/skills/openapi-to-skill to skills/openapi-to-skill instead of a pointer copy"
type: "ticket"
parent: "VEY-105"
status: "In Review"
owner: "Josef Lindbom"
assignee: ""
reviewer: ""
start: ""
due: ""
priority: "medium"
labels: "skills, drift"
created: "2026-12-13"
updated: "2026-12-13"
---

# BOOKS-001 — Link .claude/skills/openapi-to-skill to skills/openapi-to-skill instead of a pointer copy

**Plan:** VEY-105 · **Owner:** Josef Lindbom

## Description

The company Console's Skills section counted `openapi-to-skill` as a drifting copy: `.claude/skills/openapi-to-skill/SKILL.md` was a short page pointing to the canonical skill in `skills/openapi-to-skill/` (the folder `npx skills add` installs), so its text, description and files all differed. Josef, 2026-12-13: "Fix the other drifts." Done when `.claude/skills/openapi-to-skill` is a relative link to `../../skills/openapi-to-skill`, so the skill loads the same in Claude Code and the Console reads it as a link that cannot drift.

## Checklist

- [x] `.claude/skills/openapi-to-skill` is a link to `../../skills/openapi-to-skill`
- [x] the skill's text and scripts are unchanged in `skills/openapi-to-skill/`
- [ ] the Console's Skills section shows openapi-to-skill with 0 drift after the company moves the pin

## Comments

- 2026-12-13 · an agent, for Josef Lindbom: Fixed by linking the folder; nothing else changed. In review in this pull request.

## References

- `skills/openapi-to-skill/SKILL.md` (the canonical skill)
- `06-SupportApps/Console/veyral_ui/skills.py` in Veyral-io/veyral-company (the drift rule)
- Veyral-io/veyral-company `03-Documents_&_Assets/problem-register.md`

## CHANGE LOG

- **2026-12-13** — An agent, for Josef Lindbom. Filed with the fix, In Review. Source: Josef, 2026-12-13: "Every problem that you find must be solved."
