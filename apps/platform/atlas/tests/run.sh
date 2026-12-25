#!/usr/bin/env bash
# Runs the tests in the same image as the cluster uses.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
image="$(grep -oE 'ghcr.io/cecedabro/local-ai-agent-chat:[^ ]+' "$here/atlas.yaml" | head -1)"
docker run --rm --platform linux/amd64 --network none -v "$here/app:/app:ro" -v "$here/tests:/tests:ro" --entrypoint python "$image" -W ignore /tests/test_door.py
