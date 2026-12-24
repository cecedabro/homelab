#!/usr/bin/env bash
# Rebuilds the atlas: reads the live cluster (read-only), then writes atlas/index.html (git-ignored).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
raw="$(mktemp -d)"
trap 'rm -rf "$raw"' EXIT
"$here/collect.sh" "$raw"
if ! ls "$raw"/host-*.txt >/dev/null 2>&1 || [ -n "$(find "$raw" -name 'host-*.txt' -size 0)" ]; then
  echo "The nodes did not answer over SSH. Unlock Bitwarden (it holds the SSH key) and run this again. The old page is unchanged." >&2
  exit 1
fi
python3 "$here/build.py" "$raw" "$here/../../atlas/index.html"
echo "Open it with: open atlas/index.html"
