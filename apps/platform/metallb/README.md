# metallb

## Purpose and URL
LoadBalancer IPs 192.168.50.100-200 (L2).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Pool in `address-pool.yaml`.

## Namespace and node pinning
`metallb-system`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
`kubectl -n metallb-system rollout restart deploy/metallb-controller` (Helm release managed by Flux)

## Dependencies
k3s ServiceLB is disabled on purpose.

## Known gotchas and incidents
Changing the pool affects every service IP. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl get svc -A | grep LoadBalancer` shows IPs.
