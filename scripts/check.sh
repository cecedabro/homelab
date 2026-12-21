#!/usr/bin/env bash
# Local and CI check. Same script in both places. Needs: kubectl (for `kubectl kustomize`), python3 with PyYAML.
# Optional: kubeconform (schema check of the rendered manifests), shellcheck.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
rc=0
step() { printf '== %s\n' "$1"; }
fail() { echo "FAIL: $1"; rc=1; }

step "tracked junk"
git ls-files | grep -E '(^|/)\.DS_Store$|\.env$|\.pem$|\.key$' && fail "junk or key files are tracked"

step "kustomize render (apps/ and clusters/homelab)"
kubectl kustomize apps/ > "${TMPDIR:-/tmp}/apps.rendered.yaml" || fail "kubectl kustomize apps/"
kubectl kustomize clusters/homelab > "${TMPDIR:-/tmp}/clusters.rendered.yaml" || fail "kubectl kustomize clusters/homelab"

step "schema check (kubeconform)"
if command -v kubeconform >/dev/null; then
  kubeconform -ignore-missing-schemas -summary < "${TMPDIR:-/tmp}/apps.rendered.yaml" || fail "kubeconform apps/"
else echo "skipped: kubeconform not installed"; fi

step "repo rules (READMEs, unlisted manifests, YAML, incident index, rule block, change rows, links)"
python3 scripts/check_repo.py || rc=1

step "change index and timeline are current"
scripts/changes-index.sh --check || rc=1

step "shell scripts"
if command -v shellcheck >/dev/null; then shellcheck scripts/*.sh || rc=1; else echo "skipped: shellcheck not installed"; fi

[ $rc -eq 0 ] && echo "ALL CHECKS PASSED" || echo "CHECKS FAILED"
exit $rc
