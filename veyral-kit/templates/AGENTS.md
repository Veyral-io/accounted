# AGENTS.md — <Project name>

Read this before changing anything here.

1. **The rules:** `rules/V-*.md` are the Veyral rules, the same in every repository; they come from
   `Veyral-io/veyral-company` `06-SupportApps/OrganizingKit/` and are never edited here. This project's own rules follow them in `rules/`.
2. **Plans first:** a change starts as a plan in `plans/` (`<PREFIX>-NNN-name.md`, template in the company
   repository `06-SupportApps/OrganizingKit/templates/plan.md`), and no code is written before the plan is Validated (`V-19`).
3. **Every change leaves by pull request** (`V-15`), with a test when behaviour changes.
3a. **A plan or ticket number comes from `new.py`**, which reserves it on GitHub; nobody types one (`V-25`).
3b. **A document says what is true now** (`V-26`): edit the body in place to the latest text; every change is
   one line in its `## CHANGE LOG` at the end, with the date, who, what, why and the source. Logs that are data
   (events, audit rows, ledgers) stay append-only.
3c. **Review before execution** (`V-21`): what Vera, an agent or a worker proposes runs only after a founder approves
   its review item (`plans/review/`); the pull request review stays the second gate.
3d. **Every piece of work names why** (`V-27`): a plan names its decision in `decision:`, and the decision lists it.
3e. **Check before you commit:** `veyral-kit/scripts/setup-hooks.sh` installs the hook that runs
   `veyral-kit/scripts/check.py --staged`; start every document with `veyral-kit/scripts/new.py`.
3f. **Documents follow the code** (`V-29`): a branch that changes code also carries a fix note or a CHANGELOG line,
   names its plan with a line in that plan's CHANGE LOG, gives a data-map row for a new table, migration or file
   store, and a README.md in each new folder. `veyral-kit/scripts/check.py . --docs` says what is missing.
4. **Owner of each area:** <table of folders and owners>.
5. **What is special here:** <the stack, the ports, the traps>.
6. **The company picture** is in the company repository: every project, every plan, the Console.
