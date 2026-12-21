# longhorn

## Purpose and URL
Longhorn recurring jobs (daily backup 02:00, weekly trim) and the Helm values; the chart values are `values.yaml` here (the old `infrastructure/longhorn/values.yaml` was an empty file, now in `docs/archive/legacy-cluster/`).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Recurring jobs: `recurring-backup.yaml`, `recurring-trim.yaml`.

## Namespace and node pinning
`longhorn-system`.

## Storage and backup group
3 replicas, backups to `nfs://192.168.50.10:/mnt/media-storage/longhorn-backups`.

## Secrets (OpenBao paths)
Basic-auth login for the UI via OpenBao `monitoring/dashboard-login`.

## Network policy
None.

## How to restart
Do not restart Longhorn components without the owner.

## Dependencies
open-iscsi on nodes, NAS.

## Known gotchas and incidents
Deleting volumes or backups needs the owner's yes. Repeated pod deletes disturb attach/detach. multipath must blacklist `sd*` on every node. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Longhorn UI: volumes healthy, last backup recent.
