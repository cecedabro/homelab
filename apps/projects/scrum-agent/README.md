# scrum-agent

## Purpose and URL
School team Scrum bot (repo `cecedabro/scrum-agent`): app, worker, 10-minute tick CronJob, Postgres.

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder with `app.yaml`, `worker.yaml`, `tick.yaml`, `postgres.yaml`, `externalsecret.yaml`, `networkpolicy.yaml`. Image via Flux image automation.

## Namespace and node pinning
`scrum-agent` (restricted Pod Security).

## Storage and backup group
Postgres on Longhorn.

## Secrets (OpenBao paths)
OpenBao via `externalsecret.yaml`; extra tokens by hand (not in git).

## Network policy
`networkpolicy.yaml` in this folder.

## How to restart
`kubectl -n scrum-agent delete pod -l app=scrum-agent` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
GitHub, ghcr.io.

## Known gotchas and incidents
Image v1.0.0 mix-up recorded in the change log (2026-11-15). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n scrum-agent get pods,cronjob`.
