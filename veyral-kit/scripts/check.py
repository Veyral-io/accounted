#!/usr/bin/env python3
"""check.py — is a repository on the Veyral layout, and is every document in its format? (VEY-020 §4, VEY-055)

    python3 06-SupportApps/OrganizingKit/scripts/check.py                  # this repository
    python3 06-SupportApps/OrganizingKit/scripts/check.py 02-VeyralOS/03-products/novito      # one submodule
    python3 06-SupportApps/OrganizingKit/scripts/check.py --all            # this repository and every project in prefixes.json
    python3 06-SupportApps/OrganizingKit/scripts/check.py --changed-only   # only the files this branch adds or changes (CI)
    python3 06-SupportApps/OrganizingKit/scripts/check.py --staged         # only the files staged for the commit (the hook)
    python3 06-SupportApps/OrganizingKit/scripts/check.py --strict ...     # warnings fail too
    python3 06-SupportApps/OrganizingKit/scripts/check.py --no-remote      # skip the forge look (offline)

Every document type the kit knows is checked through scripts/formats.py: plans, cards (tickets), decisions and their
register, agendas, transcripts, pasted meeting notes, handoffs, fix notes, feature pages, review items, todo lists,
the validation queue and any other document with a header. A message names the file, the field and, for a status,
the allowed values.

Grandfathering: a file this branch adds or changes (against the merge base with --base, default origin/main, plus
uncommitted and untracked files) must meet its format: what is wrong is an ERROR. A file already on the base branch
and untouched reports the same things as WARNINGS, debt its owner pays down when next touching it. Old transcripts
are records and are never asked to change. Two files with one number is always an error.

For one repository it also asks the forge (GitHub or Forgejo, VEYRAL_FORGE in forge.py): a plan number this branch
adds that is already on the default branch under another file, or in another open pull request, is an ERROR (two
workers took the same number; renumber yours, new.py reserves a free one). When the forge cannot be asked it is a warning; --require-remote makes that an error too.

Build-tool names (rule V-28): for a repository whose prefixes.json row has "no_build_tool_names": true (Vera and the
SDKs), no tracked file, commit message or branch may name a tool or environment we build with. The names are company
data, kept only in the company kit's private/build-tool-names.json (scripts/buildnames.py says how a checkout finds
it). Every hit is an ERROR with its file and line, old files included: nothing is grandfathered and nothing is allowed
except a reviewed entry in the list's allow-list. What is scanned follows the mode: every tracked file (default), the
staged files as staged (--staged), the changed files and the branch's commit messages (--changed-only), or a commit
range's messages and changed files (--range, the pre-push hook). With no list found it is a warning, or an error with
--require-names (CI). --names-only skips the format checks.

Names the list gives with "repos": "all" (Josef's private agent system, stored as hashes) are checked in every repository, the
company's too: in a file a commit, a push or a pull request adds or changes they are an ERROR; in a full run of a
repository that is not flagged, old files only report them as debt.

    python3 06-SupportApps/OrganizingKit/scripts/check.py ../vera --names-only            # one product, every file
    python3 veyral-kit/scripts/check.py . --names-only --range origin/main..HEAD           # what a push would carry

A repository may add checks of its own: `.veyral-kit.json` may hold "checks", a list of commands (each a list of
words, run in the repository's folder); one that exits non-zero is an ERROR with the end of its output. The skills
library uses it for `python3 scripts/library.py check`. --no-own-checks skips them.

Documents with the code (rule V-29): --docs checks that a branch which changes source code also carries a fix note
or a CHANGELOG line, a plan or ticket id named in its commits or pull request with that plan's CHANGE LOG touched, a
data-map row when it adds a migration, a table or a file store, and a README.md in each new folder
(scripts/docscheck.py says exactly what counts). The repository's .veyral-docs.json sets report or enforce mode.

    python3 veyral-kit/scripts/check.py . --docs                         # this branch against origin/main
    python3 veyral-kit/scripts/check.py . --docs --staged --report       # the pre-commit hook: always reports
    python3 veyral-kit/scripts/check.py . --docs --head <sha>            # the pre-push hook: what is pushed
    VEYRAL_PR_TEXT="$TITLE $BODY" python3 veyral-kit/scripts/check.py . --docs   # the pull request check

It reads, never writes. Exit 0 when there are no errors (no warnings either, with --strict).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import buildnames  # noqa: E402
import docscheck  # noqa: E402
import formats  # noqa: E402
import kitrepo  # noqa: E402
import plannum  # noqa: E402

KIT, COMPANY = kitrepo.KIT, kitrepo.COMPANY
REQUIRED = ["README.md", "AGENTS.md", "plans", "docs"]
WANTED = ["CHANGELOG.md", "rules", "handoffs", "plans/.prefix", ".veyral-kit.json"]
SERIES = re.compile(r"^([A-Z]+(?:-[DR])?)-(\d+)[a-z]?-")


def local(repo: Path, rel: str) -> str:
    return kitrepo.local(repo, rel)


# The line in time (VEY-059) lives in the kit's one format module (formats.py), which also warns on it for every
# plan and document; these names stay for the callers and tests that used them here.
BASELINE = formats.BASELINE
baseline_warnings = formats.baseline_warnings


def check_layout(repo: Path, company: bool) -> tuple:
    errors, warnings = [], []
    for f in REQUIRED:
        f = local(repo, f)
        if not (repo / f).exists():
            errors.append(f"missing {f}")
    for f in WANTED:
        if company and f in ("rules", ".veyral-kit.json"):
            continue  # the company repository is the source: its rules are RULES.md and the kit's rules/
        if f == "handoffs" and (repo / local(repo, "docs") / "02-Handoffs").is_dir():
            continue
        if not (repo / local(repo, f)).exists():
            warnings.append(f"no {f} yet")
    if (repo / "RULES").is_dir():
        warnings.append("rules live in RULES/; the layout says rules/")
    if not company and (repo / "rules").is_dir() and not list((repo / "rules").glob("V-*.md")):
        warnings.append("rules/ has no Veyral rules (V-*.md): run the kit's sync-down.sh")
    return errors, warnings


def discover(repo: Path, company: bool) -> list:
    """Repository paths of every Markdown file the kit checks."""
    out = []
    for top in (formats.COMPANY_ROOTS if company else formats.PRODUCT_ROOTS):
        base = repo / top
        if base.is_file():
            out.append(top)
            continue
        if not base.is_dir():
            continue
        for d, dirs, files in os.walk(base):
            dirs[:] = sorted(x for x in dirs if x not in formats.SKIP_DIRS and not x.startswith("."))
            for f in sorted(files):
                if f.endswith(".md"):
                    rel = str((Path(d) / f).relative_to(repo))
                    if not rel.startswith(formats.SKIP):
                        out.append(rel)
    return out


def check_files(repo: Path, prefix: str, legacy: list, company: bool, changed: set, only_changed: bool,
                strict_all: bool = False, base_of=None) -> tuple:
    """(errors, warnings) for the documents of one repository. `base_of(rel)` gives a changed file as it was before
    ("" when new): a todo item it did not have must pass the rule for an item's words."""
    errors, warnings = [], []
    index, seen = {}, {}
    files = discover(repo, company)
    for rel in files:
        try:
            text = (repo / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta = formats.front_matter(text)
        kind = formats.kind_of(rel, meta, company)
        if not kind:
            continue
        new = strict_all or rel in changed
        m = SERIES.match(rel.rsplit("/", 1)[-1])
        if m and kind in ("plan", "ticket", "decision", "review"):
            ident = f"{m.group(1)}-{m.group(2)}"
            if ident in seen and seen[ident] != rel:
                errors.append(f"{rel}: id: number {ident} also used by {seen[ident]}")
            seen.setdefault(ident, rel)
            index[ident] = (kind, rel, meta, text)
        elif kind == "agenda":
            index[rel] = (kind, rel, meta, text)
        if only_changed and not new:
            continue
        if not new and kind == "transcript":
            continue     # a record of its day: an old one is never asked to change
        if not new and kind == "document" and not meta:
            continue     # an old page with no header carries no status (status.py skips it too)
        for level, msg in formats.check(kind, rel, text, prefix, legacy):
            (errors if level == "error" and new else warnings).append(msg)
        if kind == "todo":
            base = "" if strict_all else (base_of(rel) if base_of and new else None)
            for level, msg in formats.todo_items(rel, text, base):
                (errors if level == "error" else warnings).append(msg)
    for rel, msg in formats.links(index):
        if only_changed and rel not in changed:
            continue
        (errors if (strict_all or rel in changed) else warnings).append(f"{rel}: {msg}")
    return errors, warnings


front_matter = formats.front_matter


def own_checks(repo: Path) -> list:
    """Errors from the commands the repository lists under "checks" in .veyral-kit.json."""
    rec = repo / ".veyral-kit.json"
    if not rec.is_file():
        return []
    try:
        checks = json.loads(rec.read_text(encoding="utf-8")).get("checks", [])
    except ValueError as e:
        return [f".veyral-kit.json: not JSON ({e})"]
    errors = []
    for cmd in checks:
        if not isinstance(cmd, list) or not cmd or not all(isinstance(w, str) for w in cmd):
            errors.append(f".veyral-kit.json: checks: {cmd!r} is not a list of words")
            continue
        if cmd[0] in ("python3", "python"):
            cmd = [sys.executable, *cmd[1:]]
        try:
            r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=600)
        except (OSError, subprocess.TimeoutExpired) as e:
            errors.append(f"check {' '.join(cmd)}: could not run ({e})")
            continue
        if r.returncode != 0:
            tail = " | ".join((r.stdout + r.stderr).strip().splitlines()[-5:])
            errors.append(f"check {' '.join(cmd[1:] if cmd[0] == sys.executable else cmd)} failed: {tail}")
    return errors


def check_repo(repo: Path, prefix: str, company: bool) -> tuple:
    """(errors, warnings) for one repository's documents as they stand, nothing counted as changed: the form the
    tests and other callers use (main() adds the branch's changes and the remote)."""
    return check_files(repo, prefix, [], company, set(), False)


def branch_name(repo: Path) -> str:
    import subprocess
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() != "HEAD" else ""


def remote_problems(repo: Path, prefix: str, slug: str, require: bool) -> tuple:
    """(errors, warnings): this checkout's plan numbers against the default branch and the other open pull requests."""
    plans = repo / local(repo, "plans")
    if not plans.is_dir():
        return [], []
    mine = {}
    for p in plans.rglob("*.md"):
        for n, paths in plannum.numbers_in([str(p.relative_to(repo))], prefix).items():
            mine.setdefault(n, []).extend(paths)
    try:
        slug = slug or kitrepo.project_for(repo).get("repo", "") or plannum.remote_repo(repo)
        return plannum.collisions(slug, prefix, mine, branch_name(repo)), []
    except plannum.RemoteError as e:
        msg = f"could not ask {plannum.forge.label()} whether the plan numbers are free ({e})"
        return ([msg], []) if require else ([], [msg])


def build_name_problems(repo: Path, row: dict, a, changed: set, only_changed: bool, flagged: bool) -> tuple:
    """(errors, warnings): the tools we build with, named anywhere this mode looks (rule V-28).

    A flagged repository (it ships to clients) is checked for every name, everywhere. Every other repository, the
    company's too, is checked for the names the list gives with "repos": "all": a file this commit or branch adds or
    changes is an error, an old file only debt."""
    path = buildnames.find_list(repo, a.names)
    if path is None or not path.is_file():
        msg = ("build-tool names not checked: no list found (on a machine with the company checkout: git config "
               "--global veyral.buildNames <company>/06-SupportApps/OrganizingKit/private/build-tool-names.json)")
        if a.require_names:
            return [msg], []
        return ([], [msg]) if flagged else ([], [])
    try:
        lst = buildnames.load(path)
    except buildnames.NamesError as e:
        return [str(e)], []
    names = (lst["names"] if flagged else []) + lst["everywhere"]
    if not names:
        return [], []
    branch = a.branch
    if a.range:
        hits = buildnames.scan_messages(repo, a.range, names, True) + buildnames.scan_range_files(repo, a.range, names)
    elif a.staged:
        hits = buildnames.scan_files(repo, changed, names, "index")
    elif only_changed:
        hits = buildnames.scan_files(repo, changed, names, "work")
        base = a.base or kitrepo.default_base(repo)
        if base:
            hits += buildnames.scan_messages(repo, f"{base}..HEAD", names)
        branch = branch or branch_name(repo)
    else:
        hits = buildnames.scan_files(repo, buildnames.tracked(repo), names, "work")
        branch = branch or branch_name(repo)
    if branch:
        hits += buildnames.scan_branch(branch, names)
    slug = row.get("repo", "") or kitrepo.origin_slug(repo)
    left, unused = buildnames.apply_allow(hits, lst["allow"], slug)
    warnings = []
    if not (a.range or only_changed):    # only a scan of every file can tell an allow entry is no longer needed
        warnings = [f"allow-list entry matches nothing: {e['path']} ({e['name']}); remove it" for e in unused]
        if not flagged:                  # a full scan of a repository that does not ship: old files are debt
            return [], [buildnames.message(h) for h in left] + warnings
    return [buildnames.message(h) for h in left], warnings


def docs_problems(repo: Path, name: str, prefix: str, legacy: list, company: bool, a) -> bool:
    """Print the documents a code change leaves behind (rule V-29); True when that fails the run."""
    cfg = docscheck.settings(repo)
    base = a.base or kitrepo.default_base(repo)
    branch = docscheck.Branch(repo, base, a.head or "HEAD", staged=a.staged, working=not (a.head or a.staged))
    pr_text = a.pr_text or os.environ.get("VEYRAL_PR_TEXT", "")
    bname = a.branch or ("" if a.head else branch_name(repo))
    r = docscheck.check(repo, branch, prefix, legacy, kitrepo.projects(), company, pr_text, bname, cfg)
    enforce = (cfg["enforce"] or a.enforce) and not a.report
    mode = "enforce" if enforce else "report" + (f", enforced from {cfg['enforce_from']}" if cfg.get("enforce_from")
                                                 and not cfg["enforce"] else "")
    if not r["source"]:
        print(f"{name} [{prefix}] docs: ok — no source code changed")
        return False
    state = "ok" if not r["missing"] else ("FAIL" if enforce else "missing")
    print(f"{name} [{prefix}] docs: {state} — {len(r['source'])} source file(s) changed, {len(r['missing'])} "
          f"document(s) missing; mode {mode}")
    for x in r["missing"]:
        print(f"  {'error' if enforce else 'missing'} {x}")
    for x in r["notes"]:
        print(f"  note    {x}")
    if r["missing"] and not enforce:
        print("  (report mode: nothing is refused yet; rule V-29)")
    return bool(r["missing"]) and enforce


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--all", action="store_true", help="every project in prefixes.json (from the company checkout)")
    ap.add_argument("--strict", action="store_true", help="warnings fail too")
    ap.add_argument("--changed-only", action="store_true", help="only files this branch adds or changes")
    ap.add_argument("--staged", action="store_true", help="only files staged for the next commit (implies --changed-only)")
    ap.add_argument("--base", default="", help="the branch to diff against (default origin/main, else main)")
    ap.add_argument("--every-file-new", action="store_true", help="treat every file as added: no grandfathering")
    ap.add_argument("--remote", default="", help="OWNER/NAME on the forge (default: the kit's row for the repo, else the origin)")
    ap.add_argument("--no-remote", action="store_true", help="do not ask the forge about plan numbers")
    ap.add_argument("--require-remote", action="store_true", help="failing to ask the forge is an error")
    ap.add_argument("--quiet", action="store_true", help="only the summary line per repository")
    ap.add_argument("--no-own-checks", action="store_true", help="skip the repository's own checks in .veyral-kit.json")
    ap.add_argument("--names-only", action="store_true", help="only the build-tool names check (rule V-28)")
    ap.add_argument("--range", default="", help="A..B: check this commit range's messages and changed files (pre-push)")
    ap.add_argument("--branch", default="", help="also check this branch name (pre-push passes the pushed branch)")
    ap.add_argument("--names", default="", help="the build-tool list file (default: see scripts/buildnames.py)")
    ap.add_argument("--require-names", action="store_true", help="no build-tool list found is an error (CI)")
    ap.add_argument("--docs", action="store_true", help="only the documents-with-the-code check (rule V-29)")
    ap.add_argument("--head", default="", help="--docs: check the branch up to this commit (pre-push), not the work tree")
    ap.add_argument("--pr-text", default="", help="--docs: the pull request's title and text (default $VEYRAL_PR_TEXT)")
    ap.add_argument("--report", action="store_true", help="--docs: only report, whatever .veyral-docs.json says")
    ap.add_argument("--enforce", action="store_true", help="--docs: missing documents fail, whatever .veyral-docs.json says")
    a = ap.parse_args()
    only_changed = a.changed_only or a.staged
    if a.all:
        if COMPANY is None:
            sys.exit("--all runs from the company repository's kit")
        targets = [COMPANY / p["path"] for p in kitrepo.projects()]
    else:
        targets = [Path(a.repo).resolve()]
    failed = False
    for repo in targets:
        rel = kitrepo.rel_in_company(repo)
        name = rel or str(repo)
        if not repo.exists() or not any(repo.iterdir()):
            print(f"{name}: not checked out (git submodule update --init {name})")
            continue
        company = kitrepo.is_company(repo)
        row = kitrepo.project_for(repo)
        prefix = row.get("prefix", "?")
        legacy = row.get("legacy_prefixes", [])
        if a.docs:
            failed |= docs_problems(repo, name, prefix, legacy, company, a)
            continue
        changed = kitrepo.changed_files(repo, a.base, a.staged)
        names_only = a.names_only or bool(a.range)
        errors, warnings = ([], []) if only_changed or names_only else check_layout(repo, company)
        if not names_only:
            e, w = check_files(repo, prefix, legacy, company, changed, only_changed, a.every_file_new,
                               lambda f: kitrepo.base_text(repo, f, a.base, a.staged))
            errors += e
            warnings += w
            if not a.no_own_checks:
                errors += own_checks(repo)
        flagged = bool(row.get("no_build_tool_names")) and not company
        e, w = build_name_problems(repo, row, a, changed, only_changed, flagged)
        errors += e
        warnings += w
        if not a.all and not a.no_remote and not names_only:
            e, w = remote_problems(repo, prefix, a.remote, a.require_remote)
            errors += e
            warnings += w
        state = "ok" if not errors and not warnings else ("FAIL" if errors else "debt")
        scope = f", {len(changed)} changed file(s) strict" if changed else ""
        print(f"{name} [{prefix}]: {state} — {len(errors)} error(s), {len(warnings)} warning(s){scope}")
        if not a.quiet:
            for x in errors:
                print(f"  error   {x}")
            for x in warnings:
                print(f"  warning {x}")
        failed |= bool(errors) or (a.strict and bool(warnings))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
