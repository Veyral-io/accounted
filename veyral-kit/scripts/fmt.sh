#!/usr/bin/env bash
# fmt.sh — format Markdown the Veyral way (VEY-020): tables aligned into columns, lists and spacing made
# consistent, line breaks kept as written, code blocks and headers left alone. The settings are 06-SupportApps/OrganizingKit/prettier.json.
#
#   06-SupportApps/OrganizingKit/scripts/fmt.sh                    format plans/, 03-Documents_&_Assets/ and 06-SupportApps/OrganizingKit/ here
#   06-SupportApps/OrganizingKit/scripts/fmt.sh path/to/file.md    format the files or folders named
#   06-SupportApps/OrganizingKit/scripts/fmt.sh --check [paths]    list what would change, change nothing (exit 1 if anything would)
#
# Needs Node (npx fetches Prettier 3 the first time). Records are never formatted: meeting transcripts,
# handoffs and Rey's verbatim price draft stay as written.
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$(git rev-parse --show-toplevel)"
MODE=(--write)
if [ "${1:-}" = "--check" ]; then MODE=(--list-different); shift; fi
[ $# -gt 0 ] || set -- plans 03-Documents_\&_Assets 06-SupportApps/OrganizingKit
mapfile -t files < <(find "$@" -name '*.md' -not -path '*/node_modules/*' -not -path '*/transcripts/*' \
  -not -path '*/handoffs/*' -not -name 'veyral-packages-prices-terms.md' | sort)
[ ${#files[@]} -gt 0 ] || { echo "fmt: no Markdown files in $*"; exit 0; }
if [ "${MODE[0]}" = "--list-different" ]; then
  if npx --yes prettier@3 --config "$KIT/prettier.json" --list-different "${files[@]}"; then echo "fmt: ${#files[@]} file(s) already formatted"; else exit 1; fi
else
  npx --yes prettier@3 --config "$KIT/prettier.json" --log-level warn --write "${files[@]}"
  echo "fmt: ${#files[@]} file(s) formatted"
fi
