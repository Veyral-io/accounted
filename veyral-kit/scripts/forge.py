#!/usr/bin/env python3
"""forge.py — one door to the code forge: GitHub today, Forgejo (git.veyral.io) after the switch (VEY-247).

Every script that writes to the forge (opens, merges or reads a pull request, reserves a number) goes through here,
so the switch from GitHub to Forgejo is one setting on each machine, not a change to every script:

    VEYRAL_FORGE=github     the default: the `gh` CLI, as before
    VEYRAL_FORGE=forgejo    Forgejo's own API (v1), with a token

For Forgejo:

    VEYRAL_FORGEJO_URL         the forge's address (default https://git.veyral.io; on the server itself the
                               loopback address works too)
    VEYRAL_FORGEJO_TOKEN       the token; else the file VEYRAL_FORGEJO_TOKEN_FILE names; else the token of the
                               `tea` login whose URL is the forge's (tea's config.yml), so `tea login add` is the
                               only step a machine needs
    VEYRAL_FORGEJO_OWNER       the organisation on Forgejo, when it is not the same name as on GitHub

Reads of the code itself (clone, fetch) may stay on GitHub: it stays a read-only copy after the switch. Pull requests
do not: they live on Forgejo from the switch on.

As a command, the answers are shaped as `gh` shapes them (state OPEN, MERGED or CLOSED; headRefName; isDraft;
reviewRequests), so a script that read `gh pr list --json` reads `forge.py pr-list --json` the same way:

    forge.py which                                    the forge in use, and its address
    forge.py check                                    signs in and says as whom (exit 1 when it cannot)
    forge.py pr-create --head B [--base main] --title T (--body TEXT | --body-file F)     prints the address
    forge.py pr-merge N|URL [--method merge|squash|rebase]
    forge.py pr-view N|URL [--json]
    forge.py pr-list [--state open|closed|merged|all] [--head B] [--limit N] [--json]
    forge.py pr-search WORDS [--state …] [--limit N] [--json]
    forge.py reserve NAME [--base main]               creates the branch; exit 3 when it exists already
    forge.py remote-url                               the clone address of this repository on the forge

Every command takes --repo OWNER/NAME; without it, the repository of the current folder's `origin`.
"""
# SECTION 1 — settings and errors
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_FORGEJO = "https://git.veyral.io"
PAGE = 50                                    # Forgejo's largest page by default
USER_AGENT = "veyral-kit-forge/1"


class ForgeError(Exception):
    """The forge could not be asked, or refused."""


# A network fault, not an answer: a call that failed this way is tried again. A refusal (404, 409, 422) is an
# answer and is never retried.
TRANSIENT = re.compile(r"i/o timeout|timed out|connection reset|connection refused|TLS handshake|EOF|"
                       r"HTTP 50[0234]|could not resolve host|no such host|check your internet connection|"
                       r"temporary failure in name resolution|Remote end closed", re.I)


def tries() -> int:
    return int(os.environ.get("VEYRAL_KIT_GH_TRIES", "5"))     # a very bad network may ask for more


def wait() -> float:
    return float(os.environ.get("VEYRAL_KIT_GH_WAIT", "1"))    # seconds scale of the back-off; the tests set 0


def which() -> str:
    f = os.environ.get("VEYRAL_FORGE", "github").strip().lower() or "github"
    if f not in ("github", "forgejo"):
        raise ForgeError(f"VEYRAL_FORGE is {f!r}: it must be github or forgejo")
    return f


def label() -> str:
    """The forge's name for a message: GitHub or Forgejo."""
    try:
        return "Forgejo" if which() == "forgejo" else "GitHub"
    except ForgeError:
        return "the forge"


def _retry(call):
    err = ""
    for attempt in range(tries()):
        if attempt:
            time.sleep(wait() * min(2 ** attempt, 10))
        try:
            return call()
        except ForgeError as e:
            err = str(e)
            if not TRANSIENT.search(err):
                break
    raise ForgeError(err)


# SECTION 2 — where a repository is


def slug_of_url(url: str) -> str:
    """OWNER/NAME from a clone address on GitHub or on the Forgejo host, else ''."""
    hosts = {"github.com", urllib.parse.urlparse(forgejo_url()).hostname or ""}
    m = re.search(r"^(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)(?::\d+)?[:/]([^/]+)/([^/]+?)(?:\.git)?/?$", url.strip())
    if m and m.group(1) in hosts:
        return f"{m.group(2)}/{m.group(3)}"
    return ""


def slug_of(repo: Path) -> str:
    r = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"], capture_output=True, text=True)
    s = slug_of_url(r.stdout)
    if s:
        return s
    raise ForgeError(f"no GitHub or Forgejo remote for {repo}: pass --repo OWNER/NAME")


def forgejo_url() -> str:
    return (os.environ.get("VEYRAL_FORGEJO_URL") or DEFAULT_FORGEJO).rstrip("/")


def forgejo_slug(slug: str) -> str:
    owner = os.environ.get("VEYRAL_FORGEJO_OWNER", "").strip()
    return f"{owner}/{slug.split('/', 1)[1]}" if owner and "/" in slug else slug


def remote_url(slug: str) -> str:
    if which() == "forgejo":
        return f"{forgejo_url()}/{forgejo_slug(slug)}.git"
    return f"https://github.com/{slug}.git"


# SECTION 3 — GitHub, through gh


def gh(*args: str, cwd=None) -> str:
    def call():
        try:
            r = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120, cwd=cwd)
        except FileNotFoundError as e:
            raise ForgeError(f"gh: {e}") from None
        except subprocess.TimeoutExpired as e:
            raise ForgeError(f"gh: {e} (timed out)") from None
        if r.returncode != 0:
            raise ForgeError((r.stderr or r.stdout).strip() or f"gh {' '.join(args)} failed")
        return r.stdout
    return _retry(call)


def _gh_json(*args: str):
    """The JSON of a gh api call; `--paginate` prints one array per page, so read them all and join."""
    text = gh("api", *args)
    dec, i, out = json.JSONDecoder(), 0, []
    while i < len(text):
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            break
        v, i = dec.raw_decode(text, i)
        out.extend(v) if isinstance(v, list) else out.append(v)
    return out


# SECTION 4 — Forgejo, through its API


def token_from_tea(url: str) -> str:
    """The token of the tea login whose URL is `url`, from tea's config.yml (read by line: no YAML library)."""
    base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    for cfg in (base / "tea" / "config.yml", Path.home() / ".tea" / "tea.yml"):
        if not cfg.is_file():
            continue
        login: dict = {}
        logins = []
        for line in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^\s*(-\s+)?(\w+):\s*(.*?)\s*$", line)
            if not m:
                continue
            if m.group(1):
                login = {}
                logins.append(login)
            login[m.group(2)] = m.group(3).strip("'\"")
        for lg in logins:
            if lg.get("url", "").rstrip("/") == url and lg.get("token"):
                return lg["token"]
    return ""


def forgejo_token() -> str:
    t = os.environ.get("VEYRAL_FORGEJO_TOKEN", "").strip()
    if t:
        return t
    f = os.environ.get("VEYRAL_FORGEJO_TOKEN_FILE", "").strip()
    if f:
        try:
            return Path(f).read_text(encoding="utf-8").strip()
        except OSError as e:
            raise ForgeError(f"the Forgejo token file cannot be read: {e}") from None
    t = token_from_tea(forgejo_url())
    if t:
        return t
    raise ForgeError(f"no Forgejo token: set VEYRAL_FORGEJO_TOKEN or VEYRAL_FORGEJO_TOKEN_FILE, or run "
                     f"`tea login add --url {forgejo_url()} --token <token>`")


def fj(method: str, path: str, body=None, query=None):
    """(JSON answer, headers) of one Forgejo API call, tried again on a network fault."""
    url = f"{forgejo_url()}/api/v1/{path.lstrip('/')}"
    if query:
        url += "?" + urllib.parse.urlencode(query)
    data = json.dumps(body).encode() if body is not None else None
    # our own name: Cloudflare in front of git.veyral.io refuses Python's default one (error 1010, 2026-12-14)
    headers = {"Authorization": f"token {forgejo_token()}", "Accept": "application/json", "User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"

    def call():
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read().decode("utf-8", errors="replace")
                return (json.loads(raw) if raw.strip() else None), r.headers
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            e.close()
            try:
                msg = json.loads(raw).get("message") or raw
            except (ValueError, AttributeError):
                msg = raw
            raise ForgeError(f"Forgejo {method} {path}: HTTP {e.code}: {str(msg).strip()[:300]}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            raise ForgeError(f"Forgejo {method} {path}: {getattr(e, 'reason', e)} (connection refused or timed out)") from None
    return _retry(call)


def fj_pages(path: str, query=None, cap: int = 0) -> list:
    """Every item of a listed answer, page by page (`limit` and `page`)."""
    out, page = [], 1
    while True:
        got, headers = fj("GET", path, query=dict(query or {}, limit=PAGE, page=page))
        got = got or []
        out.extend(got)
        total = headers.get("X-Total-Count") if headers else None
        if len(got) < PAGE or (total and len(out) >= int(total)) or (cap and len(out) >= cap):
            return out[:cap] if cap else out
        page += 1


def _fj_repo(slug: str) -> str:
    return f"repos/{forgejo_slug(slug)}"


# SECTION 5 — what the kit asks: files on the default branch, pull requests, branches, a reservation


def main_paths(slug: str, base: str) -> list:
    if which() == "github":
        tree = _gh_json(f"repos/{slug}/git/trees/{base}?recursive=1")
        return [e["path"] for t in tree for e in t.get("tree", [])]
    out, page = [], 1
    while True:
        got, _ = fj("GET", f"{_fj_repo(slug)}/git/trees/{base}", query={"recursive": "true", "per_page": 1000, "page": page})
        got = got or {}
        items = got.get("tree") or []
        out.extend(e["path"] for e in items if e.get("type", "blob") == "blob")
        if not got.get("truncated") or not items:
            return out
        page += 1


def open_prs(slug: str) -> list:
    """[{number, branch, files:[(path, status)]}] for every open pull request."""
    out = []
    if which() == "github":
        for pr in _gh_json("--paginate", f"repos/{slug}/pulls?state=open&per_page=100"):
            files = _gh_json("--paginate", f"repos/{slug}/pulls/{pr['number']}/files?per_page=100")
            out.append({"number": pr["number"], "branch": pr["head"]["ref"],
                        "files": [(f["filename"], f.get("status", "")) for f in files]})
        return out
    for pr in fj_pages(f"{_fj_repo(slug)}/pulls", {"state": "open"}):
        files = fj_pages(f"{_fj_repo(slug)}/pulls/{pr['number']}/files")
        out.append({"number": pr["number"], "branch": (pr.get("head") or {}).get("ref", ""),
                    "files": [(f["filename"], f.get("status", "")) for f in files]})
    return out


def branches(slug: str) -> list:
    if which() == "github":
        return [b["name"] for b in _gh_json("--paginate", f"repos/{slug}/branches?per_page=100")]
    return [b["name"] for b in fj_pages(f"{_fj_repo(slug)}/branches")]


def branch_paths(slug: str, base: str, branch: str) -> list:
    """The files a branch changes against the default branch."""
    if which() == "github":
        cmp = _gh_json(f"repos/{slug}/compare/{base}...{branch}")
        return [f["filename"] for c in cmp for f in c.get("files", [])]
    got, _ = fj("GET", f"{_fj_repo(slug)}/compare/{base}...{urllib.parse.quote(branch, safe='/')}")
    seen = []
    for c in (got or {}).get("commits") or []:
        for f in c.get("files") or []:
            if f.get("filename") and f["filename"] not in seen:
                seen.append(f["filename"])
    return seen


def reserve_branch(slug: str, name: str, base: str) -> bool:
    """Create the branch `name` from `base`. True when this call made it, False when it existed already. Creating a
    ref is atomic on both forges: of two callers, one wins."""
    if which() == "github":
        sha = _gh_json(f"repos/{slug}/git/ref/heads/{base}")[0]["object"]["sha"]
        try:
            gh("api", "-X", "POST", f"repos/{slug}/git/refs", "-f", f"ref=refs/heads/{name}", "-f", f"sha={sha}")
            return True
        except ForgeError as e:
            if "already exists" in str(e).lower() or "422" in str(e):
                return False
            raise
    try:
        fj("POST", f"{_fj_repo(slug)}/branches", {"new_branch_name": name, "old_ref_name": base, "old_branch_name": base})
        return True
    except ForgeError as e:
        if "HTTP 409" in str(e) or "already exists" in str(e).lower():
            return False
        raise


# SECTION 6 — pull requests, shaped as gh shapes them

FIELDS = "number,title,url,state,isDraft,headRefName,baseRefName,body,mergedAt,reviewRequests"


def _fj_pr(p: dict) -> dict:
    merged = bool(p.get("merged") or p.get("merged_at") or (p.get("pull_request") or {}).get("merged"))
    state = "MERGED" if merged else ("OPEN" if p.get("state") == "open" else "CLOSED")
    return {"number": p.get("number"), "title": p.get("title", ""), "url": p.get("html_url", ""), "state": state,
            "isDraft": bool(p.get("draft") or (p.get("pull_request") or {}).get("draft")),
            "headRefName": (p.get("head") or {}).get("ref", ""), "baseRefName": (p.get("base") or {}).get("ref", ""),
            "body": p.get("body") or "", "mergedAt": p.get("merged_at") or (p.get("pull_request") or {}).get("merged_at") or "",
            "reviewRequests": [{"login": r.get("login", "")} for r in p.get("requested_reviewers") or [] if r]}


def pr_number(ref) -> int:
    m = re.search(r"(\d+)/?$", str(ref).strip())
    if not m:
        raise ForgeError(f"not a pull request number or address: {ref}")
    return int(m.group(1))


def pr_create(slug: str, head: str, base: str, title: str, body: str) -> dict:
    """{number, url} of the new pull request."""
    if which() == "github":
        out = gh("pr", "create", "-R", slug, "--base", base, "--head", head, "--title", title, "--body", body)
        url = next((w for w in out.split() if w.startswith("http")), out.strip())
        return {"number": pr_number(url), "url": url}
    got, _ = fj("POST", f"{_fj_repo(slug)}/pulls", {"head": head, "base": base, "title": title, "body": body})
    return {"number": got["number"], "url": got.get("html_url", "")}


def pr_merge(slug: str, ref, method: str = "merge") -> None:
    if method not in ("merge", "squash", "rebase"):
        raise ForgeError(f"merge method {method!r}: merge, squash or rebase")
    n = pr_number(ref)
    if which() == "github":
        gh("pr", "merge", str(n), "-R", slug, f"--{method}")
        return
    fj("POST", f"{_fj_repo(slug)}/pulls/{n}/merge", {"Do": method})


def pr_view(slug: str, ref) -> dict:
    n = pr_number(ref)
    if which() == "github":
        return json.loads(gh("pr", "view", str(n), "-R", slug, "--json", FIELDS))
    got, _ = fj("GET", f"{_fj_repo(slug)}/pulls/{n}")
    return _fj_pr(got)


def pr_list(slug: str, state: str = "open", head: str = "", limit: int = 100) -> list:
    if state not in ("open", "closed", "merged", "all"):
        raise ForgeError(f"state {state!r}: open, closed, merged or all")
    if which() == "github":
        args = ["pr", "list", "-R", slug, "--state", state, "--limit", str(limit), "--json", FIELDS]
        if head:
            args += ["--head", head]
        return json.loads(gh(*args))
    want = {"open": "open", "closed": "closed", "merged": "closed", "all": "all"}[state]
    out = []
    page = 1
    while len(out) < limit:
        got, _ = fj("GET", f"{_fj_repo(slug)}/pulls", query={"state": want, "sort": "recentupdate", "limit": PAGE, "page": page})
        got = got or []
        for p in map(_fj_pr, got):
            if head and p["headRefName"] != head:
                continue
            if state == "merged" and p["state"] != "MERGED":
                continue
            if state == "closed" and p["state"] != "CLOSED":
                continue
            out.append(p)
        if len(got) < PAGE:
            break
        page += 1
    return out[:limit]


def pr_search(slug: str, words: str, state: str = "open", limit: int = 30) -> list:
    if which() == "github":
        return json.loads(gh("pr", "list", "-R", slug, "--state", state, "--limit", str(limit), "--search", words,
                             "--json", FIELDS))
    want = {"open": "open", "closed": "closed", "merged": "closed", "all": "all"}.get(state, "open")
    got = fj_pages(f"{_fj_repo(slug)}/issues", {"type": "pulls", "state": want, "q": words}, cap=limit * 2)
    out = [_fj_pr(p) for p in got]
    if state == "merged":
        out = [p for p in out if p["state"] == "MERGED"]
    elif state == "closed":
        out = [p for p in out if p["state"] == "CLOSED"]
    return out[:limit]


def whoami() -> str:
    if which() == "github":
        return gh("api", "user", "--jq", ".login").strip()
    got, _ = fj("GET", "user")
    return (got or {}).get("login", "")


# SECTION 7 — the command


def _print_prs(rows, as_json):
    if as_json:
        print(json.dumps(rows))
        return
    for p in rows:
        print(f"#{p['number']}\t{p['state']}\t{p.get('headRefName', '')}\t{p['title']}\t{p['url']}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default="", help="OWNER/NAME (default: the current folder's origin)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("which")
    sub.add_parser("check")
    sub.add_parser("remote-url")
    c = sub.add_parser("pr-create")
    c.add_argument("--head", required=True)
    c.add_argument("--base", default="main")
    c.add_argument("--title", required=True)
    g = c.add_mutually_exclusive_group(required=True)
    g.add_argument("--body")
    g.add_argument("--body-file")
    m = sub.add_parser("pr-merge")
    m.add_argument("pr")
    m.add_argument("--method", default="merge")
    v = sub.add_parser("pr-view")
    v.add_argument("pr")
    v.add_argument("--json", action="store_true")
    ls = sub.add_parser("pr-list")
    ls.add_argument("--state", default="open")
    ls.add_argument("--head", default="")
    ls.add_argument("--limit", type=int, default=100)
    ls.add_argument("--json", action="store_true")
    s = sub.add_parser("pr-search")
    s.add_argument("words")
    s.add_argument("--state", default="open")
    s.add_argument("--limit", type=int, default=30)
    s.add_argument("--json", action="store_true")
    r = sub.add_parser("reserve")
    r.add_argument("name")
    r.add_argument("--base", default="main")
    for p in sub.choices.values():           # --repo is taken after the command too
        p.add_argument("--repo", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        forge = which()
        if a.cmd == "which":
            print(f"{forge}\t{forgejo_url() if forge == 'forgejo' else 'https://github.com'}")
            return 0
        if a.cmd == "check":
            print(f"{forge}: signed in as {whoami() or '(no name)'}")
            return 0
        slug = a.repo or slug_of(Path.cwd())
        if a.cmd == "remote-url":
            print(remote_url(slug))
        elif a.cmd == "pr-create":
            body = Path(a.body_file).read_text(encoding="utf-8") if a.body_file else a.body
            print(pr_create(slug, a.head, a.base, a.title, body)["url"])
        elif a.cmd == "pr-merge":
            pr_merge(slug, a.pr, a.method)
            print(f"merged #{pr_number(a.pr)}")
        elif a.cmd == "pr-view":
            p = pr_view(slug, a.pr)
            print(json.dumps(p) if a.json else f"#{p['number']}\t{p['state']}\t{p['title']}\t{p['url']}")
        elif a.cmd == "pr-list":
            _print_prs(pr_list(slug, a.state, a.head, a.limit), a.json)
        elif a.cmd == "pr-search":
            _print_prs(pr_search(slug, a.words, a.state, a.limit), a.json)
        elif a.cmd == "reserve":
            if not reserve_branch(slug, a.name, a.base):
                print(f"taken: {a.name} exists already", file=sys.stderr)
                return 3
            print(f"reserved {a.name}")
        return 0
    except ForgeError as e:
        print(f"forge.py ({label()}): {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
