---
title: "Document and plan headers"
status: "accepted"
owner: "the project's documentation owner"
updated: "2026-12-09"
---

# Document and plan headers — how a file says what state it is in

**What this is.** Every document, plan and ticket opens with a small header between two `---` lines, so a person
or a script can tell its state without reading it. `python3 scripts/status.py` reads those headers and prints a
table; `--check` fails when one is missing or malformed. A file with no header is reported as `no header`, never
guessed at. The reader needs no library: the headers are plain `key: "value"` lines.

## At a glance

```mermaid
flowchart LR
  h["the header<br/>title · status · owner · updated"] --> b["the body"] --> r["References"] --> l["CHANGE LOG"]
```

## A document

```
---
title: "The tenant architecture"
status: "review"        # draft | proposed | review | accepted | superseded | rejected | record
owner: "Name of the person accountable"
reviewer: "Name of who reads it"
updated: "2026-11-11"
---
```

| Status     | Meaning                                                     |
| ---------- | ----------------------------------------------------------- |
| draft      | being written; nobody has been asked to read it             |
| review     | the reviewer has been asked and is reading it               |
| accepted   | agreed; it is the current word                              |
| superseded | replaced; it names its successor and is kept, never deleted |
| rejected   | no longer what we do; closed by the founders on the Restart view (VEY-059) and kept |
| record     | a dated record of what happened, not a living statement     |

`docs/fixes/` and `docs/kit/` are skipped by the status script: fix notes are records of their day, and the kit's
own documents are copied in as shipped. `03-Documents_&_Assets/06-Projects/` is skipped too: its pages are written by
`scripts/projects.py` and only link other repositories' plans, which carry their own headers.

## A plan

`plans/<topic>/<PREFIX>-NNN-*.md` carries `id`, `title`, `type`, `priority`, `status`, `validated_by`,
`validated_on`, `updated`. Plan status runs `Draft → Proposed → In Review → Validated → In Progress → Done`, plus
`Deferred`, `Rejected` and `Superseded`. A plan whose status is Validated or later must have `validated_by` and
`validated_on` filled in (`06-SupportApps/OrganizingKit/rules/V-19-plan-validate-execute.md`). A ticket has its own header — see `plans/tickets/README.md`.

## Fields for a board

A project that mirrors its plans and documents to a work board reads a few more lines. `created` is the one every
plan and document should carry; the rest are optional.

| Field          | Meaning                                                                               |
| -------------- | ------------------------------------------------------------------------------------- |
| `created`      | the date the file was first written. Set once, never changed                          |
| `baseline`     | the founders' meeting this file was written or re-validated after (see *The line*)    |
| `updated`      | the date of the last change                                                           |
| `product`      | which product the file belongs to, when a repository holds more than one              |
| `id`           | the file's own number under its product's prefix, for example `BETA-004`              |
| `legacy_id`    | an earlier number the file was known by. The old number is kept here, never rewritten |
| `owner`        | the person accountable: one name. An optional `co_owners` line lists others           |
| `start`, `due` | optional dates for the board                                                          |
| `labels`       | optional, comma separated                                                             |
| `parent`       | on a ticket: the plan it belongs to                                                   |
| `links`        | optional: pull request, issue or document links                                       |

**A number is reserved, never typed.** `id` comes from `new.py`, which claims the number on GitHub before it writes the
file (`reserve/<ID>`, counted over `main`, open pull requests and remote branches); `check.py` fails a branch whose
number is already on `main` or in another open pull request (`rules/V-25`). A renumbered file keeps its old number in
`legacy_id`.

**One prefix per product.** When a repository holds more than one product, each product has its own prefix and its
own counter, so two products never share a number. A product may name its prefix in a one-line `.prefix` file in its
plans folder. When a product is renamed, its earlier plans keep their old numbers in `legacy_id`; nothing is
renumbered, because other files link to them.

## The line: `baseline`

The founders' meeting of **2026-12-09** is the starting point (VEY-059). Everything written before it is a draft
until it is re-validated. A file says which side of the line it is on in its own header, never by its folder:

```yaml
baseline: "2026-12-09"
```

- **A new plan or document carries it.** The templates have it, and `scripts/new.py` fills it with today's date, as
  it does `created`. A ticket, a handoff, a transcript and a record do not: they are records of their day.
- **A re-validated file gets it from the agreement.** When every founder agrees to keep an old file (the Console's
  Restart view, VEY-044), the Console writes `baseline`, `validated_by` and `validated_on` from the votes. Nobody
  types it by hand, and Vera never writes it.
- **"Old — to review"** is a plan or document of the company that is open, not validated, and has neither a
  `baseline` nor a `created` on or after the line. The Console marks it, hides it from the everyday views (with a
  "Show old" switch; an In Progress plan stays in sight) and lists it on the Restart view. A file validated before
  the line keeps its validation unless the founders decide otherwise.
- **`scripts/check.py` warns, never fails:** a plan created or changed on or after the line with no `baseline`, or a
  `baseline` that is not a date, is a warning. Old plans nobody touches are not reported, so `main` stays green.

## The References rule

**Every document, plan and ticket ends with a `## References` section** naming what it was built from: the rules,
the other documents, the code paths and the decisions it rests on. The status script reports `no References` for
a file without one (a `README.md` index is the one exception). A claim with nothing behind it is a claim the next
reader cannot check.

## Every document type

`scripts/formats.py` checks each type; `check.py` and the Console read through it. Paths are a product
repository's; the company repository maps `plans/` to `04-VeyralPlans/`, `docs/` to `03-Documents_&_Assets/`,
`docs/meetings/` to `03-Documents_&_Assets/03_Meetings/` and `handoffs/` to `03-Documents_&_Assets/02-Handoffs/`.

| Type | Where and name | Header (required) | Body (required) | Statuses |
| ---- | -------------- | ----------------- | --------------- | -------- |
| Plan | `plans/<topic>/<PREFIX>-NNN-<slug>.md` | id, title, status, owner, updated, decision; validated_by, validated_on from Validated on | References, CHANGE LOG | plan |
| Card (ticket) | `plans/tickets/<PREFIX>-NNN-<slug>.md` | id, title, parent, status, owner, updated | Description, Checklist (`- [ ] item`), Comments (`- YYYY-MM-DD · who: text`), References, CHANGE LOG | card |
| Decision | `docs/decisions/<PREFIX>-D-NNN-<slug>.md` | id, title, status, owner, updated; decided_on, agreed_by, meeting once agreed; plans, cards | Context, Options, Decision, Consequences, References, CHANGE LOG | decision |
| Decisions register | `docs/decisions/README.md` | title, status `accepted`, updated | one table: Id, Date, Meeting, Decision, Agreed by, Status, Plans, Cards | decision, per row |
| Review item | `plans/review/<PREFIX>-R-NNN-<slug>.md` | id, title, status, proposed_by, target, updated; approver (a founder, never the proposer) and approved_on once approved | What runs, Why, What it touches, How to undo, References, CHANGE LOG | review |
| Agenda | `docs/meetings/agendas/YYYY-MM-DD-<topic>.md` | title, type `agenda`, status, owner, updated | Decisions needed, Validate, Topics (Time, Topic, Owner, Output), Decisions, Actions (Action, Owner, Due, Copied to the list, then optional Plan), References, CHANGE LOG | agenda |
| Transcript | `docs/meetings/transcripts/YYYY-MM-DD-<topic>.md` | title, status `record`, date, present, language, source | the text as it came; never edited. Not in English: an English translation first, the original under it | record |
| Meeting notes (intake) | `docs/meetings/intake/YYYY-MM-DD-<topic>-notes.md` | title, status `record`, date, from, source | the pasted text; what comes out of it is proposed, never agreed (V-21) | record |
| Handoff | `handoffs/YYYY-MM-DD-handoff-to-<who>.md` | title, status `record`, from, to, date (or a `**From:** · **To:**` line) | References | record |
| Fix note | `docs/fixes/<component>/YYYY-MM-DD-<slug>.md` | title, status `record`, date, component, pr | What was wrong, Why, What changed, How it is tested, References | record |
| Fix note, short form | the same path | none | a `# ` title, and what broke, why, what changed and the proof, each as a bold bullet (`- **Why:**`), a table row (`| **Why** |`) or a heading (`## Why`); names the kit reads: `formats.SHORT_FIX_LABELS` | record |
| Feature page | `docs/features/<slug>.md` | title, status, owner, updated | What it does, Who uses it, How to use it, Limits, References, CHANGE LOG | document |
| Todo list | `TODO.md`, the company's `05-PersonalTodos/<name>.md` | — | tables with What, Why / done when, From (a link), Due, Done (Owner, Plan optional); Done cells are ⬜ or ✅; each What follows *A todo item* below | ⬜ / ✅ per row |
| Validation queue | `plans/README.md` | — | the table Document, Title, Owner, Walk-through meeting, Validated (⬜ / ✅) | ⬜ / ✅ per row |
| Any other document | `docs/…` | title, status, owner, updated | References, CHANGE LOG | document |

## A todo item

A person reading only the row knows what to do.

| The rule | Not this | This |
| --- | --- | --- |
| One task one person can do | "Backups, monitoring and the status page" | "Send the first backup to a second machine" |
| It starts with a verb | "The status page" | "Put up a status page for clients" |
| Plain words, never a plan number, a section sign or a file path | "VEY-039 §10.1: deploy keys" | "Add four deploy keys on GitHub so the Console shows every product" |
| At most about 15 words | a paragraph in the cell | the task in What, the rest in Why / done when |
| What "done" means is clear, from the item or its *Why* | "Look at the Console" | Why / done when: "All 15 products open in the Console" |
| The plan, meeting or file is a link in *From*, named in words | `` `04-VeyralPlans/…/VEY-039-….md` §10 `` | `[Server structure plan](…)` |

| What | Why / done when | From | Due | Done |
| --- | --- | --- | --- | --- |
| Add four deploy keys on GitHub | The Console can then read all 15 products | [Server structure plan](plans/tools/VEY-039-server.md#10-the-console-reads-the-products) | 2026-12-13 | ⬜ |

`check.py` reads what a machine can: a *What* that starts with a plan number or "§", holds a file path or runs past
20 words is an error in a row you add or rewrite (the pre-commit hook then refuses the commit) and a warning in a row
that was already there. Ticking or moving a row changes no words and is never refused.

**Grandfathering.** `check.py` holds a file the branch adds or changes to its format (errors) and reports what is
wrong in an untouched old file as warnings, debt its owner pays when next touching it.

## The statuses

One list per object, in `statuses.json`. A spelling the files use today (`Backlog`, `Built`, `accepted` on a
decision, lower-case plan states) is read as the state it names, and corrected when the file is next touched.

| Object | States, in order | Beside or after | Given only by |
| ------ | ---------------- | --------------- | ------------- |
| Plan | Draft → Proposed → In Review → Validated → In Progress → Done | Deferred, Rejected, Superseded | Validated: a founders' meeting |
| Card | Open → In Progress → In Review → Done | Blocked; Cancelled | Done: the reviewer |
| Decision | proposed → agreed (shown "Confirmed") → validated | rejected, superseded, deferred | agreed: every founder; validated: the meeting that walks it |
| Review item | proposed → approved → running → in review → done | rejected | approved: a founder, never the proposer (V-21) |
| Agenda | draft → held → closed | — | closed: once every action is on a list |
| Document | draft → proposed → review → accepted | superseded, rejected, record | accepted: the reviewer or the meeting |
| Record (handoff, transcript, notes, fix note) | record | — | — |

A changed decision is not a state: it is a new decision that supersedes the old one.

## Tracing (V-27)

| Field | On | Holds | The other side writes |
| ----- | -- | ----- | --------------------- |
| `decision` | plan, product plan, card, review item | the decision id (`VEY-D-NNN`), or `none (owner's own)` on a plan | the decision's `plans` or `cards` |
| `plans`, `cards` | decision | ids | `decision:` on each |
| `meeting` | decision | the agenda path | the agenda's Decisions line names the id |
| `parent` | card | the plan id | — |
| `Plan` column | todo row, action row | a plan or card id | — |

`check.py` reports a link written on one side only: a warning in an old file, an error in a new or changed one.

## The CHANGE LOG rule

**Every document, plan and ticket ends with a `## CHANGE LOG`, after References** (`rules/V-26`). The body above it
always says what is true now: a change is made in place, in the section where the subject sits, never as an
"Update <date>" section. Each change adds one line to the log: the date, who made it (a person, or an agent's seat),
what changed, why, and the source (the request, the meeting, the plan or the pull request). Old wording lives only in
the log or in git. Records of a moment (transcripts, verbatim drafts) and logs that are data (events, audit rows,
ledgers) are not edited.

## References

- `06-SupportApps/OrganizingKit/rules/V-19-plan-validate-execute.md` — what validation means and who gives it
- `plans/tickets/README.md` — the ticket header
- `scripts/status.py` — the reader and the checker
- `04-VeyralPlans/company/VEY-059-restart-from-the-meeting-of-9-december-a-baseline-line-triag.md` — the line, the
  triage and the re-validation
- `06-SupportApps/Console/veyral_ui/baseline.py` — the Console's one place for the "old" rule
- `06-SupportApps/OrganizingKit/rules/V-26-the-body-is-now-the-log-is-at-the-end.md` — the body is now, the log is at the end
- `06-SupportApps/OrganizingKit/scripts/formats.py`, `statuses.json` — every type and status, as code
- `06-SupportApps/OrganizingKit/rules/V-21-review-before-execution.md`, `V-27-every-piece-of-work-names-why.md`

## CHANGE LOG

- **2026-11-11** — written by the errand that shipped it; CHANGE LOG section added when the branch was merged for one PR.
- **2026-11-24** — added the board fields (`created`, `product`, `id`, `legacy_id`, `co_owners`, `start`, `due`, `labels`, `parent`, `links`) and the one-prefix-per-product rule.
- **2026-12-01** — `docs/projects/` (the generated control desk) is skipped by the status script.
- **2026-12-06** — Josef (via his agent). Added the CHANGE LOG rule (V-26): the body is edited in place, every change is
  one line at the end with date, who, what, why and source. Put the References rule back together; the board fields
  had been pasted into the middle of its sentence. Source: Josef's request of 2026-12-06.
- **2026-12-09** — An agent, for Josef Lindbom. Added "Every document type" (the format of each, as
  `formats.py` checks it, and grandfathering), "The statuses" (one list per object, from `statuses.json`) and
  "Tracing" (V-27). Why: the kit now checks every document, not only plans. Source: Josef, 2026-12-09; VEY-055.
- **2026-12-09** — An agent, for Josef Lindbom. Added the `baseline` field (the board fields table) and *The
  line* section: new files carry it, a re-validation writes it, `check.py` warns on a plan changed after the line
  without it. Why: the restart from the founders' meeting of 2026-12-09. Source: VEY-059, Josef's "make a plan and
  implement that".
- **2026-12-10** — An agent, for Josef Lindbom. Added *A todo item* (one task, a verb first, plain words, about
  15 words, the source as a link) and the list's columns What, Why / done when, From, Due, Done; `check.py` checks the
  words. Why: the items on My list could not be understood. Source: Josef, 2026-12-10: "we need better rules for what
  a checkbox description can be".
- **2026-12-09** — An agent, for Josef Lindbom. The transcript row: a transcript not in English is filed as an English translation first, the original under it. Source: Josef, 2026-12-09: "we always need to save and talk English".
