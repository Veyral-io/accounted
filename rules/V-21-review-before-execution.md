# 21 — Review before execution

**Added 2026-12-09 (kit 2026.12.09.1)** at Josef's word: _"we also need to be able to review before execution"_
(VEY-055). The number was free: no V-21 had ever been written. Josef confirms the wording before the kit goes down
to the product repositories.

What Vera, an agent or a worker proposes to do runs **only after a founder approves it.** A proposal is a file,
a review item, so the approval is in git like everything else.

## At a glance

```mermaid
flowchart LR
  p["proposed<br/>by Vera, an agent, a worker"] -->|"a founder approves"| a["approved"] --> r["running"] --> i["in review<br/>(the pull request)"] --> d["done"]
  p -->|"a founder says no"| x["rejected"]
```

## The rule

| Rule | Why |
| ---- | --- |
| **a proposal to act is a review item**, `plans/review/<PREFIX>-R-NNN-name.md` from `new.py review` (template `review.md`): what runs, why, what it touches, how to undo it | the founder approves the exact action, not a summary of it |
| **it runs only once its status is `approved`**, with `approver` and `approved_on` filled in | nothing an agent proposes starts on its own say-so |
| **the approver is a founder and never the proposer**; `check.py` fails an item approved by its proposer or by anyone else | a proposer that approves itself has reviewed nothing |
| **states: proposed → approved → running → in review → done, or rejected** (`statuses.json`) | one list, the same in the Console's review queue and in every repository |
| **what counts**: a plan to build, a brief to send a worker, a change to a board, a write to a product repository, a message sent in a founder's name, money spent | these are the acts that are hard to take back |
| **the pull request review stays a second gate** (`V-15`, Craig): approval lets the work start; the PR review lets it land | approving the idea is not approving the code |
| **pasted meeting notes never become agreed decisions by themselves**: what an agent reads out of them is proposed, as review items or lines a founder confirms | a summary is not a decision |

## References

- `06-SupportApps/OrganizingKit/templates/review.md`, `statuses.json` (`review`), `scripts/formats.py` (`check_review`)
- `04-VeyralPlans/tools-and-servers/VEY-055-the-kit-carries-everything-formats-statuses-meetings-decisio.md` §3.4
- `04-VeyralPlans/company/VEY-058-the-meeting-system-and-the-review-queue-from-notes-to-plans.md` — the review queue
- `V-15` (commits leave by pull request), `V-19` (plan, validate, execute)

## CHANGE LOG

- **2026-12-09** — An agent, for Josef Lindbom. Written: the gap at V-21 filled with "Review before
  execution". Why: nothing in the kit held an agent's proposal until a founder said yes. Source: Josef, 2026-12-09;
  VEY-055 A7.
- **2026-12-14** — An agent, for Josef Lindbom. The proposer list says an agent instead of naming an agent of Josef's private agent system. Why: that system is never named in Veyral's repositories. Source: Josef, 2026-12-13: it never appears in Veyral's repositories or on company.veyral.io.
