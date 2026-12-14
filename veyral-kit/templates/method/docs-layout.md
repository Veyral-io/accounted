# docs/ — what is here

**Status:** <built | partly built> · written YYYY-MM-DD · kind: reference.

The documents of this repository, one folder per kind. A page about behaviour that is not built yet says `design`
in its status line; `veyral-kit/scripts/structure.py --only docs` names a page with no status line.

| Folder | Holds | Starts from |
| ------ | ----- | ----------- |
| `docs/` (top) | numbered reference and explanation pages: `00-vision-and-scope.md`, `01-architecture.md`, … one subject each | the `project-blueprint` skill, `references/doc-format.md` |
| `docs/decisions/` | decision records `<PREFIX>-D-NNN-name.md` and the register `README.md` | `new.py decision`; for a stack choice, `veyral-kit/templates/method/adr.md` |
| `docs/research/` | `YYYY-MM-DD-<subject>.md`: surveys, comparisons, the codebase survey, each with its sources and dates | the `project-architect` skill, `references/research-format.md` |
| `docs/how-to/` | one task each, as numbered steps | `new.py how-to` |
| `docs/runbooks/` | what to do when a service fails | `new.py runbook` |
| `docs/features/` | one page per user-facing feature | `new.py feature` |
| `docs/fixes/<component>/` | one fix note per change | `new.py fix` |
| `docs/measurements/` | dated numbers from a run, with the command | — |
| `docs/meetings/` | agendas, transcripts, intake | `new.py agenda` |

The plans are in `plans/`: `<PREFIX>-NNN-name.md`, one per file, with the module map among them
(`veyral-kit/templates/method/module-map.md`). Each plan's status line says whether it is built.

## CHANGE LOG

- **YYYY-MM-DD** — <who: a person, or an agent's seat>. Written. Source: <the request, plan or pull request>.
