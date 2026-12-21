# descheduler

## Purpose and URL
Nightly (04:00) rebalance of pods across the worker nodes.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here.

## Namespace and node pinning
`kube-system`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
`kubectl -n kube-system rollout restart deploy/descheduler` (Helm release managed by Flux)

## Dependencies
None.

## Known gotchas and incidents
System namespaces and openbao are excluded on purpose. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n kube-system get cronjob descheduler`.
