#!/usr/bin/env bash
# Copy KaTeX CSS + fonts into apps/api/exports/static/katex for WeasyPrint PDF.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/apps/api/exports/static/katex"
SRC=""

if [[ -f "$ROOT/scripts/katex-assets/node_modules/katex/dist/katex.min.css" ]]; then
  SRC="$ROOT/scripts/katex-assets/node_modules/katex/dist"
elif [[ -f "$ROOT/apps/web/node_modules/katex/dist/katex.min.css" ]]; then
  SRC="$ROOT/apps/web/node_modules/katex/dist"
else
  echo "katex not installed. Run: (cd scripts/katex-assets && npm install) or npm install in apps/web" >&2
  exit 1
fi

mkdir -p "$DEST"
cp "$SRC/katex.min.css" "$DEST/"
rm -rf "$DEST/fonts"
cp -R "$SRC/fonts" "$DEST/fonts"
echo "Synced KaTeX assets to $DEST"
