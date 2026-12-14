# 27 — Every piece of work names why

**Added 2026-12-09 (kit 2026.12.09.1)** (VEY-055 A6). A plan, a card and a todo can each be traced back to the
decision that asked for them, and the decision to the meeting where it was made, in any repository.

## At a glance

```mermaid
flowchart LR
  m["meeting (agenda)"] --> d["decision VEY-D-NNN"] --> p["plan VEY-NNN"] --> c["card VEY-NNN"] --> t["todo row"]
  d -.->|"asked for"| pp["product plan VA-NNN, VV-NNN …"]
```

## The rule

| Rule | Why |
| ---- | --- |
| **every plan names the decision that asked for it** in `decision:` (`VEY-D-NNN`), or writes `decision: "none (owner's own)"` | a plan nobody asked for is a plan nobody is waiting for; saying so is honest |
| **a product plan names the company decision** (`decision: "VEY-D-NNN"`) when the company asked for it | the product repositories and the company stay one story |
| **a decision lists what it asked for** in `plans:` and `cards:`, and its agenda in `meeting:` | the link reads both ways |
| **whoever writes one side writes the other in the same pull request**: the decision's `plans:` and the plan's `decision:`; the agenda's Decisions line and the decision's `meeting:` | a one-sided link is a link that rots |
| **a card names its plan** in `parent:`; a todo or action row may name its plan or card in a `Plan` column | small work is traced through its plan |
| **`check.py` reports a one-sided link**: a warning in an old file, an error in a file the branch adds or changes | debt is paid when the file is next touched |

## References

- `06-SupportApps/OrganizingKit/headers.md` — the fields `decision`, `plans`, `cards`, `meeting`
- `06-SupportApps/OrganizingKit/scripts/formats.py` (`links`), `templates/decision.md`, `templates/decisions-register.md`
- `04-VeyralPlans/tools-and-servers/VEY-055-the-kit-carries-everything-formats-statuses-meetings-decisio.md` §3.3

## CHANGE LOG

- **2026-12-09** — An agent, for Josef Lindbom. Written. Why: ids written both ways, so todo, plan,
  decision and meeting trace each other. Source: Josef, 2026-12-09; VEY-055 A6.
