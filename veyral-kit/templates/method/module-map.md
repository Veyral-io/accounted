---
id: "<PREFIX>-NNN"
title: "<The module map: every folder and source file, with its job>"
type: "plan"
product: "<project name>"
priority: "medium"
status: "Proposed"
owner: "<one person, accountable>"
start: ""
due: "YYYY-MM-DD"
co_owners: ""
reviewer: "<who reads it>"
validated_by: ""
validated_on: ""
created: "YYYY-MM-DD"
baseline: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
labels: "module-map"
decision: ""
---

# <PREFIX>-NNN — <title>

**Status:** proposed · **Owner:** <name> · **Written:** YYYY-MM-DD, from <whose word or what finding>
**Asked for by:** <the decision id in `decision:`, or "none (owner's own)"> (V-27)

The map one level below the folder layout: every package and app down to its source files, each with a one-line
job and the plan row that creates it. It follows the `project-blueprint` skill. `veyral-kit/scripts/structure.py`
compares the last section titled "The map as built" with the tree, both ways.

## 1. Done means

| #   | Gate                                                               | How it fails                       |
| --- | ------------------------------------------------------------------ | ---------------------------------- |
| G1  | Every package and app has a module list here                       | a package with no list             |
| G2  | Every source file names the plan or ticket that creates it         | a file no plan owns                |
| G3  | Every plug-in interface is defined in exactly one file             | an interface in two places         |
| G4  | `structure.py --only map` finds the tree and this map the same     | a file in one and not the other    |

## 2. One repository or several

| Repository | Holds | Why it is separate or not |
| ---------- | ----- | ------------------------- |
| <this one> |       |                           |

## 3. The packages, module by module

One block per package or app. State conventions once (every package has `lib/<name>.ex` and `test/`) instead of
repeating them. Mark a name no plan gave as *(new)*.

```text
lib/<app>/
├── <file>      <its job> (<PREFIX>-NNN-T01)
└── <file>      <its job> (<PREFIX>-NNN)
```

## 4. Build order

When each part lands, and what it waits for.

## 5. Open questions for the owner

- <question>

## 6. What was verified and what was not

What was read in full, by outline, or not at all.

## The map as built

One row per source file, tests included. The first cell is the path in backticks, from the repository root. A new
file gets its row in the same commit as the file.

| File               | Status | Job                  |
| ------------------ | ------ | -------------------- |
| `lib/<app>/<file>` | design | <its job, one line>  |

## References

- `veyral-kit/templates/method/source-header.md` — the header every source file opens with
- the `project-blueprint` skill (`.agents/skills/project-blueprint/`)

## CHANGE LOG

- **YYYY-MM-DD** — <who: a person, or an agent's seat>. Written. Source: <the request, plan or pull request>.
