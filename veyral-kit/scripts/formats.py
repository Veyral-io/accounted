"""formats.py — the one description of every Veyral document, and the one check of each (VEY-055 A2).

check.py, scripts/status.py and the Console (06-SupportApps/Console/veyral_ui/) import this module, so a header, a
status, a card or an agenda reads the same everywhere. Everything here is a pure function of the text it is given,
except `statuses()`, which reads the kit's own statuses.json once.

    from formats import front_matter, kind_of, check, group_of

    meta = front_matter(text)                       # {} when the file has no header
    kind = kind_of("04-VeyralPlans/company/VEY-020-x.md", meta, company=True)    # "plan"
    for level, message in check(kind, rel, text, prefix="VEY"):
        print(level, message)                       # "error" | "warning", "<rel>: <field>: <what is wrong>"

A check returns errors (what the format requires) and warnings (debt the owner pays down, like a missing due date).
Whether an error stops anything is the caller's choice: check.py makes old files' errors warnings and keeps them
errors in files a branch adds or changes (grandfathering).
"""
import json
import re
from functools import lru_cache
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------------------------------------------------------
# Where each kind lives. Paths are the kit's (a product repository); the company repository names a few folders
# its own way (COMPANY_NAMES), longest match first.
# ---------------------------------------------------------------------------------------------------------------
COMPANY_NAMES = {
    "plans": "04-VeyralPlans",
    "docs/meetings": "03-Documents_&_Assets/03_Meetings",
    "docs": "03-Documents_&_Assets",
    "handoffs": "03-Documents_&_Assets/02-Handoffs",
}
FOLDERS = {  # kind -> folder in a product repository
    "plan": "plans",
    "ticket": "plans/tickets",
    "review": "plans/review",
    "decision": "docs/decisions",
    "register": "docs/decisions",
    "agenda": "docs/meetings/agendas",
    "transcript": "docs/meetings/transcripts",
    "notes": "docs/meetings/intake",
    "handoff": "handoffs",
    "fix": "docs/fixes",
    "feature": "docs/features",
    "how-to": "docs/how-to",
    "runbook": "docs/runbooks",
}
# Where a check looks for documents, as kit paths (mapped for the company), and what it never reads.
COMPANY_ROOTS = ("04-VeyralPlans", "03-Documents_&_Assets", "01-VeyralConsulting/services", "01-VeyralConsulting/marketing",
                 "05-PersonalTodos", "TODO.md")
PRODUCT_ROOTS = ("plans", "docs", "handoffs", "TODO.md")
SKIP = ("03-Documents_&_Assets/kit/", "03-Documents_&_Assets/06-Projects/", "01-VeyralConsulting/marketing/research/",
        "docs/kit/")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".yggdrasil", "deps", "_build", "dist", "build", "target",
             "vendor", ".elixir_ls", "archive", "base", "reference"}
INDEX_NAMES = {"README.md", "TEMPLATE.md", "CHANGELOG.md", "PROGRESS.md", "ROADMAP.md"}
RECORD_KINDS = {"transcript", "notes", "handoff", "fix"}   # records of a moment: never edited, no CHANGE LOG

DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PLACEHOLDER = re.compile(r"<[^<>]{2,}>|YYYY-MM-DD|\bNNN\b")
UPDATE_SECTION = re.compile(r"^(#+ |\*\*)(Update|Correction|Addendum)[^\n]{0,12}\d{4}-\d{2}-\d{2}", re.M)
TICK = re.compile(r"^- \[( |x|X)\] \S")
COMMENT = re.compile(r"^- \d{4}-\d{2}-\d{2} · [^:]+: \S")
DECISION_NONE = "none (owner's own)"


def local(rel: str, company: bool) -> str:
    """The kit path `rel` as the repository names it."""
    if not company:
        return rel
    for kit_path in sorted(COMPANY_NAMES, key=len, reverse=True):
        if rel == kit_path or rel.startswith(kit_path + "/"):
            return COMPANY_NAMES[kit_path] + rel[len(kit_path):]
    return rel


def folder(kind: str, company: bool) -> str:
    return local(FOLDERS[kind], company)


# ---------------------------------------------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------------------------------------------
def front_matter(text: str) -> dict:
    """The header as a dict ({} when the file does not start with one). Plain `key: "value"` lines; the value's
    quotes are dropped and a ` #` comment after it is ignored. The same rules as scripts/status.py."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end < 0:
        return {}
    meta = {}
    for line in text[4:end].splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not m:
            continue
        value = m.group(2).split(" #")[0].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[m.group(1)] = value
    return meta


def split(text: str) -> tuple:
    """(header with its --- lines, body). No header: ("", text)."""
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---", 4)
    if end < 0:
        return "", text
    stop = text.find("\n", end + 4)
    stop = len(text) if stop < 0 else stop + 1
    return text[:stop], text[stop:]


def sections(body: str) -> dict:
    """{heading: text} for the level-2 sections, in order; text before the first heading is under ''.
    A heading inside a fenced code block is not a heading."""
    out, current, buf, fence = {}, "", [], False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^## (.+?)\s*$", line)
        if m:
            out[current] = "\n".join(buf).strip("\n")
            current, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    out[current] = "\n".join(buf).strip("\n")
    return out


def cells(line: str) -> list:
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|"):
        inner = inner[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", inner)]


def tables(text: str) -> list:
    """Every Markdown table in `text`: [{"columns": [...], "rows": [[...], ...], "line": n}], line 1-based."""
    out, cur = [], None
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("|"):
            row = cells(line)
            if cur is None:
                cur = {"columns": row, "rows": [], "line": n}
                out.append(cur)
            elif all(re.fullmatch(r":?-{2,}:?", c) for c in row if c):
                continue
            else:
                cur["rows"].append(row)
        else:
            cur = None
    return out


def first_heading(text: str) -> str:
    m = re.search(r"^#\s+(.+)$", split(text)[1], re.M)
    return m.group(1).strip() if m else ""


def id_list(value: str) -> list:
    """`"VEY-055, VA-012"` -> ["VEY-055", "VA-012"]."""
    return re.findall(r"\b[A-Z]+(?:-[A-Z])?-\d+[a-z]?\b", value or "")


# ---------------------------------------------------------------------------------------------------------------
# Statuses
# ---------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def statuses(path: Path = None) -> dict:
    return _load(str(path or KIT / "statuses.json"))


STATUS_OBJECT = {  # kind -> the status list it uses
    "plan": "plan", "ticket": "card", "decision": "decision", "review": "review", "agenda": "agenda",
    "register": "register", "transcript": "record", "notes": "record", "handoff": "record", "fix": "record",
}


def allowed(obj: str) -> list:
    o = statuses()["objects"][obj]
    return o["states"] + o.get("side", []) + o.get("terminal", [])


def canonical(obj: str, value: str) -> tuple:
    """(canonical status, how): how is "exact", "alias" (a spelling the kit reads but does not write) or ""."""
    o = statuses()["objects"][obj]
    if value in allowed(obj):
        return value, "exact"
    if value in o.get("aliases", {}):
        return o["aliases"][value], "alias"
    return "", ""


def group_of(status: str) -> str:
    """The Console's group for a status as written ("other" when no list knows it, "none" when empty)."""
    g = statuses()["groups"]["map"]
    s = (status or "").strip().lower()
    if not s:
        return "none"
    if s in g:
        return g[s]
    for word, group in g.items():   # "Built on fixtures", "In progress (phase 2)"
        if s.startswith(word):
            return group
    return "other"


# ---------------------------------------------------------------------------------------------------------------
# Which kind a file is
# ---------------------------------------------------------------------------------------------------------------
def kind_of(rel: str, meta: dict, company: bool) -> str:
    """The kind of the file at repository path `rel`: one of FOLDERS' keys, "todo", "queue", "document", or ""
    for a file the kit does not check (an index README, a raw text)."""
    name = rel.rsplit("/", 1)[-1]
    if not name.endswith(".md"):
        return ""
    plans = local("plans", company)
    if rel == f"{plans}/README.md":
        return "queue"
    if rel == f"{folder('register', company)}/README.md":
        return "register"
    if rel == "TODO.md" or (company and rel.startswith("05-PersonalTodos/") and name != "README.md"):
        return "todo"
    if name in INDEX_NAMES:
        return ""
    if rel.startswith(f"{plans}/agreements/"):
        return ""    # a founders' agreement (the Console's agreements.py): its votes have their own format
    under = lambda kind: rel.startswith(folder(kind, company) + "/")   # noqa: E731
    if under("ticket"):
        return "ticket"
    if under("review"):
        return "review"
    if rel.startswith(plans + "/"):
        return "plan"
    if under("decision"):
        return "decision"
    for kind in ("agenda", "transcript", "notes", "fix", "feature", "how-to", "runbook"):
        if under(kind):
            return kind
    if "/agendas/" in f"/{rel}":
        return "agenda"
    if "/transcripts/" in f"/{rel}":
        return "transcript"
    if under("handoff") or re.match(r"^\d{4}-\d{2}-\d{2}-handoff-to-", name):
        return "handoff"
    t = (meta.get("type") or "").strip().lower()
    if t in ("feature", "how-to", "runbook"):
        return t
    return "document"


# ---------------------------------------------------------------------------------------------------------------
# Checks. Each returns [(level, message)]; level "error" or "warning". Messages name the file, the field and,
# for a status, the allowed values.
# ---------------------------------------------------------------------------------------------------------------
class _Out(list):
    def __init__(self, rel):
        super().__init__()
        self.rel = rel

    def error(self, field, msg):
        self.append(("error", f"{self.rel}: {field}: {msg}"))

    def warn(self, field, msg):
        self.append(("warning", f"{self.rel}: {field}: {msg}"))


def _need(out, meta, fields, placeholders=True):
    for f in fields:
        v = (meta.get(f) or "").strip()
        if not v:
            out.error(f, "empty or missing in the header")
        elif placeholders and PLACEHOLDER.search(v):
            out.error(f, f"still holds the template's placeholder ({v!r})")


def _dates(out, meta, fields):
    for f in fields:
        v = (meta.get(f) or "").strip()
        if v and not DATE.match(v) and not PLACEHOLDER.search(v):
            out.error(f, f"{v!r} is not a date written YYYY-MM-DD")


def _status(out, meta, obj):
    v = (meta.get("status") or "").strip()
    if not v:
        out.error("status", f"missing; allowed: {', '.join(allowed(obj))}")
        return ""
    value, how = canonical(obj, v)
    if not how:
        out.error("status", f"{v!r} is not a {obj} status; allowed: {', '.join(allowed(obj))}")
        return ""
    if how == "alias":
        out.error("status", f"{v!r} is an old spelling; write {value!r} (allowed: {', '.join(allowed(obj))})")
    return value


def _sections(out, body, wanted, ordered=True):
    have = [h for h in sections(body) if h]
    missing = [w for w in wanted if w not in have]
    for w in missing:
        out.error("section", f"no '## {w}'")
    if ordered and not missing:
        pos = [have.index(w) for w in wanted]
        if pos != sorted(pos):
            out.warn("section", f"the sections are not in the kit's order: {', '.join(wanted)}")


def _tail(out, text, kind):
    body = split(text)[1]
    if "\n## References" not in "\n" + body:
        out.warn("References", "no '## References' section (headers.md)")
    if kind in RECORD_KINDS:
        return
    if "## CHANGE LOG" not in body:
        out.warn("CHANGE LOG", "no '## CHANGE LOG' at the end (V-26)")
    elif UPDATE_SECTION.search(body.split("## CHANGE LOG")[0]):
        out.warn("CHANGE LOG", "a dated update section in the body; fold it in and log it at the end (V-26)")


def _id_and_name(out, meta, rel, pattern, prefix, legacy, label):
    name = rel.rsplit("/", 1)[-1]
    m = re.match(pattern, name)
    if not m:
        out.error("name", f"is not {label}")
        return ""
    ident = m.group(1)
    head = ident.rsplit("-", 1)[0]
    base = head.split("-")[0]
    if prefix and base != prefix:
        if base in (legacy or ()):
            out.warn("name", f"prefix {base} is an older prefix of this project; new files take {prefix}")
        else:
            out.error("name", f"prefix {base}, this project's is {prefix}")
    if meta.get("id") and meta["id"] != ident:
        out.error("id", f"{meta['id']!r} does not match the file name ({ident})")
    if not meta.get("id"):
        out.error("id", "missing in the header")
    return ident


def check_plan(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _id_and_name(out, meta, rel, r"^([A-Z]+-\d+[a-z]?)-[a-z0-9-]+\.md$", prefix, legacy, "<PREFIX>-NNN-name.md")
    _need(out, meta, ("title", "owner", "updated"))
    _dates(out, meta, ("created", "updated", "due", "start", "validated_on"))
    status = _status(out, meta, "plan")
    if status in statuses()["objects"]["plan"]["needs_validation"] and not (meta.get("validated_by") and meta.get("validated_on")):
        out.error("validated_by", f"status {status} but validated_by/validated_on are empty (V-19)")
    if "decision" not in meta or not meta["decision"].strip():
        out.error("decision", f"missing: name the decision that asked for this plan, or write {DECISION_NONE!r} (V-27)")
    elif meta["decision"].strip() != DECISION_NONE and not id_list(meta["decision"]):
        out.error("decision", f"{meta['decision']!r} is not a decision id (<PREFIX>-D-NNN) or {DECISION_NONE!r} (V-27)")
    if status not in ("Done", "Rejected", "Superseded", "Deferred") and not meta.get("due"):
        out.warn("due", "no due date")
    _tail(out, text, "plan")
    return out


def check_ticket(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _id_and_name(out, meta, rel, r"^([A-Z]+-\d+[a-z]?)-[a-z0-9-]+\.md$", prefix, legacy, "<PREFIX>-NNN-name.md")
    _need(out, meta, ("title", "parent", "owner", "updated"))
    if meta.get("parent") and not id_list(meta["parent"]):
        out.error("parent", f"{meta['parent']!r} is not a plan id (<PREFIX>-NNN)")
    _dates(out, meta, ("created", "updated", "due", "start"))
    _status(out, meta, "card")
    body = split(text)[1]
    _sections(out, body, ["Description", "Checklist", "Comments"])
    secs = sections(body)
    for line in secs.get("Checklist", "").split("\n"):
        if line.startswith("- ") and not TICK.match(line):
            out.error("Checklist", f"{line[:50]!r} is not '- [ ] item' or '- [x] item'")
    for line in secs.get("Comments", "").split("\n"):
        if line.startswith("- ") and not COMMENT.match(line):
            out.error("Comments", f"{line[:50]!r} is not '- YYYY-MM-DD · who: text'")
    _tail(out, text, "ticket")
    return out


def check_decision(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _id_and_name(out, meta, rel, r"^([A-Z]+-D-\d+)-[a-z0-9-]+\.md$", prefix, legacy, "<PREFIX>-D-NNN-name.md")
    _need(out, meta, ("title", "owner", "updated"))
    _dates(out, meta, ("created", "updated", "decided_on"))
    status = _status(out, meta, "decision")
    if status in ("agreed", "validated"):
        _need(out, meta, ("decided_on", "agreed_by", "meeting"))
    for f in ("plans", "cards"):
        if meta.get(f) and not id_list(meta[f]) and meta[f].strip().lower() != "none":
            out.error(f, f"{meta[f]!r} is not a list of ids (VEY-055, VA-012)")
    _sections(out, split(text)[1], ["Context", "Options", "Decision", "Consequences"])
    _tail(out, text, "decision")
    return out


REGISTER_COLUMNS = ["Id", "Date", "Meeting", "Decision", "Agreed by", "Status", "Plans", "Cards"]


def check_register(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _need(out, meta, ("title", "updated"))
    _status(out, meta, "register")
    tbl = [t for t in tables(split(text)[1]) if t["columns"] and t["columns"][0] == "Id"]
    if not tbl:
        out.error("table", f"no register table; its columns are {', '.join(REGISTER_COLUMNS)}")
    for t in tbl:
        if t["columns"] != REGISTER_COLUMNS:
            out.error("table", f"columns {t['columns']}; the register's are {', '.join(REGISTER_COLUMNS)}")
            continue
        for r in t["rows"]:
            row = dict(zip(REGISTER_COLUMNS, r + [""] * 8))
            ident = row["Id"].strip("`[] ")
            if not re.fullmatch(r"[A-Z]+-D-\d+", ident.split("]")[0]):
                out.error("table", f"row {row['Id']!r}: Id is not <PREFIX>-D-NNN")
            v = row["Status"]
            if v and not canonical("decision", v)[1]:
                out.error("table", f"row {row['Id']}: status {v!r}; allowed: {', '.join(allowed('decision'))}")
            if row["Date"] and not DATE.match(row["Date"]):
                out.error("table", f"row {row['Id']}: date {row['Date']!r} is not YYYY-MM-DD")
    _tail(out, text, "register")
    return out


AGENDA_SECTIONS = ["Decisions needed", "Validate", "Topics", "Decisions", "Actions"]
TOPIC_COLUMNS = ["Time", "Topic", "Owner", "Output"]
ACTION_COLUMNS = ["Action", "Owner", "Due", "Copied to the list"]


def check_agenda(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-<topic>.md (rename it once the date is fixed)")
    _need(out, meta, ("title", "owner", "updated"))
    t = (meta.get("type") or "").strip()
    if t == "document":
        out.warn("type", "'document' is the old type of an agenda; write 'agenda'")
    elif t != "agenda":
        out.error("type", f"{t!r}; an agenda's type is 'agenda'")
    _status(out, meta, "agenda")
    body = split(text)[1]
    _sections(out, body, AGENDA_SECTIONS)
    secs = sections(body)
    for name, cols in (("Topics", TOPIC_COLUMNS), ("Actions", ACTION_COLUMNS)):
        tb = tables(secs.get(name, ""))
        if name in secs and not tb:
            out.error(name, f"no table; its columns are {', '.join(cols)}")
        for tbl in tb[:1]:
            if tbl["columns"][:len(cols)] != cols:
                out.error(name, f"columns {tbl['columns']}; an agenda's are {', '.join(cols)} (then optional Plan)")
    _tail(out, text, "agenda")
    return out


def check_transcript(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-<topic>.md")
    _need(out, meta, ("title", "date", "present", "language", "source"))
    _dates(out, meta, ("date",))
    _status(out, meta, "record")
    return out


def check_notes(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+-notes\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-<topic>-notes.md")
    _need(out, meta, ("title", "date", "from", "source"))
    _dates(out, meta, ("date",))
    _status(out, meta, "record")
    return out


def check_handoff(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-handoff-to-[a-z0-9-]+\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-handoff-to-<who>.md")
    if meta:
        _need(out, meta, ("title", "from", "to", "date"))
        _dates(out, meta, ("date",))
        _status(out, meta, "record")
    elif not re.search(r"\*\*From:\*\*.*·\s*\*\*To:\*\*", text):
        out.error("header", "no header and no '**From:** · **To:**' line")
    _tail(out, text, "handoff")
    return out


def check_fix(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-<slug>.md")
    _need(out, meta, ("title", "date", "component", "pr"))
    _dates(out, meta, ("date",))
    _status(out, meta, "record")
    _sections(out, split(text)[1], ["What was wrong", "Why", "What changed", "How it is tested"])
    _tail(out, text, "fix")
    return out


# The short fix note (VEY-167): no header, a `# ` title, and the four things every fix note says: what broke, why,
# what changed and the proof. Vera and the vault write them as bold bullets (`- **Broke:**`), table rows
# (`| **Why** |`) or headings (`## Why`); any of the three counts, under any of the names below.
SHORT_FIX_LABELS = (
    ("Broke", "What broke", "Found", "What", "What was wrong", "What was missing", "Problem"),
    ("Why",),
    ("Changed", "What changed", "Fix", "Fixed"),
    ("Proof", "Proven", "Proved", "Verified", "Tests", "Test", "Check", "How it is tested"),
)


def _says(text: str, names) -> bool:
    alt = "|".join(re.escape(n) for n in names)
    return bool(re.search(rf"^(?:- \*\*(?:{alt}):\*\*|\| \*\*(?:{alt})\*\* \||#{{2,3}} (?:{alt})\s*$)", text, re.M | re.I))


def is_short_fix(text: str) -> bool:
    """True when `text` is a fix note in the short form: a `# ` title and the four things it must say."""
    return bool(re.search(r"^# \S", text, re.M)) and all(_says(text, names) for names in SHORT_FIX_LABELS)


def check_short_fix(rel, text):
    out = _Out(rel)
    if not re.match(r"^\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md$", rel.rsplit("/", 1)[-1]):
        out.error("name", "is not YYYY-MM-DD-<slug>.md")
    return out


def check_feature(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _need(out, meta, ("title", "owner", "updated"))
    _dates(out, meta, ("created", "updated"))
    _status(out, meta, "document")
    _sections(out, split(text)[1], ["What it does", "Who uses it", "How to use it", "Limits"])
    _tail(out, text, "feature")
    return out


def check_review(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _id_and_name(out, meta, rel, r"^([A-Z]+-R-\d+)-[a-z0-9-]+\.md$", prefix, legacy, "<PREFIX>-R-NNN-name.md")
    _need(out, meta, ("title", "proposed_by", "target", "updated"))
    _dates(out, meta, ("created", "updated", "approved_on"))
    status = _status(out, meta, "review")
    o = statuses()["objects"]["review"]
    if status in o["approved_states"]:
        _need(out, meta, ("approver", "approved_on"))
        who, by = (meta.get("approver") or "").strip(), (meta.get("proposed_by") or "").strip()
        if who and by and who.lower() == by.lower():
            out.error("approver", f"{who!r} proposed this item; the proposer never approves its own (V-21)")
        names = {n.lower() for a in o["approvers"] for n in (a, a.split()[0])}
        if who and who.lower() not in names:
            out.error("approver", f"{who!r} is not a founder; allowed: {', '.join(o['approvers'])} (V-21)")
    _sections(out, split(text)[1], ["What runs", "Why", "What it touches", "How to undo"])
    _tail(out, text, "review")
    return out


def check_todo(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    marks = set(statuses()["rows"]["todo"].values())
    for tbl in tables(split(text)[1]):
        cols = tbl["columns"]
        if "Done" in cols:
            i = cols.index("Done")
            for k, r in enumerate(tbl["rows"]):
                v = r[i] if i < len(r) else ""
                if v and v not in marks:
                    out.error("Done", f"line {tbl['line'] + k + 2}: {v!r}; a Done cell is ⬜ or ✅")
    for tbl in tables(sections(split(text)[1]).get("From the meetings", "")):
        # the columns of today, or the ones a list written before 2026-12-10 still has
        old = ("Item", "Where") if "Item" in tbl["columns"] else ()
        for c in (*(old or ("What", "Why / done when", "From")), "Due", "Done"):
            if c not in tbl["columns"]:
                out.error("From the meetings", f"the table has no {c} column ({', '.join(TODO_COLUMNS)}; Owner, Plan optional)")
    return out


# ---------------------------------------------------------------------------------------------------------------
# A todo item's words (headers.md, the todo list; RULES.md, rule 27a): one task a person can do, said in plain words.
# The check reads what can be read by a machine: no plan id or "§" first, no file path, not past TODO_MAX_WORDS.
# A row the branch adds or rewrites must pass; a row already there is debt (a warning).
# ---------------------------------------------------------------------------------------------------------------
TODO_COLUMNS = ["What", "Why / done when", "From", "Due", "Done"]
TODO_MAX_WORDS = 20      # the rule says about 15; the check refuses past 20
TASK_LINE = re.compile(r"^\s*[-*]\s+\[(?: |x|X)\]\s+(.*)$")
_MD_LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\([^()\s]*(?:\([^()]*\))?[^()\s]*\)")
_ADDED_BY = re.compile(r"\s*\([^()]*, \d{4}-\d{2}-\d{2}\)$")       # "(Josef Lindbom, 2026-12-02)", the Console's note
_ID_FIRST = re.compile(r"^(?:§|[A-Z]{1,5}(?:-[A-Z])?-\d+[a-z]?\b)")
_URL = re.compile(r"\bhttps?://\S+")
FILE_PATH = re.compile(
    r"(?:[\w&.…-]+/)*[\w&…-]+\.(?:md|py|sh|tsx|ts|json|ya?ml|toml|exs|env|key)\b"     # a file by its ending
    r"|(?<![\w/])\d{2}[-_][\w&-]+/[\w&./-]*"                                           # 05-PersonalTodos/…
    r"|(?<![\w/])~?/(?:[\w.-]+/)+[\w.-]*|~/[\w./-]+")                                   # /srv/x/y, ~/file


def todo_plain(cell: str) -> str:
    """A todo cell as a reader sees it: links by their label, no bold or code marks."""
    return " ".join(_MD_LINK.sub(r"\1", cell or "").replace("**", "").replace("`", "").split())


def todo_what_column(columns: list) -> int:
    """Which column of a todo table holds the item: "What", else "Item", else -1 (the first filled cell)."""
    for name in ("What", "Item"):
        if name in columns:
            return columns.index(name)
    return -1


def todo_rows(text: str) -> list:
    """[(line number, the item's words)] for every tickable row: a table row with a ⬜ or ✅ cell, and `- [ ]` lines."""
    marks = set(statuses()["rows"]["todo"].values())
    out, columns, fence = [], None, False
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("```"):
            fence = not fence
        if fence:
            continue
        task = TASK_LINE.match(line)
        if task:
            out.append((n, todo_plain(_ADDED_BY.sub("", task.group(1)))))
            columns = None
        elif line.lstrip().startswith("|"):
            row = cells(line)
            if all(re.fullmatch(r":?-{2,}:?", c) for c in row if c):
                continue
            if not any(c in marks for c in row):
                columns = columns or row
                continue
            i = todo_what_column(columns or [])
            if not 0 <= i < len(row):
                i = next((k for k, c in enumerate(row) if c and c not in marks), 0)
            out.append((n, todo_plain(row[i])))
        else:
            columns = None
    return out


def todo_item_faults(what: str) -> list:
    """What is wrong with one item's words, each as a short sentence ([] when it passes)."""
    what = todo_plain(what)
    faults = []
    if _ID_FIRST.match(what):
        faults.append("starts with a plan number or §; start with a verb and name the thing in words")
    path = FILE_PATH.search(_URL.sub(" ", what))
    if path:
        faults.append(f"holds a file path ({path.group(0)}); name the thing, and link the file in From")
    words = len([w for w in what.split() if any(c.isalnum() for c in w)])
    if words > TODO_MAX_WORDS:
        faults.append(f"has {words} words; about 15, at most {TODO_MAX_WORDS}; the rest goes in Why / done when")
    return faults


def todo_items(rel: str, text: str, base: str = None) -> list:
    """[(level, message)] for the words of every todo item. `base` is the file as it was before this change ("" for
    a new file): an item not in it is new or rewritten, so a fault is an error. With no base, every fault is a
    warning. Ticking or moving a row keeps its words, so it is never a reason to refuse."""
    before = None if base is None else {what for _, what in todo_rows(base)}
    out = []
    for n, what in todo_rows(text):
        level = "error" if before is not None and what not in before else "warning"
        for fault in todo_item_faults(what):
            out.append((level, f"{rel}: What: line {n}: {fault}: {what[:60]!r}"))
    return out


QUEUE_COLUMNS = ["Document", "Title", "Owner", "Walk-through meeting", "Validated"]


def check_queue(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    marks = set(statuses()["rows"]["queue"].values())
    found = False
    for tbl in tables(split(text)[1]):
        if "Document" not in tbl["columns"]:
            continue
        found = True
        if tbl["columns"] != QUEUE_COLUMNS:
            out.error("queue", f"line {tbl['line']}: columns {tbl['columns']}; the queue's are {', '.join(QUEUE_COLUMNS)}")
            continue
        for k, r in enumerate(tbl["rows"]):
            v = r[4] if len(r) > 4 else ""
            if v and not any(v.startswith(m) for m in marks):
                out.error("Validated", f"line {tbl['line'] + k + 2}: {v[:30]!r}; a Validated cell starts ⬜ or ✅")
    if not found:
        out.warn("queue", f"no queue table ({', '.join(QUEUE_COLUMNS)})")
    return out


def check_document(rel, text, meta, prefix="", legacy=()):
    out = _Out(rel)
    _need(out, meta, ("title", "owner", "updated"))
    _dates(out, meta, ("created", "updated", "due", "start"))
    _status(out, meta, "document")
    _tail(out, text, "document")
    return out


CHECKS = {
    "plan": check_plan, "ticket": check_ticket, "decision": check_decision, "register": check_register,
    "agenda": check_agenda, "transcript": check_transcript, "notes": check_notes, "handoff": check_handoff,
    "fix": check_fix, "feature": check_feature, "review": check_review, "todo": check_todo, "queue": check_queue,
    "document": check_document, "how-to": check_document, "runbook": check_document,
}
NEEDS_HEADER = set(CHECKS) - {"todo", "queue", "handoff"}


# ---------------------------------------------------------------------------------------------------------------
# The line in time (VEY-059): a plan or a statement written or changed on or after BASELINE carries
# `baseline: "<date>"`, the meeting it was written or re-validated after. Always a warning, never an error: the
# history before the line is old until the founders re-validate it, and main never goes red over it. The Console's
# twin is 06-SupportApps/Console/veyral_ui/baseline.py (LINE); a test holds the two dates equal.
# ---------------------------------------------------------------------------------------------------------------
BASELINE = "2026-12-09"
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
# records of their day and working lists: never on one side of the line (the Console's baseline.NOT_STATEMENTS)
NOT_STATEMENTS = {"handoff", "ticket", "transcript", "record", "agreement", "agenda", "todo", "minutes", "log"}
NOT_STATEMENT_DIRS = {"02-Handoffs", "handoffs", "03_Meetings", "meetings", "fixes", "tickets", "agreements"}
BASELINE_KINDS = {"plan", "document", "how-to", "runbook", "feature"}


def baseline_warnings(rel, meta: dict, line: str = BASELINE) -> list:
    """Messages for a plan or document written or changed on or after the line without a `baseline`, one that is not
    a date, or one on a file written before the line that no founders' agreement validated (no `validated_by`).
    Old plans nobody touches are not reported: they are the history, and the Console marks them "Old — to review"."""
    base = (meta.get("baseline") or "").strip()
    if base:
        if not DAY.fullmatch(base):
            return [f"{rel}: baseline: {base!r} is not a date (YYYY-MM-DD)"]
        created = (meta.get("created") or "")[:10]
        if base >= line and not (DAY.fullmatch(created) and created >= line) and not (meta.get("validated_by") or "").strip():
            # a file written before the line leaves "Old — to review" only by the founders' Keep, which writes
            # validated_by with the baseline; a baseline added by hand takes it off the Restart list with no agreement
            return [f"{rel}: baseline: {base} on a file written before the line ({created or 'no created date'}) with no "
                    "validated_by (VEY-059): an old document is kept only by the founders' agreement on the Restart "
                    "view; remove the baseline"]
        return []
    changed = max((meta.get(k) or "")[:10] for k in ("created", "updated"))
    if DAY.fullmatch(changed) and changed >= line:
        return [f"{rel}: baseline: changed {changed}, on or after the line of {line}, with no baseline (VEY-059): add "
                f'baseline: "{line}" when it is new, or re-validate it on the Restart view']
    return []


def _baseline(kind, rel, meta) -> list:
    if kind not in BASELINE_KINDS or not meta:
        return []
    if kind != "plan":
        parts = set(rel.split("/")[:-1])
        name = rel.rsplit("/", 1)[-1]
        if name in ("README.md", "CHANGELOG.md") or NOT_STATEMENT_DIRS & parts or (meta.get("type") or "").strip().lower() in NOT_STATEMENTS:
            return []
    return [("warning", m) for m in baseline_warnings(rel, meta)]


def check(kind: str, rel: str, text: str, prefix: str = "", legacy=()) -> list:
    """[(level, message)] for one file of `kind`."""
    if kind not in CHECKS:
        return []
    meta = front_matter(text)
    if kind == "fix" and not meta and is_short_fix(text):
        return list(check_short_fix(rel, text))
    if kind in NEEDS_HEADER and not meta:
        return [("error", f"{rel}: header: none; a {kind} starts with a header between two --- lines (headers.md)")]
    return list(CHECKS[kind](rel, text, meta, prefix, legacy)) + _baseline(kind, rel, meta)


# ---------------------------------------------------------------------------------------------------------------
# Links both ways (V-27). `index` is {id: (kind, rel, meta, text)} over one repository.
# ---------------------------------------------------------------------------------------------------------------
def links(index: dict) -> list:
    """[(rel, message)]: links written on one side only."""
    out = []
    for ident, (kind, rel, meta, text) in index.items():
        if kind == "decision":
            for f in ("plans", "cards"):
                for other in id_list(meta.get(f, "")):
                    if other in index and ident not in id_list(index[other][2].get("decision", "")):
                        out.append((index[other][1], f"decision: {ident} lists {other} in {f}, but {other} does not name {ident} (V-27)"))
            ag = (meta.get("meeting") or "").strip("` ")
            if ag.endswith(".md"):
                hit = next((v for v in index.values() if v[1].endswith(ag) or ag.endswith(v[1])), None)
                if hit and ident not in hit[3]:
                    out.append((hit[1], f"Decisions: the agenda does not name {ident}, which names it as its meeting (V-27)"))
        elif kind in ("plan", "ticket"):
            for d in id_list(meta.get("decision", "")):
                if d in index and ident not in id_list(index[d][2].get("plans", "") + " " + index[d][2].get("cards", "")):
                    out.append((rel, f"decision: names {d}, but {d} does not list {ident} in plans or cards (V-27)"))
    return out
