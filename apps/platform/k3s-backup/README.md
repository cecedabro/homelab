# k3s-backup

## Purpose and URL
Nightly encrypted backup of the k3s SQLite datastore to the NAS.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `cronjob.yaml`, `externalsecret.yaml`.

## Namespace and node pinning
`kube-system`; pinned to `k3s-cp-01`.

## Storage and backup group
Writes `/mnt/media-storage/k3s-backups` (14 kept).

## Secrets (OpenBao paths)
OpenBao `kube-system/k3s-backup` (passphrase).

## Network policy
None.

## How to restart
`kubectl -n kube-system create job --from=cronjob/k3s-datastore-backup k3s-backup-manual`.

## Dependencies
NAS.

## Known gotchas and incidents
Keep the passphrase in the password manager too. Restore: [runbook](../../../docs/runbooks/backups-and-restores.md). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n kube-system get jobs`.
