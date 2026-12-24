# weatherstation

## Purpose and URL
Garden/weather app, https://weatherstation.home.cedricschippers.dev (repo `cecedabro/weatherstation`).

## Owner area
agents (weatherstation peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `ingress.yaml`, `postgres.yaml`, `networkpolicy.yaml`. Image via Flux image automation.

## Namespace and node pinning
`weatherstation` (restricted Pod Security). Not on `k3s-gpu-01`.

## Storage and backup group
Photos 1 Gi (`weatherstation-media`) and Postgres 5 Gi on Longhorn, both in the nightly backup.

## Secrets (OpenBao paths)
None. Secrets `weatherstation-app` and `weatherstation-db` are made by hand, not in git or OpenBao.

## Network policy
`networkpolicy.yaml` in this folder. Its node list lacks worker-03 and worker-04 ([open-followups](../../../docs/open-followups.md)).

## How to restart
`kubectl -n weatherstation delete pod -l app.kubernetes.io/name=weatherstation` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Its own Postgres. No public name yet: adding one is up to the owner.

## Known gotchas and incidents
Package on ghcr.io must be public. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
UI loads.
