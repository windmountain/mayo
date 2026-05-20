#!/bin/bash
set -euo pipefail

if ! command -v dot &>/dev/null; then
  echo "dot not found. Install with: brew install graphviz" >&2
  exit 1
fi

find . -path './.git' -prune -o -name '*.dot' -print | while read -r f; do
  out="${f%.dot}.png"
  dot -Tpng "$f" -o "$out"
  echo "$out" >&2
done
