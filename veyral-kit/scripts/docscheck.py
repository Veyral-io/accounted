"""06-SupportApps/OrganizingKit/scripts/docscheck.py — does a code change carry its documents? (rule V-29)

Status: built 2026-12-14 (kit 2026.12.14.1).
Map: 06-SupportApps/OrganizingKit/README.md (the table "The scripts", `check.py --docs`)

`check.py --docs` calls `check()` here. A branch that changes source code must also carry, in the same branch:

  fix       a fix note (a file under a `fixes/` folder: docs/fixes/<component>/, the company's
            03-Documents_&_Assets/fixes/) or a line added to a CHANGELOG.md;
  plan      a plan or ticket id named in a commit message, the pull request's title or text, or the branch name, and
            that plan's CHANGE LOG touched in this branch when the plan lives in this repository;
  data-map  a data-map row when the branch adds a migration, a table or a file store: the data map changed in this
            branch (the company's 03-Documents_&_Assets/data-map.md, or a repository's own docs/data-map.md), or a
            line `Data map: <the row>` in a commit message or the pull request text (product repositories, whose map
            lives in the company repository);
  readme    a README.md in every new folder the branch adds (the topmost new folder of each added file).

Settings: `.veyral-docs.json` at the repository's root.
  {"mode": "report", "enforce_from": "2026-12-21", "ignore": ["glob", ...], "readme_skip": ["glob", ...]}
"mode" is "report" (print what is missing, exit 0) or "enforce" (missing is an error). On or after "enforce_from"
the check enforces whatever "mode" says, so report mode ends by itself after its week. No file: report mode.
The pre-commit hook always reports (a commit may come before its documents); the pre-push hook and the pull
request check follow the setting.

It reads git and files; it never writes.
"""
import datetime as dt
import fnmatch
import json
import re
import subprocess
from pathlib import Path

import formats

CONFIG = ".veyral-docs.json"

# SECTION 1 — what counts as source code, and what is never asked for documents

SOURCE_EXT = {".py", ".ex", ".exs", ".heex", ".eex", ".rs", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".sh",
              ".bash", ".kt", ".kts", ".swift", ".go", ".sql", ".svelte", ".vue", ".css", ".scss", ".prisma"}
IGNORE = [
    "veyral-kit/*", "rules/V-*.md", ".agents/*", ".claude/*", ".github/*", ".githooks/*",
    "*/node_modules/*", "node_modules/*", "*/vendor/*", "vendor/*", "deps/*", "*/deps/*", "_build/*", "*/_build/*",
    "target/*", "*/target/*", "dist/*", "*/dist/*", "build/*", "*/build/*", "*/__pycache__/*",
    "*.lock", "*.min.js", "*.min.css", "*/package-lock.json",
]
README_SKIP = [
    "*/fixes/*", "fixes/*", "*/features/*", "*/tests/*", "tests/*", "test/*", "*/test/*", "*/__tests__/*",
    "*/fixtures/*", "*/migrations/*", "*/priv/*", "priv/*", "*/assets/*", "assets/*", "*/static/*", "*/public/*",
    "*/images/*", "*/screenshots/*", "test-results/*", "plans/*", "04-VeyralPlans/*", "*/03_Meetings/*",
    "03-Documents_&_Assets/02-Handoffs/*", "handoffs/*", "*/agreements/*", ".agents/*", ".claude/*",
    "veyral-kit/*", ".github/*", "*/dist/*", "*/node_modules/*", "*/__pycache__/*", "*/snapshots/*",
]

# SECTION 2 — what adds a table, a migration or a file store, per stack

MIGRATION_PATHS = [
    "*/priv/repo/migrations/*.exs", "priv/repo/migrations/*.exs", "*/priv/*/migrations/*.exs",   # Elixir (Ecto)
    "migrations/*.sql", "*/migrations/*.sql", "*/migrations/*/up.sql", "migrations/*/up.sql",     # Rust, SQL
    "*/prisma/migrations/*", "prisma/migrations/*", "drizzle/*.sql", "*/drizzle/*.sql",           # TypeScript
    "supabase/migrations/*.sql", "*/supabase/migrations/*.sql", "*/migrations/*.ts", "migrations/*.ts",
    "*/alembic/versions/*.py", "alembic/versions/*.py", "*/migrations/[0-9]*.py",                  # Python
]
SCHEMA_FILES = ["schema.prisma", "*/schema.prisma", "*.schema.sql", "*/structure.sql", "schema.sql", "*/schema.sql"]
TABLE_LINE = re.compile(
    r"CREATE\s+TABLE|create\s+table\(|\bschema\s+\"[a-z_0-9]+\"\s*(,|do\b)|\bpgTable\(|\bsqliteTable\(|"
    r"\bdeclarative_base\(|__tablename__\s*=|\bmodel\s+[A-Z]\w*\s*\{", re.I)
TESTS = ["*/tests/*", "tests/*", "*/test/*", "test/*", "*/__tests__/*", "*/spec/*", "*_test.*", "*/test_*",
         "test_*", "*.test.*", "*.spec.*", "*/fixtures/*"]   # a table a test makes is not a store
FILE_STORE_LINE = re.compile(r"[\"'][^\"'\s]*\.(sqlite3?|db|jsonl|duckdb|lmdb)[\"']")

# SECTION 3 — plan ids, fix notes, the data map

ID = re.compile(r"\b([A-Z][A-Z0-9]*)-((?:[TX]-?)?\d{2,4})\b")
SERIES = re.compile(r"^([A-Z][A-Z0-9]*)-((?:[TX]-?)?\d+)[a-z]?-")
DATA_MAP_LINE = re.compile(r"^[ \t]*(?:[-*][ \t]*)?\**data[ -]map\**[ \t]*:\**[ \t]*(.+)$", re.I | re.M)
DATA_MAPS = ["03-Documents_&_Assets/data-map.md", "docs/data-map.md", "data-map.md"]
CHANGE_LOG = re.compile(r"^#{1,3}\s+change\s*log\b.*$", re.I | re.M)


def _match(rel: str, globs) -> bool:
    return any(fnmatch.fnmatch(rel, g) for g in globs)


def is_source(rel: str, ignore=()) -> bool:
    if _match(rel, IGNORE) or _match(rel, ignore):
        return False
    return Path(rel).suffix.lower() in SOURCE_EXT


# SECTION 4 — reading git: the branch's changes, its messages, file text at either end


def git(repo: Path, *args) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else ""


def merge_base(repo: Path, base: str, head: str) -> str:
    return git(repo, "merge-base", base, head).strip() if base else ""


class Branch:
    """The change under check: files (path -> status letter), the text of a file before and after, the messages."""

    def __init__(self, repo: Path, base: str, head: str = "HEAD", staged: bool = False, working: bool = False):
        self.repo, self.head, self.staged, self.working = repo, head, staged, working
        self.fork = merge_base(repo, base, head)
        self.files = {}
        if self.fork:
            self._add(git(repo, "diff", "--name-status", "--no-renames", f"{self.fork}..{head}"))
        if staged:
            self._add(git(repo, "diff", "--cached", "--name-status", "--no-renames"))
        if working:
            self._add(git(repo, "diff", "--name-status", "--no-renames", "HEAD"))
            for rel in git(repo, "ls-files", "--others", "--exclude-standard").splitlines():
                if rel.strip():
                    self.files[rel.strip()] = "A"
        self.messages = git(repo, "log", "--format=%B", f"{self.fork}..{head}") if self.fork else ""

    def _add(self, out: str):
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and parts[0]:
                st, rel = parts[0][0], parts[-1]
                if self.files.get(rel) == "A" and st == "M":
                    continue     # added on the branch, then changed: still new
                self.files[rel] = st

    def before(self, rel: str) -> str:
        if not self.fork:
            return ""
        return git(self.repo, "show", f"{self.fork}:{rel}")

    def after(self, rel: str) -> str:
        if self.working:
            p = self.repo / rel
            return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        if self.staged:
            out = git(self.repo, "show", f":{rel}")
            if out or rel in self.files:
                return out
        return git(self.repo, "show", f"{self.head}:{rel}")

    def added_lines(self, rel: str) -> list:
        old = set(self.before(rel).splitlines())
        return [l for l in self.after(rel).splitlines() if l not in old]

    def existed(self, folder: str) -> bool:
        """Did `folder` hold any file where the branch began?"""
        return bool(self.fork) and bool(git(self.repo, "ls-tree", "--name-only", self.fork, folder.rstrip("/") + "/"))


# SECTION 5 — settings


def settings(repo: Path, today: dt.date = None) -> dict:
    """The repository's settings with defaults, and "enforce": True when the check enforces today."""
    s = {"mode": "report", "enforce_from": "", "ignore": [], "readme_skip": []}
    p = repo / CONFIG
    if p.is_file():
        try:
            s.update(json.loads(p.read_text(encoding="utf-8")))
        except ValueError as e:
            raise SystemExit(f"{CONFIG}: not JSON ({e})")
    if s["mode"] not in ("report", "enforce"):
        raise SystemExit(f"{CONFIG}: mode {s['mode']!r}: it is report or enforce")
    today = today or dt.date.today()
    due = s.get("enforce_from") or ""
    s["enforce"] = s["mode"] == "enforce" or (bool(due) and formats.DATE.match(due) is not None
                                             and dt.date.fromisoformat(due) <= today)
    return s


# SECTION 6 — the four requirements


def changelog_touched(before: str, after: str) -> bool:
    """True when the text under the CHANGE LOG heading differs (a new plan: when it has one with a line)."""
    def tail(text):
        m = CHANGE_LOG.search(text)
        return text[m.end():].strip() if m else None
    a, b = tail(after), tail(before)
    return a is not None and a != "" and a != b


def plan_files(repo: Path, company: bool, branch: Branch) -> dict:
    """{id: repository path} of every plan and ticket in the repository at the head of the change."""
    plans = formats.local("plans", company)
    out = {}
    listing = git(repo, "ls-tree", "-r", "--name-only", branch.head, plans + "/").splitlines()
    for rel in listing + [r for r in branch.files if r.startswith(plans + "/")]:
        m = SERIES.match(rel.rsplit("/", 1)[-1])
        if m and rel.endswith(".md"):
            out.setdefault(f"{m.group(1)}-{m.group(2)}", rel)
    return out


def known_prefixes(prefix: str, legacy, rows) -> set:
    out = {prefix, *legacy} - {"", "?"}
    for r in rows:
        out.add(r.get("prefix", ""))
        out.update(r.get("legacy_prefixes", []))
    return out - {""}


def find_ids(text: str, prefixes: set) -> list:
    """Every id with a known prefix in `text`, in order, once each."""
    seen = []
    for m in ID.finditer(text):
        ident = f"{m.group(1)}-{m.group(2)}"
        if m.group(1) in prefixes and ident not in seen:
            seen.append(ident)
    return seen


def _norm(ident: str) -> str:
    """VA-74, VA-074 and VA-0074 name one plan."""
    m = re.match(r"^(.*?)(\d+)$", ident)
    return f"{m.group(1)}{int(m.group(2))}" if m else ident


def check(repo: Path, branch: Branch, prefix: str, legacy=(), rows=(), company: bool = False,
          pr_text: str = "", branch_name: str = "", cfg: dict = None) -> dict:
    """{"source": [...], "missing": [messages], "notes": [messages]} for one change."""
    cfg = cfg or settings(repo)
    files = branch.files
    source = sorted(r for r, st in files.items() if st != "D" and is_source(r, cfg["ignore"]))
    out = {"source": source, "missing": [], "notes": []}
    if not source:
        return out
    shown = ", ".join(source[:3]) + (f" and {len(source) - 3} more" if len(source) > 3 else "")

    # fix note or CHANGELOG line
    fixes = [r for r, st in files.items() if st != "D" and r.endswith(".md")
             and ("/fixes/" in f"/{r}") and not r.endswith("/README.md")]
    logs = [r for r, st in files.items() if st != "D" and r.rsplit("/", 1)[-1] == "CHANGELOG.md"
            and branch.added_lines(r)]
    if not fixes and not logs:
        where = "03-Documents_&_Assets/fixes/<component>/" if company else "docs/fixes/<component>/"
        out["missing"].append(
            f"fix: the branch changes source code ({shown}) but carries no fix note and no CHANGELOG line. "
            f"Add a fix note in {where} (new.py fix \"<what broke>\" --folder <component>) or a line in CHANGELOG.md.")

    # a plan or ticket id, with its CHANGE LOG touched
    text = re.sub(r"<!--.*?-->", "", "\n".join([branch.messages, pr_text, branch_name]), flags=re.S)
    named = find_ids(text, known_prefixes(prefix, legacy, rows))
    here = {_norm(k): v for k, v in plan_files(repo, company, branch).items()}
    own = {prefix, *legacy}

    def touched(rel):
        return rel in files and files[rel] != "D" and changelog_touched(branch.before(rel), branch.after(rel))

    local_named = [i for i in named if _norm(i) in here]
    foreign = [i for i in named if _norm(i) not in here and i.split("-")[0] not in own]
    if any(touched(here[_norm(i)]) for i in local_named):
        pass
    elif local_named:
        rel = here[_norm(local_named[0])]
        out["missing"].append(
            f"plan: {local_named[0]} is named, but its CHANGE LOG is not touched in this branch. Add one line under "
            f"\"## CHANGE LOG\" in {rel}: the date, who, what changed, why and the source (rule V-26).")
    elif foreign:
        out["notes"].append(f"plan: {', '.join(foreign)} lives in another repository; its CHANGE LOG is not checked "
                            "from here")
    elif named:
        out["missing"].append(
            f"plan: {', '.join(named)} is named, but no such plan or ticket is in this repository. Name the plan or "
            "ticket this work belongs to (new.py ticket \"<title>\" makes one).")
    else:
        done = [rel for rel in here.values() if touched(rel)]
        if done and not (branch.messages.strip() or pr_text.strip()):
            out["notes"].append(f"plan: {done[0]}'s CHANGE LOG is touched; name its id in the commit message too")
        else:
            out["missing"].append(
                "plan: no plan or ticket id is named in the commit messages, the pull request or the branch name. "
                f"Name the one this work belongs to ({prefix}-NNN) and add a line to its CHANGE LOG; new.py ticket "
                "\"<title>\" makes one when there is none.")

    # data map
    stores = []
    for rel, st in sorted(files.items()):
        if st == "D":
            continue
        if st == "A" and _match(rel, MIGRATION_PATHS):
            stores.append(f"{rel} (a migration)")
        elif _match(rel, SCHEMA_FILES):
            stores.append(f"{rel} (a schema file)")
        elif is_source(rel, cfg["ignore"]) and not _match(rel, TESTS):
            added = branch.added_lines(rel)
            if any(TABLE_LINE.search(l) for l in added):
                stores.append(f"{rel} (a table)")
            elif any(FILE_STORE_LINE.search(l) and not l.lstrip().startswith(("#", "//", "--", "*")) for l in added):
                stores.append(f"{rel} (a file store)")
    if stores:
        map_changed = [m for m in DATA_MAPS if m in files and files[m] != "D"]
        said = [m.group(1).strip() for m in DATA_MAP_LINE.finditer(text)
                if m.group(1).strip().strip("*`").lower() not in ("", "none", "n/a", "-", "—", "tbd")]
        if not map_changed and not said:
            where = ("a row in 03-Documents_&_Assets/data-map.md" if company else
                     "a line \"Data map: <the row the company's data map needs>\" in the commit message or the pull "
                     "request (the map is 03-Documents_&_Assets/data-map.md in Veyral-io/veyral-company)")
            out["missing"].append(
                f"data-map: the branch adds a store ({'; '.join(stores[:3])}{' …' if len(stores) > 3 else ''}) but "
                f"names no data-map row. Add {where}.")

    # a README in each new folder
    skip = README_SKIP + list(cfg["readme_skip"])
    news = set()
    for rel, st in files.items():
        if st != "A" or "/" not in rel or _match(rel, skip):
            continue
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            folder = "/".join(parts[:i])
            if _match(folder + "/", skip):
                break
            if not branch.existed(folder):
                news.add(folder)
                break
    for folder in sorted(news):
        if f"{folder}/README.md" not in files:
            out["missing"].append(f"readme: the new folder {folder}/ has no README.md. Add one that says what the "
                                  "folder holds and how it works (the kit's templates/README.md).")
    return out
