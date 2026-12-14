#!/usr/bin/env bash
# setup-hooks.sh — install the kit's pre-commit and pre-push hooks in one clone, beside the hooks already there
# (VEY-055 A9; pre-push for rule V-28).
#
#   06-SupportApps/OrganizingKit/scripts/setup-hooks.sh [repo]      (in another repository: veyral-kit/scripts/setup-hooks.sh)
#
# Where it goes: the folder `git config core.hooksPath` names (the company repository's .githooks/, where the
# post-merge and post-rewrite handoff hooks live), else .githooks/ when the repository has one and no hook is
# active in .git/hooks (core.hooksPath is then set to it), else .git/hooks/. It adds pre-commit and pre-push and nothing
# else: every other hook is left as it is. A pre-commit or pre-push that is not the kit's is never replaced; the script
# installs the other, then stops and says how to call the kit's from the repository's own.
# Running it twice changes nothing.
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "${1:-.}" && git rev-parse --show-toplevel)"

hooks="$(git -C "$REPO" config --get core.hooksPath || true)"
if [ -z "$hooks" ]; then
  gitdir_hooks="$(cd "$REPO" && git rev-parse --path-format=absolute --git-path hooks)"
  active="$(find "$gitdir_hooks" -maxdepth 1 -type f ! -name '*.sample' 2>/dev/null | head -1)"
  if [ -d "$REPO/.githooks" ] && [ -z "$active" ]; then   # never hide hooks already active in .git/hooks
    hooks=".githooks"
    git -C "$REPO" config core.hooksPath .githooks
    echo "setup-hooks: core.hooksPath set to .githooks"
  else
    hooks="$gitdir_hooks"
  fi
fi
case "$hooks" in /*) dir="$hooks" ;; *) dir="$REPO/$hooks" ;; esac
mkdir -p "$dir"
own=0
for name in pre-commit pre-push; do
  SRC="$KIT/hooks/$name"
  [ -f "$SRC" ] || { echo "setup-hooks: the kit's hooks/$name is missing"; exit 1; }
  dest="$dir/$name"
  if [ -f "$dest" ] && ! grep -q "veyral-kit $name" "$dest"; then
    echo "setup-hooks: $dest is this repository's own $name; left as it is."
    echo "  Add this line to it to run the kit's check too:  \"\$(git rev-parse --show-toplevel)/${KIT#"$REPO"/}/hooks/$name\" || exit 1"
    own=1
    continue
  fi
  if [ "$SRC" != "$dest" ] && ! cmp -s "$SRC" "$dest" 2>/dev/null; then
    cp "$SRC" "$dest"
    echo "setup-hooks: installed $dest"
  else
    echo "setup-hooks: $dest is already the kit's"
  fi
  chmod +x "$dest"
done
for h in "$dir"/*; do
  b="$(basename "$h")"
  [ -f "$h" ] && [ "$b" != pre-commit ] && [ "$b" != pre-push ] && [ "${h##*.}" != sample ] && [ "${h##*.}" != md ] && echo "  kept $b"
done
exit "$own"
