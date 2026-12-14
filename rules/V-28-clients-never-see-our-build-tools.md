# 28 — Clients never see our build tools

**Added 2026-12-13 (kit 2026.12.13.1).** Vera and the SDKs ship to client companies, on our host or on theirs. A
client has none of the tools, hosted services or agent workspaces we use to build them. So nothing a client receives
may name one, depend on one or tell a reader to use one.

## The rule

| Rule | Why |
| ---- | --- |
| **no file, commit message or branch name in a repository that ships to clients names a tool we build with**: code, docs, config, comments, tests, plans | a client reads all of it, and a name they cannot use is a broken instruction |
| **nothing there depends on one**: no script, hook, path or setting that only works where we build | a client's install must work on a machine that never had our tools |
| **the list of names is company data**: it lives only in the company repository, in the kit's private folder, never in a product repository | if the list sat in the product, the names would too |
| **`check.py` refuses every hit with its file and line**: in the pre-commit hook (staged files), the pre-push hook (new commits, their messages and the branch) and a full run | nothing is grandfathered: a hit is removed, not waived |
| **an exception is one path, one name, reviewed**: an entry in the list's allow-list, with why and who reviewed it | allow nothing by default |

Which repositories: those whose row in `prefixes.json` has `"no_build_tool_names": true` (Vera and the SDKs today).

## Josef's own tools: in no repository at all

Josef's own agent system, its parts and its agents' names are not Veyral's and appear in **no** Veyral repository,
the company's included, nor on company.veyral.io (Josef, 2026-12-13).

| Rule | Why |
| ---- | --- |
| **every repository refuses them in a file a commit or pull request adds or changes**: the pre-commit hook (staged files), the pre-push hook and `--changed-only` | they are his, not the company's |
| **a full run reports old files as debt**, in a repository that does not ship; in Vera and the SDKs they are errors everywhere, as the other names are | the record documents (transcripts) are never edited |
| **the list holds them as hashes** (`words`, `parts`), with `"repos": "all"` | so the list itself does not name them |
| **a change log names "an agent"**, never an agent's own name or its machine | a seat's name is one of those names |

## How it is used

```bash
python3 veyral-kit/scripts/check.py . --names-only                           # every tracked file here
python3 veyral-kit/scripts/check.py . --names-only --range origin/main..HEAD # what a push would carry
python3 veyral-kit/scripts/check.py . --changed-only --require-names          # CI: no list found is an error
```

A product checkout finds the list on its own inside the company checkout. In a lone clone, point to it once per
machine: `git config --global veyral.buildNames <company checkout>/06-SupportApps/OrganizingKit/private/build-tool-names.json`.
Without the list the check says it did not run.

## References

- `veyral-kit/scripts/buildnames.py` — how the names are found and matched
- `veyral-kit/scripts/check.py` — where it runs
- In the company repository: `06-SupportApps/OrganizingKit/private/README.md` — the list and how to change it

## CHANGE LOG

- **2026-12-14** — An agent, for Josef Lindbom. Added *Josef's own tools: in no repository at all* (kit 2026.12.14.1). Why:
  his own tools are never named in Veyral's repositories or on company.veyral.io. Source: Josef, 2026-12-13; DN-028.
- **2026-12-13** — An agent, for Josef Lindbom. Written with the check. Why: nothing in Vera or the
  SDKs may reference, depend on or mention a tool we build with; clients do not have them. Source: Josef, 2026-12-13;
  VA-074 ledger gap G-3.
