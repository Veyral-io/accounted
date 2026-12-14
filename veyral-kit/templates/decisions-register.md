---
title: "The decisions register"
type: "register"
status: "accepted"
owner: "<name>"
created: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
---

# The decisions register

Every decision of this project, one row each, newest last. A decision is a file beside this one,
`<PREFIX>-D-NNN-name.md`, numbered by `new.py decision` (reserved like a plan number, `V-25`). Its row here, its
header and its plans and cards say the same (`V-27`). Statuses: proposed, agreed (shown as "Confirmed"),
validated, rejected, superseded, deferred (`statuses.json`).

| Id | Date | Meeting | Decision | Agreed by | Status | Plans | Cards |
| -- | ---- | ------- | -------- | --------- | ------ | ----- | ----- |

## References

- `headers.md`: the decision header
- `rules/V-27`: every piece of work names why

## CHANGE LOG

- **YYYY-MM-DD** — <who: a person, or an agent's seat>. Written. Source: <the request, plan or pull request>.
