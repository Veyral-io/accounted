# plans/ — the plans of Books (Accounted), Veyral's fork

A change here starts as a plan in this folder, and no code is written for it before the plan is Validated
(`V-19`). A plan is `plans/<topic>/BOOKS-NNN-<slug>.md` or `plans/BOOKS-NNN-<slug>.md`; a ticket, one unit of
work under a plan, is `plans/tickets/BOOKS-NNN-<slug>.md` with its plan in `parent`.

**A number is reserved, never typed** (`V-25`). Start every plan and ticket from the company repository's kit, which
claims the number on GitHub before it writes the file:

```bash
python3 06-SupportApps/OrganizingKit/scripts/new.py plan "One sign-in for every app" --repo <this repository>
python3 06-SupportApps/OrganizingKit/scripts/new.py ticket "Move the desk page" --parent BOOKS-001 --repo <this repository>
```

This repository's prefix is `BOOKS` (`plans/.prefix`, and the kit's `prefixes.json`). Owner: Veyral's founders.

## The validation queue

Each plan waiting to be walked through and validated is one row here; the Validated cell is ⬜ until a founder
validates it, then ✅.

| Document | Title | Owner | Walk-through meeting | Validated |
| --- | --- | --- | --- | --- |

## References

- `Veyral-io/veyral-company` `06-SupportApps/OrganizingKit/headers.md` — the plan and ticket headers
- `Veyral-io/veyral-company` `06-SupportApps/OrganizingKit/rules/V-19-plan-validate-execute.md`, `V-25-plan-numbers-come-from-new-py.md`

## CHANGE LOG

- **2026-12-13** — Hœnir (heimdall), for Josef Lindbom. Written: the kit check asked for a plans/ folder. Source: Josef, 2026-12-13: "every problem you find must be solved" (the kit check, `check.py --all`).
