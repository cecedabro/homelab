#!/usr/bin/env bash
# Rebuilds the atlas: reads the live cluster (read-only), then writes atlas/index.html (git-ignored).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
raw="$(mktemp -d)"
trap 'rm -rf "$raw"' EXIT
"$here/collect.sh" "$raw"
# machine facts come over SSH and need Bitwarden unlocked. They rarely change, so the last good ones are kept and dated
keep="$here/../../atlas/machines"; mkdir -p "$keep"; : > "$raw/host-dates.tsv"
while read -r n _; do
  if [ -s "$raw/host-$n.txt" ]; then cp "$raw/host-$n.txt" "$keep/"
  elif [ -s "$keep/host-$n.txt" ]; then cp -p "$keep/host-$n.txt" "$raw/"; printf '%s\t%s\n' "$n" "$(date -r "$keep/host-$n.txt" +%Y-%m-%d)" >> "$raw/host-dates.tsv"
  else echo "No machine facts for $n yet. Unlock Bitwarden (it holds the SSH key) and run this again. The old page is unchanged." >&2; exit 1; fi
done < "$raw/node-ips.txt"
python3 "$here/build.py" "$raw" "$here/../../atlas/index.html"
"$here/publish.sh"
