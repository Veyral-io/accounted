# 26 — The body says what is true now; the change log at the end says what changed

**Added 2026-12-06 (kit 2026.12.06.1)**, on Josef's word: _"we must change all the append only rules so they make a
changelog in the end instead but we need the documents updated with the latest text in the actual document … and
what has changed and who and a lot more in the changelog."_ It replaces every "append, never rewrite" rule for
documents in every Veyral repository.

## At a glance

```mermaid
flowchart LR
  c["a change"] --> b["the body: edited in place to the latest text"]
  c --> l["the CHANGE LOG at the end: date, who, what, why, source"]
```

## The rule

| Rule                                                                                                                                                                                                              | Why                                                                      |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| **the body of a document always reads as the current truth**: edit it in place, in the section where the subject sits                                                                                             | a reader should never have to replay dated corrections to know the truth |
| **no "Update &lt;date&gt;:" or "Correction &lt;date&gt;:" sections in the body**, at the foot or in the middle                                                                                                    | stacked updates leave stale text in front of the reader                  |
| **every change gets one line in the `## CHANGE LOG` at the end**: the date, who made it (a person or an agent's seat), what changed, why, and the source (the request, the meeting, the plan or the pull request) | the log is where the history lives, so the body can stay clean           |
| **old wording is kept only in the change log or in git**, never as stale text in the body. When the old wording matters, quote it in the log line                                                                 | git keeps every version; the log says where to look                      |
| **a document is never deleted**: a retired one is set to `superseded`, names its successor, and says so in its change log                                                                                         | links and decisions still point at it                                    |

A change log line looks like this:

```markdown
- **YYYY-MM-DD** — <who: a person, or "<name> (via his agent)">. <What changed, in which section; quote the old
  wording when it matters>. Why: <the reason>. Source: <the request, the meeting's Decisions, the plan, the PR>.
```

## What it does not cover

Data that is written as a log keeps its append-only nature: event logs, audit rows, trails, ledgers, queues,
session files and append-only database tables. The rule is about **documents people read**: plans, docs, READMEs,
rules, runbooks, handoffs, `AGENTS.md`. Records of a moment are not rewritten either: meeting transcripts and
verbatim copies of someone's draft stay as they were given. A project's `CHANGELOG.md` is itself the log, newest
first.

## A document in the old shape

A document that still carries dated update sections is folded the next time it is touched: the update's content goes
into the body where its subject sits, the stale text it corrected is removed from the body, and one change log line
records the fold, with who did it and the date of each update that was folded.

## References

- `06-SupportApps/OrganizingKit/headers.md` — the header, and the CHANGE LOG at the end
- `06-SupportApps/OrganizingKit/templates/` — every template ends with a CHANGE LOG
- `RULES.md` rules 4 to 7 in the company repository

## CHANGE LOG

- **2026-12-06** — Josef (via his agent). Added: the body is the current truth, the change log at the end records
  date, who, what, why and source. Replaces "append, never rewrite" for documents in every repository. Source:
  Josef's request of 2026-12-06.
