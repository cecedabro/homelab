#!/usr/bin/env bash
# Read-only cluster health summary. Changes nothing.
set -uo pipefail
echo "== nodes";            kubectl get nodes -o wide
echo "== flux";             kubectl -n flux-system get kustomization,helmrelease
echo "== pods not running"; kubectl get pods -A --no-headers | grep -vE 'Running|Completed' || echo "none"
echo "== longhorn volumes not healthy"; kubectl -n longhorn-system get volumes.longhorn.io --no-headers 2>/dev/null | grep -v healthy || echo "none"
echo "== externalsecrets not synced"; kubectl get externalsecret -A --no-headers | grep -v SecretSynced || echo "none"
echo "== recent failed jobs"; kubectl get jobs -A --no-headers | awk '$3 ~ /^0\// {print}' | head -10
echo "== openbao"; kubectl -n openbao exec openbao-0 -- bao status 2>/dev/null | grep -E 'Sealed|Initialized' || echo "could not read status"
