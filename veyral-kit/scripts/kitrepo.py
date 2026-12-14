"""kitrepo.py — where the kit is, which repository a path is, and its prefix (VEY-055 A8). Used by new.py and check.py.

The kit runs from two places: the source, `06-SupportApps/OrganizingKit/` in the company repository, and the copy
sync-down.sh puts in every other repository, `veyral-kit/`. Both find their prefixes.json beside them.

A repository's prefix is found in this order, so it works from a worktree, a submodule or a lone clone:
  1. its `plans/.prefix` file (company: `04-VeyralPlans/.prefix`);
  2. the row of prefixes.json whose `repo` matches the checkout's `origin` on GitHub;
  3. the row whose `path` is the repository's path inside the company checkout;
  4. the company row, when the repository is the company repository.
"""
import json
import re
import subprocess
from pathlib import Path

import formats

KIT = Path(__file__).resolve().parents[1]
IN_COMPANY = KIT.name == "OrganizingKit" and KIT.parent.name == "06-SupportApps"
HOME = KIT.parents[1] if IN_COMPANY else KIT.parent    # the repository the kit sits in
COMPANY = HOME if IN_COMPANY else None


def is_company(repo: Path) -> bool:
    repo = Path(repo)
    return (repo / "06-SupportApps" / "OrganizingKit" / "prefixes.json").is_file() and (repo / "04-VeyralPlans").is_dir()


def local(repo: Path, rel: str) -> str:
    return formats.local(rel, is_company(repo))


def projects() -> list:
    return json.loads((KIT / "prefixes.json").read_text(encoding="utf-8"))["projects"]


def origin_slug(repo: Path) -> str:
    r = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", r.stdout.strip())
    return m.group(1) if m else ""


def rel_in_company(repo: Path) -> str:
    if COMPANY is None:
        return ""
    repo, company = Path(repo).resolve(), COMPANY.resolve()
    if repo == company:
        return "."
    return str(repo.relative_to(company)) if company in repo.parents else ""


def project_for(repo: Path) -> dict:
    """The prefixes.json row for `repo` (a copy, with `prefix` set from plans/.prefix when it has one), or a
    bare {"prefix": ...} when only .prefix names it, or {} when nothing does."""
    repo = Path(repo)
    rows = projects()
    row = {}
    slug = origin_slug(repo).lower()
    if slug:
        row = next((p for p in rows if p.get("repo", "").lower() == slug), {})
    if not row:
        rel = rel_in_company(repo)
        row = next((p for p in rows if rel and p["path"] == rel), {})
    if not row and is_company(repo):
        row = next((p for p in rows if p["kind"] == "company"), {})
    row = dict(row)
    f = repo / local(repo, "plans") / ".prefix"
    if f.is_file() and f.read_text().strip():
        row["prefix"] = f.read_text().strip()
    return row


def prefix_of(repo: Path) -> str:
    return project_for(repo).get("prefix", "")


def _git(repo: Path, *args) -> list:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.strip()] if r.returncode == 0 else []


def default_base(repo: Path) -> str:
    for ref in ("origin/main", "main", "origin/master", "master"):
        if subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref], capture_output=True).returncode == 0:
            return ref
    return ""


def base_text(repo: Path, rel: str, base: str = "", staged: bool = False) -> str:
    """The file `rel` as it was before this change ("" when it did not exist): at HEAD for the staged commit, else
    where this branch left `base`."""
    import subprocess
    ref = "HEAD"
    if not staged:
        base = base or default_base(Path(repo))
        fork = _git(Path(repo), "merge-base", base, "HEAD") if base else []
        ref = fork[0] if fork else "HEAD"
    r = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel}"], capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else ""


def changed_files(repo: Path, base: str = "", staged: bool = False) -> set:
    """Repository paths this branch adds or changes: against the merge base with `base`, plus uncommitted and
    untracked files. With `staged`, only what is staged for the next commit (the pre-commit hook)."""
    repo = Path(repo)
    if staged:
        return set(_git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR"))
    out = set()
    base = base or default_base(repo)
    if base:
        out |= set(_git(repo, "diff", "--name-only", "--diff-filter=ACMR", f"{base}...HEAD"))
    out |= set(_git(repo, "diff", "--name-only", "--diff-filter=ACMR", "HEAD"))
    out |= set(_git(repo, "ls-files", "--others", "--exclude-standard"))
    return out
