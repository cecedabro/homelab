# portainer

## Purpose and URL
Container UI, https://portainer.home.cedricschippers.dev.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here.

## Namespace and node pinning
`portainer`; `local-path` storage on worker-01.

## Storage and backup group
`local-path` (node-bound, no backup).

## Secrets (OpenBao paths)
Admin password set in the UI (not in git).

## Network policy
`apps/platform/network-policies/portainer.yaml`.

## How to restart
`kubectl -n portainer rollout restart deploy/portainer` (Helm release managed by Flux)

## Dependencies
None.

## Known gotchas and incidents
Has cluster-admin: guard its password. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Login page loads.
