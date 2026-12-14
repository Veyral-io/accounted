# 29 — Documents follow the code

**Added 2026-12-14 (kit 2026.12.14.3).** A change to the code is not done until the documents that describe it are
true too. People forget, so a check holds it, in every repository.

## The rule

A branch that changes source code also carries, in the same branch:

| What | Why |
| ---- | --- |
| **a fix note, or a line in the CHANGELOG** | anyone can see what changed and why without reading the diff |
| **the plan or ticket it belongs to, named** in a commit message or the pull request, **with a line added to that plan's CHANGE LOG** | the plan says what is true now (`V-26`), and every piece of work names why (`V-27`) |
| **a data-map row** when it adds a migration, a table or a file store | nothing ships unmapped: we must know where every piece of data lives |
| **a README.md in every new folder** | every folder says what it holds and how it works |

A product repository's data map is the company's (`03-Documents_&_Assets/data-map.md` in `Veyral-io/veyral-company`).
There, write the row the map needs on a line `Data map: …` in the commit message or the pull request, and the
company adds it.

## How it is held

`check.py --docs` checks it, and says exactly what is missing and how to add it:

```bash
python3 veyral-kit/scripts/check.py . --docs     # this branch against main, uncommitted work included
```

- **The pre-commit hook** prints what is still missing and never refuses: a commit may come before its documents.
- **The pre-push hook** and **the pull request check** (`veyral-check`) refuse a branch that lacks them, once the
  repository enforces.
- **Report mode first.** Each repository's `.veyral-docs.json` says `"mode": "report"` and an `"enforce_from"` date a
  week after the kit arrived. Until then the check only prints; from that date it refuses. A repository that needs
  longer clears the date; one that is ready sets `"mode": "enforce"`.
- **What counts** is written in `veyral-kit/scripts/docscheck.py`: which files are source code (by their ending; the
  kit's copy, vendored and built folders are not), what adds a store (migrations and schema files for Elixir, Rust,
  TypeScript and Python, a `CREATE TABLE`, an Ecto `schema`, a database file), and which new folders need no README
  (tests, fixtures, migrations, assets, fix notes). A repository adds its own in `"ignore"` and `"readme_skip"`.

## What is written for you

In the company repository, `06-SupportApps/OrganizingKit/scripts/docs-refresh.py` writes again, once a day and after
each deploy, what the documents can take from their sources: the pins against `main` in the live matrix, the problem
register's counts, the decisions' index, the test record and the project pages. It writes only between its markers
(`<!-- docs-refresh:NAME -->`), so the text people write around them stays theirs.

## References

- `veyral-kit/scripts/docscheck.py` — what the check counts
- `veyral-kit/scripts/check.py` — where it runs (`--docs`)
- `veyral-kit/hooks/pre-commit`, `veyral-kit/hooks/pre-push`, `.github/workflows/veyral-check.yml`
- `V-26` (the body is now, the log is at the end), `V-27` (every piece of work names why)

## CHANGE LOG

- **2026-12-14** — an agent, for Josef Lindbom. Written with the check. Why: Josef asked for scripts in our
  repositories so the documentation is always done. Source: Josef, 2026-12-14; VEY-233.
