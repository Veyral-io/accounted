#!/usr/bin/env python3
"""buildnames.py — a repository must not name the tools and environments we build with (rule V-28).

Vera and the SDKs ship to client companies. A client has none of the tools, hosted services or agent environments
we use to build them, so no file, commit message or branch of those repositories may name one. check.py runs this
for every repository whose prefixes.json row has "no_build_tool_names": true.

The list of names is company data: it lives only in the company repository, in the kit's private folder
(private/build-tool-names.json), so the names themselves never land in a product repository. sync-down.sh never
carries it. A checkout finds the list in this order:

  1. --names FILE
  2. the environment variable VEYRAL_BUILD_NAMES (a path)
  3. git config veyral.buildNames (a path; set it once with --global on a machine that has the company checkout)
  4. the kit's own private/build-tool-names.json, when the kit is the company's
  5. a company checkout above the repository (a product checked out as a submodule of the company repository)

With no list found nothing can be checked: check.py says so as a warning, or as an error with --require-names (CI).

The list file:

  {"names": [{"name": "...", "pattern": "<regex, case-insensitive>", "in": ["files", "messages", "branches"],
              "why": "..."}],
   "allow": {"OWNER/NAME": [{"path": "...", "name": "...", "why": "...", "reviewed_by": "...", "date": "..."}]}}

`in` defaults to files and messages. Nothing is allowed by default.

A name may instead be given as hashes, so the list itself does not spell it out (Josef's private agent system, which must not
appear in any Veyral repository, not even in this list):

  {"name": "...", "words": ["<sha256>", ...], "parts": {"<length>": ["<sha256>", ...]}, "in": ["files"],
   "repos": "all", "why": "..."}

A line is split into runs of letters (NFC). `words` matches a whole run; `parts` matches any stretch of that many
letters inside a run, only where it is written as a word is (all lower, all upper or capitalised: random case is
base64 or a hash). Both compare casefolded. Print the hash of a word with `python3 buildnames.py --hash <word>`.

`"repos": "all"` puts a name in every repository, the company's too, not only those flagged "no_build_tool_names".
There, a file a commit or a pull request adds or changes that names it is refused; old files only report it as debt.
In a flagged repository it is refused everywhere, as the other names are. An allow entry is for one path in one repository
and one name, for a true exception only, reviewed before it is added.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
LIST = Path("06-SupportApps") / "OrganizingKit" / "private" / "build-tool-names.json"
MAX_BYTES = 5 * 1024 * 1024
WHERE = ("files", "messages", "branches")


class NamesError(Exception):
    pass


LETTERS = re.compile(r"[^\W\d_]+")
HEX = re.compile(r"^[0-9a-f]{64}$")


def word_hash(word: str) -> str:
    """The hash a list stores for a word: sha256 of the word casefolded and NFC-normalised."""
    return hashlib.sha256(unicodedata.normalize("NFC", word.casefold()).encode("utf-8")).hexdigest()


class Hashed:
    """A name given as hashes; .search(line) like a compiled pattern."""

    def __init__(self, words, parts):
        self.words = set(words)
        self.parts = {int(n): set(hs) for n, hs in parts.items()}

    @staticmethod
    def _shaped(w: str) -> bool:
        """Written as a word is: all lower, all upper or capitalised (random case is base64 or a hash, not a name)."""
        return w.islower() or w.isupper() or w.istitle()

    def search(self, line: str) -> bool:
        for run in LETTERS.findall(unicodedata.normalize("NFC", line)):
            if word_hash(run) in self.words:
                return True
            for n, hs in self.parts.items():
                for i in range(len(run) - n + 1):
                    w = run[i:i + n]
                    if self._shaped(w) and word_hash(w) in hs:
                        return True
        return False


def _matcher(path, i: int, n: dict):
    name, pattern = n.get("name", ""), n.get("pattern", "")
    words, parts = n.get("words", []), n.get("parts", {})
    if pattern:
        try:
            return re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            raise NamesError(f"{path}: names[{i}] ({name}): bad pattern: {e}")
    hashes = list(words) + [h for hs in parts.values() for h in hs]
    if not hashes or not all(isinstance(h, str) and HEX.match(h) for h in hashes) \
            or not all(str(k).isdigit() for k in parts):
        raise NamesError(f"{path}: names[{i}] ({name}): needs a pattern, or words/parts as sha256 hashes")
    return Hashed(words, parts)


def _git(repo: Path, *args, data: bytes = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=data)


def find_list(repo: Path, explicit: str = "") -> Path:
    """The list file this checkout uses, or None."""
    if explicit:
        return Path(explicit).expanduser()
    env = os.environ.get("VEYRAL_BUILD_NAMES", "").strip()
    if env:
        return Path(env).expanduser()
    r = _git(repo, "config", "--get", "veyral.buildNames")
    if r.returncode == 0 and r.stdout.strip():
        return Path(r.stdout.decode().strip()).expanduser()
    own = KIT / "private" / "build-tool-names.json"
    if own.is_file():
        return own
    for up in [Path(repo).resolve(), *Path(repo).resolve().parents]:
        if (up / LIST).is_file():
            return up / LIST
    return None


def load(path: Path) -> dict:
    """{"names": [(name, matcher, where)], "everywhere": [...], "allow": {...}}; NamesError when the file is not valid.

    "names" are checked in the repositories flagged "no_build_tool_names"; "everywhere" (entries with "repos": "all")
    in every repository."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise NamesError(f"cannot read the build-tool list {path}: {e}")
    names, everywhere = [], []
    for i, n in enumerate(data.get("names", [])):
        name = n.get("name", "")
        where = tuple(n.get("in", ["files", "messages"]))
        if not name or not (n.get("pattern") or n.get("words") or n.get("parts")) or any(w not in WHERE for w in where):
            raise NamesError(f"{path}: names[{i}] needs a name, a pattern and `in` from {list(WHERE)}")
        if n.get("repos", "flagged") not in ("flagged", "all"):
            raise NamesError(f"{path}: names[{i}] ({name}): `repos` is \"flagged\" or \"all\"")
        (everywhere if n.get("repos") == "all" else names).append((name, _matcher(path, i, n), where))
    allow = {k.lower(): v for k, v in data.get("allow", {}).items()}
    for slug, entries in allow.items():
        for e in entries:
            if not all(e.get(k) for k in ("path", "name", "why", "reviewed_by")):
                raise NamesError(f"{path}: allow[{slug}]: every entry needs path, name, why and reviewed_by")
    return {"names": names, "everywhere": everywhere, "allow": allow}


def hits_in(text: str, names: list, where: str) -> list:
    """[(line number, name)] for every line of `text` that holds a name checked in `where`."""
    out = []
    active = [(n, rx) for n, rx, w in names if where in w]
    for no, line in enumerate(text.splitlines(), 1):
        for name, rx in active:
            if rx.search(line):
                out.append((no, name))
    return out


def _blob(repo: Path, spec: str) -> bytes:
    r = _git(repo, "cat-file", "-p", spec)
    return r.stdout if r.returncode == 0 else b""


def _text(data: bytes) -> str:
    if not data or len(data) > MAX_BYTES or b"\0" in data[:8000]:
        return ""
    return data.decode("utf-8", errors="replace")


def tracked(repo: Path, ref: str = "") -> list:
    """Every file git tracks: in the index (ref ""), or in a commit."""
    args = ["ls-tree", "-r", "-z", "--name-only", ref] if ref else ["ls-files", "-z"]
    r = _git(repo, *args)
    return [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p] if r.returncode == 0 else []


def scan_files(repo: Path, paths, names: list, source: str = "work") -> list:
    """[(path, line, name)] in `paths`. source: "work" (the files on disk), "index" (as staged) or a commit."""
    out = []
    for rel in sorted(set(paths)):
        if source == "work":
            p = Path(repo) / rel
            try:
                data = p.read_bytes() if p.is_file() and not p.is_symlink() else b""
            except OSError:
                data = b""
        else:
            data = _blob(repo, f":{rel}" if source == "index" else f"{source}:{rel}")
        out += [(rel, no, name) for no, name in hits_in(_text(data), names, "files")]
        out += [(rel, 0, name) for _, name in hits_in(rel, names, "files")]
    return out


def commits(repo: Path, rng: str, new_only: bool = False) -> list:
    """The commits in the range; with new_only, only those no remote-tracking branch has yet (what a push carries)."""
    r = _git(repo, "rev-list", rng, *(["--not", "--remotes"] if new_only else []))
    return r.stdout.decode().split() if r.returncode == 0 else []


def scan_messages(repo: Path, rng: str, names: list, new_only: bool = False) -> list:
    """[("commit <sha>", line, name)] for the commit messages in the range."""
    out = []
    for sha in commits(repo, rng, new_only):
        msg = _git(repo, "log", "-1", "--format=%B", sha).stdout.decode("utf-8", "replace")
        out += [(f"commit {sha[:12]}", no, name) for no, name in hits_in(msg, names, "messages")]
    return out


def scan_range_files(repo: Path, rng: str, names: list) -> list:
    """[(path, line, name)] in the files the range adds or changes, as they are at its last commit."""
    tip = rng.split("..")[-1] or "HEAD"
    if ".." in rng:
        r = _git(repo, "diff", "--name-only", "-z", "--diff-filter=ACMR", rng)
        paths = [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p]
    else:
        paths = tracked(repo, tip)
    return scan_files(repo, paths, names, tip)


def scan_branch(name: str, names: list) -> list:
    return [(f"branch {name}", 0, n) for _, n in hits_in(name, names, "branches")]


def apply_allow(hits: list, allow: dict, slug: str) -> tuple:
    """(hits not allowed, allow entries for this repository that matched nothing)."""
    entries = allow.get((slug or "").lower(), [])
    used, left = set(), []
    for h in hits:
        match = next((i for i, e in enumerate(entries) if e["path"] == h[0] and e["name"] == h[2]), None)
        if match is None:
            left.append(h)
        else:
            used.add(match)
    return left, [e for i, e in enumerate(entries) if i not in used]


def message(hit: tuple) -> str:
    where, no, name = hit
    at = f"{where}:{no}" if no else where
    return f"{at}: names a tool we build with ({name}); remove it (rule V-28)"


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--hash":
        for w in sys.argv[2:]:
            print(f"{len(unicodedata.normalize('NFC', w.casefold()))} {word_hash(w)}  {w}")
        sys.exit(0)
    sys.exit("usage: buildnames.py --hash WORD...   (the length and the hash a list stores for each word)")
