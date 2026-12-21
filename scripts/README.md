# scripts/

| Script | What |
|---|---|
| `check.sh` | the one check, locally and in GitHub Actions (`.github/workflows/check.yml`): renders `kubectl kustomize apps/` and `clusters/homelab`, kubeconform, `check_repo.py`, index freshness, shellcheck |
| `check_repo.py` | READMEs per app, manifests not listed for Flux (allowlist `unlisted-manifests.txt`), YAML, incident index, hard-rule block equal in AGENTS.md and CLAUDE.md, change-row format, markdown links |
| `changes-index.sh` | rebuilds `docs/changes/INDEX.md` and `docs/TIMELINE.md`; `--check` fails when stale |
| `health-check.sh` | read-only cluster summary (nodes, Flux, pods, Longhorn, ExternalSecrets, OpenBao) |
| `drain.sh` | drain/uncordon one node after confirmation (the owner's yes is needed first) |

Restore drills are described in `docs/runbooks/restore-a-postgres-dump.md` (no script: they need a human at the keyboard).
