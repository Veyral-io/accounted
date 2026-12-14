#!/usr/bin/env python3
"""06-SupportApps/OrganizingKit/scripts/structure.py — is the code laid out the way the plans say?

Status: built 2026-12-13 (VEY-102 step 2), from
VeyralSDK's scripts/check-sections.sh, check-map.sh, check-file-size.sh and check-doc-status.sh, made generic.
Map: 06-SupportApps/OrganizingKit/README.md (the table "The scripts")

Four checks, for Rust, Elixir, TypeScript, JavaScript, Python, shell and Kotlin:

  headers   every source file opens with its header: line 1 (after a #! line) is `<comment> <path> — <purpose>`,
            the header names `Status:`, `Map:` and the plan that made the file, and a file over 80 lines marks its
            parts with `<comment> SECTION n — title` blocks. A test file needs only the first line, and sections
            once it is long.
  map       the module map plan lists every source file, and nothing that does not exist.
  size      no file over the limit (800 lines); files over the warning line (650) are listed.
  docs      every plan and doc carries a status line; a page that says "design" for code that exists is named.

    python3 veyral-kit/scripts/structure.py                       # this repository, every check
    python3 veyral-kit/scripts/structure.py --only headers,size   # some checks
    python3 veyral-kit/scripts/structure.py --enforce             # fail on a problem, whatever the config says
    python3 veyral-kit/scripts/structure.py --paths a.ex b.ts     # only these files (the map check is skipped)
    python3 veyral-kit/scripts/structure.py --quiet               # one line per check (for a gate script)

The repository's settings are in .veyral-structure.json at its root (see the kit's templates/structure.json). With
"mode": "report", the default, problems are printed as warnings and the exit code is 0, so a repository can adopt
the checks before its files are done. With "mode": "enforce", any problem exits 1. "mode" may also name each check,
{"headers": "enforce", "map": "enforce", "size": "report", "docs": "report"} (a check it does not name reports), so a
repository turns to enforce check by check (VEY-107). It reads, never writes.
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

# ============================================================================
# SECTION 1 — Languages and settings
# ----------------------------------------------------------------------------
# What this section does:
#   The comment mark of each language, which files are tests, and the settings a repository may change in
#   .veyral-structure.json, with their defaults.
# Code that goes here: LANGS, DEFAULTS, load_settings, language_of, is_test
# ============================================================================

LANGS = {  # name -> (extensions, comment mark)
    "rust": ((".rs",), "//"),
    "typescript": ((".ts", ".tsx", ".mts", ".cts"), "//"),
    "javascript": ((".js", ".jsx", ".mjs", ".cjs"), "//"),
    "kotlin": ((".kt", ".kts"), "//"),
    "elixir": ((".ex", ".exs"), "#"),
    "python": ((".py",), "#"),
    "shell": ((".sh", ".bash"), "#"),
}

DEFAULTS = {
    "mode": "report",
    "languages": sorted(LANGS),
    "roots": ["."],
    "exclude": [
        "node_modules/*", "*/node_modules/*", "deps/*", "*/deps/*", "_build/*", "*/_build/*", "target/*",
        "dist/*", "*/dist/*", "build/*", "vendor/*", "*.min.js", "*.d.ts", "veyral-kit/*", ".agents/skills/*",
        ".claude/skills/*", "*/priv/static/*", "*/__pycache__/*",
    ],
    "tests": ["test/*", "tests/*", "*/test/*", "*/tests/*", "*/__tests__/*", "*_test.exs", "*_test.py", "test_*.py",
              "*.test.ts", "*.test.tsx", "*.test.js", "*.spec.ts", "*.spec.tsx", "*.spec.js", "*/benches/*",
              "*/tests.rs", "*/tests_*.rs", "e2e/*", "*/e2e/*"],
    "pending": {},
    "sections_from": 80,
    "plan_id": r"\b[A-Z][A-Z0-9]*-(?:[A-Z]-)?\d{2,4}\b",
    "map": "",
    "map_section": "The map as built",
    "size": {"warn": 650, "limit": 800, "allow": {}},
    "docs": ["plans/*.md", "plans/**/*.md", "docs/*.md", "docs/**/*.md"],
    "docs_skip": ["*README.md", "*CHANGELOG.md", "*/fixes/*", "*/handoffs/*", "*/meetings/*", "*/research/*",
                  "*/history/*", "*/tickets/*", "*/review/*"],
    "doc_code": {},
}
CONFIG = ".veyral-structure.json"
CHECKS = ("headers", "map", "size", "docs")


def load_settings(repo: Path, path: str = "") -> dict:
    s = json.loads(json.dumps(DEFAULTS))
    f = Path(path) if path else repo / CONFIG
    if f.is_file():
        own = json.loads(f.read_text(encoding="utf-8"))
        for k, v in own.items():
            if k == "size":
                s["size"].update(v)
            elif k == "exclude_also":
                s["exclude"] += v
            elif k in s:
                s[k] = v
    return s


def language_of(path: str, s: dict) -> str:
    for name in s["languages"]:
        if path.endswith(LANGS[name][0]):
            return name
    return ""


def matches(path: str, globs) -> bool:
    return any(fnmatch.fnmatch(path, g) for g in globs)


def is_test(path: str, s: dict) -> bool:
    return matches(path, s["tests"]) or matches(path.rsplit("/", 1)[-1], s["tests"])


# ============================================================================
# SECTION 2 — The files
# ----------------------------------------------------------------------------
# What this section does:
#   Every tracked or new (not ignored) file under the roots, less the excluded ones; source files are those of a
#   language in the settings.
# Code that goes here: git_files, source_files
# ============================================================================


def git_files(repo: Path) -> list:
    r = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{repo} is not a git checkout: {r.stderr.strip()}")
    return sorted({p for p in r.stdout.split("\0") if p and (repo / p).is_file() and not (repo / p).is_symlink()})


def in_roots(path: str, s: dict) -> bool:
    return any(r in (".", "") or path == r or path.startswith(r.rstrip("/") + "/") for r in s["roots"])


def source_files(repo: Path, s: dict, files=None) -> list:
    files = git_files(repo) if files is None else files
    return [p for p in files if in_roots(p, s) and not matches(p, s["exclude"]) and language_of(p, s)]


# ============================================================================
# SECTION 3 — headers
# ----------------------------------------------------------------------------
# What this section does:
#   Reads a file's first line and its header block (the leading comment lines, or a Python docstring) and lists
#   what is missing: the path line, Status:, Map:, a plan id, SECTION blocks. Pending globs count, not fail.
# Code that goes here: header_block, header_problems, check_headers
# ============================================================================


def header_block(lines: list, mark: str, lang: str) -> list:
    out, i = [], 0
    if lines and lines[0].startswith("#!"):
        i = 1
    if lang == "python" and i < len(lines) and lines[i].startswith('"""'):
        for ln in lines[i:]:
            out.append(ln)
            if len(out) > 1 and '"""' in ln or ln.count('"""') >= 2:
                break
        return out
    for ln in lines[i:]:
        if not ln.startswith(mark):
            break
        out.append(ln)
    return out


def header_problems(path: str, text: str, s: dict) -> list:
    lang = language_of(path, s)
    mark = LANGS[lang][1]
    lines = text.split("\n")
    n = len(lines) - (1 if text.endswith("\n") else 0)
    test = is_test(path, s)
    first = lines[1] if lines and lines[0].startswith("#!") and len(lines) > 1 else (lines[0] if lines else "")
    starts = [f"{mark} {path} —"]
    if lang == "rust":
        starts.append(f"//! {path} —")
    if lang == "python":
        starts.append(f'"""{path} —')
    if not any(first.startswith(x) for x in starts):
        return [f"{path}: line 1 is not the header '{starts[-1]} <purpose>'"]
    if lang == "python" and path.endswith("__init__.py") and n < 20:
        return []
    out = []
    if not test:
        head = "\n".join(header_block(lines, mark, lang))
        for word in ("Status:", "Map:"):
            if word not in head:
                out.append(f"{path}: the header has no '{word}' line")
        if s.get("plan_id") and not re.search(s["plan_id"], head):
            out.append(f"{path}: the header names no plan (the plan or ticket that made this file)")
    if n > s["sections_from"] and not re.search(rf"^\s*{re.escape(mark)}!? SECTION \d+[a-z]? — ", text, re.M):
        out.append(f"{path}: {n} lines and no '{mark} SECTION n — title' block")
    return out


def check_headers(repo: Path, s: dict, files: list) -> tuple:
    problems, owed = [], 0
    for p in files:
        found = header_problems(p, (repo / p).read_text(encoding="utf-8", errors="replace"), s)
        if found and matches(p, s["pending"]):
            owed += 1
            continue
        problems += found
    note = f"{len(files)} source file(s)" + (f", {owed} owed (pending)" if owed else "")
    return problems, note


# ============================================================================
# SECTION 4 — map
# ----------------------------------------------------------------------------
# What this section does:
#   The map is the module map plan named in the settings; when it has a heading starting with map_section, the
#   last such section, else the whole file. Its file rows are table rows whose first cell is a path in
#   backticks. A source file with no row fails; a row naming a file that does not exist fails.
# Code that goes here: map_section, mapped_paths, check_map
# ============================================================================

ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|", re.M)


def map_section(text: str, title: str) -> str:
    parts = re.split(r"^(## .*)$", text, flags=re.M)
    best = None
    for i in range(1, len(parts), 2):
        if title and parts[i][3:].startswith(title):
            best = parts[i + 1]
    return text if best is None else best


def mapped_paths(text: str, s: dict) -> set:
    return {m.strip() for m in ROW.findall(text) if language_of(m.strip(), s)}


def check_map(repo: Path, s: dict, files: list) -> tuple:
    if not s["map"]:
        return [], "skipped: no module map named (\"map\" in .veyral-structure.json)"
    f = repo / s["map"]
    if not f.is_file():
        return [f"{s['map']}: the module map named in {CONFIG} does not exist"], ""
    mapped = mapped_paths(map_section(f.read_text(encoding="utf-8"), s["map_section"]), s)
    problems = [f"{p}: in the tree, not in the map ({s['map']})" for p in files if p not in mapped]
    problems += [f"{p}: in the map, not in the tree" for p in sorted(mapped) if not (repo / p).is_file()]
    return problems, f"{len(files)} source file(s), {len(mapped)} row(s) in {s['map']}"


# ============================================================================
# SECTION 5 — size
# ----------------------------------------------------------------------------
# What this section does:
#   Counts each source file's lines. Over the limit is a problem unless "allow" names the file with a reason;
#   over the warning line is listed as a note, never a problem.
# Code that goes here: check_size
# ============================================================================


def check_size(repo: Path, s: dict, files: list, quiet: bool = False) -> tuple:
    limit, warn, allow = s["size"]["limit"], s["size"]["warn"], s["size"].get("allow", {})
    problems, near = [], []
    for p in files:
        n = (repo / p).read_bytes().count(b"\n")
        if n > limit and p not in allow:
            problems.append(f"{p}: {n} lines (limit {limit}); split it by responsibility")
        elif n > warn and p not in allow:
            near.append(f"near the limit: {p}: {n} lines (warn at {warn})")
    for line in [] if quiet else near:
        print(f"  note    {line}")
    return problems, f"{len(files)} source file(s), {len(near)} over {warn} lines"


# ============================================================================
# SECTION 6 — docs
# ----------------------------------------------------------------------------
# What this section does:
#   A plan or doc must say its status: a `status:` line in its front matter, a `**Status:**` or dated
#   `**Status, YYYY-MM-DD:**` line, or a `Status:` line near the top. doc_code maps a page to the code it
#   describes; when that code exists and the page's latest status says design, proposed or not built, it fails.
# Code that goes here: latest_status, says_unbuilt, has_code, check_docs
# ============================================================================

DATED = re.compile(r"\*\*Status, (\d{4}-\d{2}-\d{2}):\*\*(.*)")
PLAIN = re.compile(r"^(?:\*\*Status:\*\*|Status:)(.*)", re.M)
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def latest_status(text: str) -> str:
    """The page's newest dated status, else its first status line, else its front matter status; None if none."""
    dated = sorted(DATED.findall(text))
    if dated:
        return dated[-1][1].strip()
    m = PLAIN.search("\n".join(text.split("\n")[:40])) or re.search(r"\*\*Status:\*\*(.*)", text)
    if m:
        return m.group(1).strip()
    fm = FRONT.match(text)
    if fm:
        m = re.search(r'^status:\s*"?([^"\n]*)"?', fm.group(1), re.M)
        if m:
            return m.group(1).strip()
    return None


def says_unbuilt(status: str) -> bool:
    v = re.sub(r" (—|·) .*", "", status).split(";")[0].split("(")[0].strip().lower()
    if any(w in v for w in ("being built", "being carried out", "first version", "partly built")):
        return False
    return bool(re.match(r"^(still )?(design|proposed|draft|thinking)|^not (built|reached|started)", v))


def has_code(repo: Path, rel: str, s: dict) -> bool:
    base = repo / rel
    paths = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file()]
    for p in paths:
        lang = language_of(str(p), s)
        if not lang or matches(str(p.relative_to(repo)), s["exclude"]):
            continue
        mark = LANGS[lang][1]
        for ln in p.read_text(encoding="utf-8", errors="replace").split("\n"):
            t = ln.strip()
            if t and not t.startswith(mark) and not t.startswith('"""'):
                return True
    return False


def check_docs(repo: Path, s: dict, all_files: list) -> tuple:
    pages = [p for p in all_files if matches(p, s["docs"]) and not matches(p, s["docs_skip"])]
    problems = []
    for p in pages:
        if latest_status((repo / p).read_text(encoding="utf-8", errors="replace")) is None:
            problems.append(f"{p}: no status line ('**Status:** design · …' or 'status:' in its header)")
    for page, paths in s["doc_code"].items():
        if not (repo / page).is_file():
            problems.append(f"{page}: named in doc_code, does not exist")
            continue
        status = latest_status((repo / page).read_text(encoding="utf-8")) or ""
        coded = next((x for x in paths if (repo / x).exists() and has_code(repo, x, s)), "")
        if coded and says_unbuilt(status):
            problems.append(f"{page}: its status says \"{status[:60]}\", but {coded} has code")
    return problems, f"{len(pages)} page(s), {len(s['doc_code'])} mapped to code"


# ============================================================================
# SECTION 7 — Command line and exit codes
# ----------------------------------------------------------------------------
# What this section does:
#   Runs the chosen checks, prints each problem as a warning (report mode) or an error (enforce mode) and one
#   summary line per check. Exit 0 in report mode or with no problem; 1 in enforce mode with any problem.
# Code that goes here: run, main
# ============================================================================


def mode_of(s: dict, name: str) -> str:
    """The mode of one check: "mode" is one word for every check, or a map by check name (VEY-107)."""
    mode = s["mode"]
    if isinstance(mode, dict):
        mode = mode.get(name, "report")
    if mode not in ("report", "enforce"):
        sys.exit(f"mode {mode!r} for {name}: it is report or enforce")
    return mode


def run(repo: Path, s: dict, only=CHECKS, paths=None, quiet=False) -> int:
    all_files = git_files(repo)
    files = source_files(repo, s, [p for p in paths if p in all_files] if paths else all_files)
    total, failing = 0, 0
    for name in only:
        if name == "map" and paths:
            continue
        fn = {"headers": check_headers, "map": check_map, "size": check_size, "docs": check_docs}[name]
        if name == "size":
            problems, note = check_size(repo, s, files, quiet)
        else:
            problems, note = fn(repo, s, all_files if name == "docs" else files)
        enforce = mode_of(s, name) == "enforce"
        for p in [] if quiet else problems:
            print(f"  {'error' if enforce else 'warning':<7} {p}")
        total += len(problems)
        failing += len(problems) if enforce else 0
        print(f"structure {name}: {len(problems)} problem(s); {note}; mode {mode_of(s, name)}")
    if failing:
        print(f"structure: {failing} problem(s) in enforced checks, {total - failing} reported only")
        return 1
    if total:
        print(f"structure: {total} problem(s), reported only (mode report: nothing fails yet)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--only", default=",".join(CHECKS), help="checks to run: " + ", ".join(CHECKS))
    ap.add_argument("--config", default="", help=f"settings file (default: <repo>/{CONFIG})")
    ap.add_argument("--enforce", action="store_true", help="fail on a problem, whatever the mode")
    ap.add_argument("--report", action="store_true", help="never fail, whatever the mode")
    ap.add_argument("--paths", nargs="*", help="only these files, relative to the repository")
    ap.add_argument("--quiet", action="store_true", help="print only the summary line of each check")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    s = load_settings(repo, a.config)
    if a.enforce:
        s["mode"] = "enforce"
    if a.report:
        s["mode"] = "report"
    only = [c.strip() for c in a.only.split(",") if c.strip()]
    bad = [c for c in only if c not in CHECKS]
    if bad:
        sys.exit(f"unknown check(s): {', '.join(bad)}; the checks are {', '.join(CHECKS)}")
    return run(repo, s, only, a.paths, a.quiet)


if __name__ == "__main__":
    sys.exit(main())
