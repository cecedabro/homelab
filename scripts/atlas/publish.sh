#!/usr/bin/env bash
# Puts atlas/index.html on https://atlas.home.cedricschippers.dev (ConfigMap atlas-page, not in git). Only inside the cluster.
set -euo pipefail
page="$(cd "$(dirname "$0")/../.." && pwd)/atlas/index.html"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
gzip -9nc "$page" > "$tmp/index.html.gz"
kubectl create configmap atlas-page -n atlas --from-file="$tmp/index.html.gz" --dry-run=client -o yaml \
  | kubectl apply --server-side --force-conflicts --field-manager=atlas-publish -f -
echo "Live in about a minute: https://atlas.home.cedricschippers.dev"
