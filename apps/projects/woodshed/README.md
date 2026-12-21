# woodshed

## Purpose and URL
Guitar practice app, https://guitar.home.cedricschippers.dev (repo `cecedabro/woodshed`).

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `ingress.yaml`, `postgres.yaml`, `networkpolicy.yaml`. Image via Flux image automation.

## Namespace and node pinning
`woodshed` (restricted Pod Security).

## Storage and backup group
Media PVC 20 Gi and Postgres 5 Gi on Longhorn.

## Secrets (OpenBao paths)
Via the folder's manifests; check `app.yaml`.

## Network policy
`networkpolicy.yaml` here (own node list).

## How to restart
`kubectl -n woodshed delete pod -l app=woodshed` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
GitHub image.

## Known gotchas and incidents
Own repo; other session owns code. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
UI loads.
