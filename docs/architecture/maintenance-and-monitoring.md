# Self-maintenance and monitoring

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Self-maintenance (scheduled)

| When | Job | What |
|---|---|---|
| daily 01:30 | `kube-system/k3s-datastore-backup` | encrypted SQLite + token backup to the NAS |
| daily 02:00 | Longhorn `daily-backup` | backup of all volumes except Prometheus to the NAS |
| Sunday 03:00 | Longhorn `weekly-trim` | fstrim all volumes (keeps replicas from growing) |
| daily 04:00 | `kube-system/descheduler` | rebalances pods across worker-01/worker-02 |
| daily 05:00 | `kube-system/offsite-backup` | rclone sync (encrypted) of the NAS backups to Backblaze B2 |
| nightly | `unattended-upgrades` (on each node) | Ubuntu security updates; no automatic reboots |
| Monday 06:00 | `minecraft/minecraft-restart` | weekly restart of the Minecraft servers |

## Monitoring and alerting

Prometheus scrapes nodes, kube-state-metrics and Longhorn. Alert rules (in
`apps/monitoring/prometheus/values.yaml`): NodeDown, NodeDiskAlmostFull, NodeMemoryPressure,
NodeLinkNotGigabit, PodCrashLooping, PodNotReady, OpenBaoSealed, PersistentVolumeAlmostFull,
LonghornVolumeDegraded, LonghornNodeDown. They show at
https://alertmanager.home.cedricschippers.dev and are **pushed to the ntfy app** (public ntfy.sh, random
topic in Secret `monitoring/alertmanager-ntfy`; `critical` alerts arrive as urgent).
