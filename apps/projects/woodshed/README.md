# woodshed

## Purpose and URL
Guitar practice app, https://guitar.home.cedricschippers.dev (repo `cecedabro/woodshed`).

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `ingress.yaml`, `postgres.yaml`, `networkpolicy.yaml`, `externalsecret-music.yaml`. Image via Flux image automation.

## Namespace and node pinning
`woodshed` (restricted Pod Security). Not on `k3s-gpu-01`.

## Storage and backup group
Media 20 Gi and Postgres 5 Gi on Longhorn, both in the nightly backup.

## Secrets (OpenBao paths)
`woodshed/music` -> `woodshed-music` (Navidrome login, Lidarr key; optional). `woodshed-app` and `woodshed-db` are made by hand, not in git or OpenBao.

## Network policy
`networkpolicy.yaml` in this folder. Its node list lacks worker-03 and worker-04 ([open-followups](../../../docs/open-followups.md)).

## How to restart
`kubectl -n woodshed delete pod -l app.kubernetes.io/name=woodshed` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Lidarr and Navidrome for the music link (`apps/platform/network-policies/navidrome.yaml` lets it in).

## Known gotchas and incidents
Own repo; other session owns code. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
UI loads.
