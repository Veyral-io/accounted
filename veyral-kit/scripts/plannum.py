"""plannum.py — plan, ticket, decision and review numbers that two workers can never share (VEY-040, VEY-055).

Used by new.py (reserve a number) and check.py (refuse a duplicate). Nothing here is run by itself.

How a number is chosen
  1. Count every number under the prefix that exists anywhere: this checkout, the default branch of the
     repository on the forge, every open pull request, every remote branch, and every earlier reservation.
  2. Take the next one and RESERVE it by creating the branch `reserve/<PREFIX>-NNN` on the forge. Creating a ref
     is atomic: it fails when the ref exists, so of two workers that pick the same number only one wins; the
     other takes the next number and tries again. A reservation is never deleted (the number stays spent).

The forge is GitHub (the `gh` CLI) or Forgejo (its API), chosen by VEYRAL_FORGE in forge.py. Set VEYRAL_KIT_BASE to
name a default branch other than `main`.
"""
import fcntl
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forge  # noqa: E402  the one door to GitHub or Forgejo (VEYRAL_FORGE)

BASE = os.environ.get("VEYRAL_KIT_BASE", "main")
RESERVE = "reserve/"
MAX_TRIES = 200
# <PREFIX>-NNN-name.md for plans and cards; <PREFIX>-D-NNN-name.md for decisions and <PREFIX>-R-NNN-name.md for review
# items, each its own series: ask with prefix "VEY" for plans, "VEY-D" for decisions, "VEY-R" for review items.
FILE = r"(?:^|/)([A-Z]+(?:-[DR])?)-(\d+)[a-z]?-[^/]*\.md$"

# The forge could not be asked, or refused. A network fault is tried again inside forge.py (VEYRAL_KIT_GH_TRIES and
# VEYRAL_KIT_GH_WAIT); a refusal is an answer and is never retried.
RemoteError = forge.ForgeError


def numbers_in(paths, prefix: str) -> dict:
    """{number: [path, …]} for the plan or ticket files among `paths` under `prefix`."""
    found: dict = {}
    for p in paths:
        m = re.search(FILE, p)
        if m and m.group(1) == prefix:
            found.setdefault(int(m.group(2)), []).append(p)
    return found


def remote_repo(repo: Path) -> str:
    """OWNER/NAME of a checkout from its `origin` (on GitHub or on the Forgejo host)."""
    return forge.slug_of(repo)


def main_paths(slug: str) -> list:
    return forge.main_paths(slug, BASE)


def open_prs(slug: str) -> list:
    """[{number, branch, files:[(path, status)]}] for every open pull request."""
    return forge.open_prs(slug)


def branches(slug: str) -> list:
    return forge.branches(slug)


def branch_paths(slug: str, branch: str) -> list:
    return forge.branch_paths(slug, BASE, branch)


def taken(slug: str, prefix: str, skip_branch: str = "") -> dict:
    """{number: [where, …]} on the forge: the default branch, open pull requests, remote branches, reservations."""
    found: dict = {}

    def add(paths, where):
        for n in numbers_in(paths, prefix):
            found.setdefault(n, []).append(where)

    add(main_paths(slug), BASE)
    pr_branches = set()
    for pr in open_prs(slug):
        pr_branches.add(pr["branch"])
        if pr["branch"] != skip_branch:
            add([p for p, _ in pr["files"]], f"open PR #{pr['number']}")
    for b in branches(slug):
        if b == BASE or b == skip_branch:
            continue
        if b.startswith(RESERVE):
            m = re.fullmatch(rf"{re.escape(RESERVE)}{re.escape(prefix)}-(\d+)", b)
            if m:
                found.setdefault(int(m.group(1)), []).append(f"reservation {b}")
        elif b not in pr_branches:
            add(branch_paths(slug, b), f"branch {b}")
    return found


def reserve_ref(slug: str, ident: str) -> bool:
    """Create reserve/<ident>. True when this call made it, False when it already existed (somebody else's)."""
    return forge.reserve_branch(slug, f"{RESERVE}{ident}", BASE)


_SEEN: dict = {}   # (slug, prefix) -> the highest number seen or reserved by this process


def reserve(repo: Path, prefix: str, local_numbers, slug: str = "", offline: bool = False, fmt: str = "{prefix}-{n:03d}") -> str:
    """Reserve and return the next identifier (VA-023). Raises RemoteError when the forge cannot be reached
    and `offline` is not set: a number that was not reserved is never handed out silently."""
    lock = Path(tempfile.gettempdir()) / ("veyral-kit-" + hashlib.sha1(str(repo.resolve()).encode()).hexdigest()[:12] + ".lock")
    with open(lock, "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)          # two runs in one checkout take turns; the forge settles the rest
        local = max(list(local_numbers) + [0])
        if offline:
            return fmt.format(prefix=prefix, n=local + 1)
        slug = slug or remote_repo(repo)
        key = (slug, prefix)
        if key not in _SEEN:                    # one look at the forge per process; a batch of titles shares it
            _SEEN[key] = max(list(taken(slug, prefix)) + [0])
        top = max(_SEEN[key], local)
        for n in range(top + 1, top + 1 + MAX_TRIES):
            ident = fmt.format(prefix=prefix, n=n)
            if reserve_ref(slug, ident):        # still atomic: a number taken since the look is refused here
                _SEEN[key] = n
                return ident
        raise RemoteError(f"no free {prefix} number after {MAX_TRIES} tries")


def collisions(slug: str, prefix: str, mine: dict, branch: str) -> list:
    """Messages for each of `mine` ({number: [repo-relative path]}, the plans this branch has) whose number is
    already on the default branch under another file, or in another open pull request."""
    problems = []
    main_files = main_paths(slug)
    main = numbers_in(main_files, prefix)
    # only what this branch adds: a file that is on the default branch already is not a claim on its number
    mine = {n: [p for p in ps if p not in set(main_files)] for n, ps in mine.items()}
    mine = {n: ps for n, ps in mine.items() if ps}
    for n, paths in sorted(mine.items()):
        for other in main.get(n, []):
            if other not in paths:
                problems.append(f"number {prefix}-{n:03d} is on {BASE} already as {other}: renumber {paths[0]}")
    for pr in open_prs(slug):
        if pr["branch"] == branch:
            continue
        theirs = numbers_in([p for p, st in pr["files"] if st in ("added", "renamed")], prefix)
        for n, paths in sorted(mine.items()):
            for other in theirs.get(n, []):
                if other not in paths:
                    problems.append(f"number {prefix}-{n:03d} is taken by open PR #{pr['number']} ({other}): renumber {paths[0]}")
    return problems
