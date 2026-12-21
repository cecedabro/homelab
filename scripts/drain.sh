#!/usr/bin/env bash
# Drain one node for maintenance. Draining a node needs the owner's yes (see AGENTS.md): this script asks again.
# Usage: scripts/drain.sh <node>      afterwards: scripts/drain.sh <node> --uncordon
set -euo pipefail
node=${1:?usage: scripts/drain.sh <node> [--uncordon]}
if [ "${2:-}" = "--uncordon" ]; then kubectl uncordon "$node"; exit 0; fi
kubectl get node "$node" >/dev/null
read -r -p "Drain $node now? The owner must have said yes. Type the node name to continue: " ans
[ "$ans" = "$node" ] || { echo "aborted"; exit 1; }
kubectl drain "$node" --ignore-daemonsets --delete-emptydir-data --timeout=5m
echo "Drained. Do the maintenance, then: scripts/drain.sh $node --uncordon"
