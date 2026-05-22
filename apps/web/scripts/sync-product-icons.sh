#!/usr/bin/env bash
# Copy curated Lucide SVGs into public/icons/ (presentation + static assets).
set -euo pipefail
cd "$(dirname "$0")/.."
SRC=node_modules/lucide-static/icons
DST=public/icons
mkdir -p "$DST"
pairs=(
  "arrow-left:arrow-left"
  "upload:upload"
  "file-text:file-text"
  "circle-check:circle-check-big"
  "sparkles:sparkles"
  "users:users"
  "languages:languages"
  "user-round:user-round"
  "refresh-cw:refresh-cw"
  "download:download"
  "share-2:share-2"
  "library:library-big"
  "layout-grid:layout-grid"
  "git-compare:git-compare"
  "scale:scale"
  "shield-check:shield-check"
  "scan-search:scan-search"
  "hash:hash"
  "book-open:book-open"
  "replace:replace"
  "plus:plus"
  "loader:loader-circle"
  "clipboard-list:clipboard-list"
  "sigma:sigma"
  "calculator:calculator"
  "graduation-cap:graduation-cap"
)
for pair in "${pairs[@]}"; do
  out="${pair%%:*}"
  src="${pair##*:}"
  cp "$SRC/${src}.svg" "$DST/${out}.svg"
done
echo "Synced ${#pairs[@]} icons to $DST"
