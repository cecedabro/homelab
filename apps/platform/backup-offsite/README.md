# backup-offsite

## Purpose and URL
Nightly encrypted rclone copy of the NAS backups (`longhorn-backups`, `k3s-backups`) to Backblaze B2. No URL.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `cronjob.yaml`, `externalsecret.yaml`.

## Namespace and node pinning
`kube-system`; pinned to `k3s-cp-01` (reads the NAS directly).

## Storage and backup group
No volume of its own; reads `/mnt/media-storage` on cp-01. Media is not copied off-site.

## Secrets (OpenBao paths)
OpenBao `backup/b2` (B2 key, bucket, rclone crypt password) via `externalsecret.yaml`.

## Network policy
Namespace `kube-system` has none.

## How to restart
Run now: `kubectl -n kube-system create job --from=cronjob/offsite-backup offsite-backup-manual`.

## Dependencies
NAS exports on cp-01, OpenBao, ntfy for the success note.

## Known gotchas and incidents
B2 storage cap (`403 storage_cap_exceeded`), `--max-delete` limit (change log 2026-10-27). Alerts `BackupJobFailed`, `OffsiteBackupStale`. Restore: [runbook](../../../docs/runbooks/backups-and-restores.md). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n kube-system get jobs` shows a recent success; ntfy says "B2 backup ok".
