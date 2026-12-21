# searxng

## Purpose and URL
Meta search engine used by dewdrop.

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `searxng.yaml`, `namespace.yaml`.

## Namespace and node pinning
`searxng`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
Own node list, not updated for worker-03/04 yet.

## How to restart
`kubectl -n searxng delete pod -l app=searxng` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
dewdrop.

## Known gotchas and incidents
Image pinned by tag. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n searxng get pods`.
