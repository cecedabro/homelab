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
3 replicas over six nodes, backups to `nfs://192.168.50.10:/mnt/media-storage/longhorn-backups`. What is left out: [storage.md](../../../docs/architecture/storage.md).

## Secrets (OpenBao paths)
Basic-auth login for the UI via OpenBao `monitoring/dashboard-login`.

## Network policy
None.

## How to restart
Do not restart Longhorn components without the owner.

## Dependencies
open-iscsi on nodes, NAS.

## Known gotchas and incidents
**Do not upgrade the chart yet**: Longhorn's pods on cp-01 and gpu-01 would not come back ([incident](../../../docs/incidents/2026-12-24-longhorn-pods-on-tainted-nodes.md)). Volumes that no pod uses at 02:00 are backed up only because of `allowRecurringJobWhileVolumeDetached` ([incident](../../../docs/incidents/2026-12-24-ruilingen-dumps-not-in-nightly-backup.md)). Deleting volumes or backups needs the owner's yes. Repeated pod deletes disturb attach/detach. multipath must blacklist `sd*` on every node. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Longhorn UI: volumes healthy, last backup recent.
