# system-upgrade

## Purpose and URL
system-upgrade-controller and k3s upgrade Plans (opt-in per node label `homelab/k3s-upgrade=allowed`).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `kustomization.yaml` in this folder: `crd.yaml`, controller, `plans.yaml`.

## Namespace and node pinning
`system-upgrade`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
n/a

## Dependencies
Renovate bumps the plan version.

## Known gotchas and incidents
Draining and rebooting nodes needs the owner's yes: [runbook](../../../docs/runbooks/upgrade-k3s-and-os.md). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n system-upgrade get plans,jobs`.
