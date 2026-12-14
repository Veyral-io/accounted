#!/usr/bin/env python3
"""new.py — start any Veyral document from the kit's template (VEY-020, VEY-055).

    python3 06-SupportApps/OrganizingKit/scripts/new.py plan "One sign-in for every app" --folder strategy --decision VEY-D-004
    python3 06-SupportApps/OrganizingKit/scripts/new.py ticket "Move the desk page" --parent VEY-020
    printf '%s\n' "First card" "Second card" | python3 06-SupportApps/OrganizingKit/scripts/new.py ticket - --parent VEY-020   # many, one look
    python3 06-SupportApps/OrganizingKit/scripts/new.py decision "Plane stays our board" --meeting <agenda path>
    python3 06-SupportApps/OrganizingKit/scripts/new.py review "Send the brief to the Vera worker" --target VA-061 --proposed-by Vera
    python3 06-SupportApps/OrganizingKit/scripts/new.py agenda "founders meeting" --date 2026-12-12
    python3 06-SupportApps/OrganizingKit/scripts/new.py transcript "founders meeting" --date 2026-12-12 --present "Josef, Craig, Rey" --language en --source "Vexa recording"
    python3 06-SupportApps/OrganizingKit/scripts/new.py notes "founders meeting" --source "pasted by Josef"
    python3 06-SupportApps/OrganizingKit/scripts/new.py handoff "Design the suite" --to reygan
    python3 06-SupportApps/OrganizingKit/scripts/new.py fix "plan numbers taken twice" --folder kit --pr "#183"
    python3 06-SupportApps/OrganizingKit/scripts/new.py feature "The review queue"
    python3 06-SupportApps/OrganizingKit/scripts/new.py register "Decisions"
    python3 06-SupportApps/OrganizingKit/scripts/new.py adr "The backend is written in Elixir"          # a decision record with scored options
    python3 06-SupportApps/OrganizingKit/scripts/new.py module-map "Every source file of the vault" --decision "none (owner's own)"
    python3 06-SupportApps/OrganizingKit/scripts/new.py plan "..." --repo 02-VeyralOS/03-products/novito     # another repository, its prefix

Numbered kinds: a plan or ticket gets <PREFIX>-NNN, a decision <PREFIX>-D-NNN, a review item <PREFIX>-R-NNN, each
its own series under the repository's prefix (kitrepo.py). The number is RESERVED on the forge (GitHub or Forgejo,
forge.py) before the file is written (plannum.py): it counts this checkout, the default branch, every open pull request, every remote branch and
every earlier reservation, then creates the branch reserve/<ID>, which only one worker can do. If the forge cannot be
reached nothing is written, unless you pass --offline (then the number is only the next one in this checkout:
check.py will catch a clash later). The file is written, never overwritten, and its path printed. Nothing is committed.
"""
import argparse
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import formats  # noqa: E402
import kitrepo  # noqa: E402
import plannum  # noqa: E402

KIT = kitrepo.KIT
TEMPLATES = {  # kind -> template file
    "plan": "plan.md", "ticket": "ticket.md", "decision": "decision.md", "review": "review.md",
    "register": "decisions-register.md", "agenda": "agenda.md", "transcript": "transcript.md",
    "notes": "meeting-notes.md", "handoff": "handoff.md", "fix": "fix-note.md", "feature": "feature.md",
    "how-to": "how-to.md", "runbook": "runbook.md",
    "adr": "method/adr.md", "module-map": "method/module-map.md",
}
SERIES = {"plan": "{p}", "ticket": "{p}", "decision": "{p}-D", "review": "{p}-R",   # numbered kinds
          "adr": "{p}-D", "module-map": "{p}"}
PLACEHOLDER_ID = {"plan": "<PREFIX>-NNN", "ticket": "<PREFIX>-NNN", "decision": "<PREFIX>-D-NNN", "review": "<PREFIX>-R-NNN",
                  "adr": "<PREFIX>-D-NNN", "module-map": "<PREFIX>-NNN"}
AS_KIND = {"adr": "decision", "module-map": "plan"}   # the method's kinds (project-architect, project-blueprint)


def slug(text: str, limit: int = 60) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:limit].rstrip("-") or "untitled"


def local(repo: Path, rel: str) -> str:
    return kitrepo.local(repo, rel)


def prefix_of(repo: Path) -> str:
    p = kitrepo.prefix_of(repo)
    if not p:
        sys.exit(f"no prefix for {repo}: add plans/.prefix or a row in the kit's prefixes.json")
    return p


def local_numbers(repo: Path, series: str, kind: str = "plan") -> list:
    """Numbers of `series` (VEY, VEY-D, VEY-R) already in this checkout."""
    seen = []
    roots = {local(repo, "plans"), formats.folder(kind, kitrepo.is_company(repo))} if kind in SERIES else {local(repo, "plans")}
    for root in roots:
        base = repo / root
        if not base.is_dir():
            continue
        for p in base.rglob(f"{series}-*.md"):
            m = re.match(rf"{re.escape(series)}-(\d+)", p.name)
            if m:
                seen.append(int(m.group(1)))
    return seen


def repo_slug(repo: Path) -> str:
    """OWNER/NAME on GitHub: the kit's prefixes.json row for this repository, else its origin."""
    return kitrepo.project_for(repo).get("repo", "")


def me() -> str:
    for key in ("veyral.me", "user.name"):
        r = subprocess.run(["git", "config", key], capture_output=True, text=True)
        if r.stdout.strip():
            return r.stdout.strip()
    return "<owner>"


def set_field(text: str, key: str, value: str) -> str:
    """Set one header line `key: "value"`; add it before the closing --- when the template has none."""
    head, body = formats.split(text)
    line = f'{key}: "{value}"'
    if re.search(rf"^{re.escape(key)}:.*$", head, re.M):
        head = re.sub(rf"^{re.escape(key)}:.*$", lambda _: line, head, count=1, flags=re.M)
    else:
        head = re.sub(r"\n---\n?$", f"\n{line}\n---\n", head, count=1)
    return head + body


def build(kind: str, title: str, repo: Path, a) -> tuple:
    """(destination, text) for a new file of `kind`; reserves a number for numbered kinds."""
    company = kitrepo.is_company(repo)
    today = date.today().isoformat()
    day = a.date or today
    owner = a.owner or me()
    text = (KIT / "templates" / TEMPLATES[kind]).read_text(encoding="utf-8")
    text = text.replace('due: "YYYY-MM-DD"', 'due: ""')      # a due date is set by its owner, never today by default
    text = text.replace('date: "YYYY-MM-DD"', f'date: "{day}"').replace("YYYY-MM-DD", today)
    as_kind = AS_KIND.get(kind, kind)
    folder = formats.folder(as_kind, company) if as_kind in formats.FOLDERS else local(repo, "plans")

    ident = ""
    if kind in SERIES:
        prefix = prefix_of(repo)
        series = SERIES[kind].format(p=prefix)
        fmt = series + "-{n:03d}"
        try:
            ident = plannum.reserve(repo, series, local_numbers(repo, series, as_kind), slug=a.remote or repo_slug(repo),
                                    offline=a.offline, fmt=fmt)
        except plannum.RemoteError as e:
            sys.exit(f"could not reserve a number on {plannum.forge.label()}, nothing written: {e}\n"
                     "(--offline takes the next number in this checkout, unreserved)")
        text = text.replace("<PREFIX>-NNN of the plan it belongs to>", a.parent or "<parent>")
        text = text.replace("**Plan:** <parent> · **Owner:** <name>", f"**Plan:** {a.parent or '<parent>'} · **Owner:** {owner}")
        text = text.replace(PLACEHOLDER_ID[kind], ident)
        name = f"{ident}-{slug(title)}.md"
        dest = repo / folder / (a.folder if as_kind == "plan" else "") / name
    elif kind == "register":
        dest = repo / folder / "README.md"
    elif kind == "handoff":
        who = slug(a.to or "who")
        dest = repo / folder / f"{day}-handoff-to-{who}.md"   # the date first (2026-12-03)
        text = text.replace("Handoff to <who>", f"Handoff to {a.to or '<who>'}")
        text = set_field(text, "to", a.to)
        text = set_field(text, "from", owner)
    elif kind in ("agenda", "transcript"):
        dest = repo / folder / f"{day}-{slug(title)}.md"
    elif kind == "notes":
        dest = repo / folder / f"{day}-{slug(title)}-notes.md"
    elif kind == "fix":
        component = slug(a.folder or a.component or "general")
        dest = repo / folder / component / f"{day}-{slug(title)}.md"
        text = set_field(text, "component", component)
        text = set_field(text, "pr", a.pr or "none yet")
    else:
        dest = repo / folder / f"{slug(title)}.md"

    text = re.sub(r'^title: ".*"$', lambda _: f'title: "{title}"', text, count=1, flags=re.M)
    text = re.sub(r"<(What this plan achieves, in plain words|One unit of work, as a verb and an object|"
                  r"The decision, as a sentence|What should run, as a verb and an object|do the thing|"
                  r"the service or the incident|what|topic|What the feature does|What went wrong|"
                  r"The module map: every folder and source file, with its job)>", title, text)
    text = text.replace("<title>", title)
    for field in ("owner", "from"):
        text = re.sub(rf'^{field}: "<[^"]*>"$', f'{field}: "{owner}"', text, flags=re.M)
    if as_kind == "plan" and kind != "ticket":
        text = set_field(text, "decision", a.decision)
    if kind == "ticket" and a.decision:
        text = set_field(text, "decision", a.decision)
    if as_kind == "decision" and a.meeting:
        text = set_field(text, "meeting", a.meeting)
    if kind == "review":
        text = set_field(text, "proposed_by", a.proposed_by or owner)
        text = set_field(text, "target", a.target)
    if kind == "transcript":
        for f in ("present", "language", "source"):
            text = set_field(text, f, getattr(a, f))
    if kind == "notes":
        text = set_field(text, "source", a.source)
    return dest, text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=sorted(TEMPLATES))
    ap.add_argument("title", help='the title; "-" reads one title a line from stdin and writes one file each, '
                    "with one look at the forge for the whole batch")
    ap.add_argument("--repo", default=".", help="the repository to write in (default: here)")
    ap.add_argument("--folder", default="", help="a topic folder under plans/ (strategy, offer, …); a fix note's component")
    ap.add_argument("--owner", default="")
    ap.add_argument("--parent", default="", help="a ticket's plan, e.g. VEY-020")
    ap.add_argument("--decision", default="", help="the decision that asked for this plan (VEY-D-004), or \"none (owner's own)\" (V-27)")
    ap.add_argument("--meeting", default="", help="a decision's agenda path")
    ap.add_argument("--to", default="", help="a handoff's receiver")
    ap.add_argument("--date", default="", help="the day of an agenda, transcript, notes, handoff or fix note (default today)")
    ap.add_argument("--component", default="", help="a fix note's component")
    ap.add_argument("--pr", default="", help="a fix note's pull request")
    ap.add_argument("--proposed-by", default="", help="a review item's proposer: Vera, an agent, a worker or a person")
    ap.add_argument("--target", default="", help="what a review item would run on: a plan, card or repository")
    ap.add_argument("--present", default="", help="a transcript's people present")
    ap.add_argument("--language", default="", help="a transcript's language")
    ap.add_argument("--source", default="", help="a transcript's or notes' source (the recording, who pasted it)")
    ap.add_argument("--remote", default="", help="OWNER/NAME on the forge, when it is not the kit's row or the origin")
    ap.add_argument("--offline", action="store_true", help="do not reserve on the forge (only the next number in this checkout)")
    a = ap.parse_args()
    if a.date and not formats.DATE.match(a.date):
        sys.exit("--date is written YYYY-MM-DD")
    repo = Path(a.repo)
    titles = [t.strip() for t in sys.stdin if t.strip()] if a.title == "-" else [a.title]
    for title in titles:
        dest, text = build(a.kind, title, repo, a)
        if dest.exists():
            sys.exit(f"{dest} exists already; nothing written")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        print(dest, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
