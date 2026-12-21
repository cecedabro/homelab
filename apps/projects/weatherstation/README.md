# weatherstation

## Purpose and URL
Garden/weather app, https://weatherstation.home.cedricschippers.dev (repo `cecedabro/weatherstation`).

## Owner area
agents (weatherstation peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `ingress.yaml`, `postgres.yaml`, `networkpolicy.yaml`. Image via Flux image automation.

## Namespace and node pinning
`weatherstation` (restricted Pod Security).

## Storage and backup group
Media PVC 5 Gi and Postgres 1 Gi on Longhorn.

## Secrets (OpenBao paths)
Via Secrets in the folder's manifests/OpenBao; check `app.yaml`.

## Network policy
`networkpolicy.yaml` here (own node list).

## How to restart
`kubectl -n weatherstation delete pod -l app=weatherstation` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
GitHub image, ntfy maybe.

## Known gotchas and incidents
Package on ghcr.io must be public. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
UI loads.
