# descheduler

## Purpose and URL
Nightly (04:00) rebalance of pods across the workers. Why: Kubernetes never moves a running pod by itself, so after a reboot or a new node the load stays uneven.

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
Nothing to restart: it is a CronJob. Run now: `kubectl -n kube-system create job --from=cronjob/descheduler descheduler-manual`

## Dependencies
None.

## Known gotchas and incidents
Excluded on purpose: `kube-system`, `longhorn-system`, `metallb-system`, `openbao` (a restart means unsealing by hand) and `ruilingen`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n kube-system get cronjob descheduler`.
