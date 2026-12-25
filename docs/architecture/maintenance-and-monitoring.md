# Self-maintenance and monitoring

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Self-maintenance (scheduled)

Times are UTC, unless noted. The order at night matters: first make backups, then clean up, then copy them off-site.

| When | Job | What |
|---|---|---|
| daily 01:30 | `kube-system/k3s-datastore-backup` | encrypted SQLite + token backup to the NAS (14 kept) |
| daily 02:00 | Longhorn `daily-backup` | backup to the NAS of every volume in the `default` group (7 kept); exceptions in [storage.md](storage.md) |
| Sunday 03:00 | Longhorn `weekly-trim` | fstrim (keeps replicas from growing) |
| daily 04:00 | `kube-system/descheduler` | moves pods from busy to quiet workers; skips system namespaces, OpenBao and Ruilingen |
| daily 05:00 | `kube-system/offsite-backup` | encrypted copy of the NAS backups to Backblaze B2 |
| hourly at :07 | `ruilingen/ruilingen-db-dump` | `pg_dump` of the Ruilingen database (72 hourly + 14 daily kept) |
| every 5 min | `ai-agent/devbox-rollout` | starts a new devbox image, only when the agent is idle |
| daily 05:40 (Amsterdam time) | `scopeo/scopeo-cinema` | refreshes the cinema list in Scopeo |
| every 10 min (Amsterdam time) | `scrum-agent/scrum-agent-tick` | the Scrum bot's clock |
| Monday 06:00 | `minecraft/minecraft-restart` | weekly restart of the Minecraft servers |
| nightly | `unattended-upgrades` (on each node) | Ubuntu security updates; no automatic reboots |

## Monitoring

| Part | Role | Why this one |
|---|---|---|
| Prometheus | metrics; drops the oldest when it reaches 16 GB | |
| Alertmanager | sends alerts to the ntfy app; `critical` arrives as urgent | the topic name works as a password, so it is in OpenBao |
| Grafana | dashboards, all in git (`apps/monitoring/grafana/dashboards/`) | a rebuild brings them back |
| Loki + Alloy | logs of all pods, kept 14 days | logs survive a pod restart; read them in Grafana, dashboard "Logs" |
| node-exporter, kube-state-metrics | nodes and Kubernetes objects | |
| smart-exporter | disk health on every node | privileged, because it reads the disks directly (owner approved) |
| gpu-exporter | GTX 1070, through `nvidia-smi` | NVIDIA's own DCGM does not support this card's generation |
| blackbox-exporter | opens the public and internal sites, checks DNS and the internet | notices what a user would notice |
| exportarr, jellyfin-exporter | queues and health of the arr apps, Jellyfin streams | |

Pages: `grafana`, `prometheus` and `alertmanager` on `home.cedricschippers.dev` (the last two behind basic auth).

## Alerts (42 rules in `apps/monitoring/prometheus/values.yaml`)

| About | Alerts (**bold** = critical) |
|---|---|
| Nodes | **NodeDown**, NodeDiskAlmostFull, NodeMemoryPressure, NodeLinkNotGigabit, NodeCpuHot, NodeRebooted |
| Disks | **DiskSmartFailed**, **NvmeCriticalWarning**, DiskSectorsGrowing, NvmeWearHigh, DiskHot, SmartExporterDown |
| Storage | **LonghornNodeDown**, LonghornVolumeDegraded, PersistentVolumeAlmostFull |
| Backups | BackupJobFailed, BackupStale, OffsiteBackupStale, RuilingenDbDumpStale, LonghornVolumeNoRecentBackup |
| Pods | PodCrashLooping, PodNotReady, DaemonSetMisscheduled |
| Secrets, certificates, GitOps | **OpenBaoSealed**, ExternalSecretNotSynced, CertificateExpiringSoon, CertificateNotReady, SiteCertificateExpiring, FluxObjectNotReady, FluxSuspendedTooLong |
| Sites and network | **PublicSiteDown**, **ClusterDnsFailing**, InternalSiteDown, InternetDown, VpnGatewayDown |
| Media | **QbittorrentVpnDown**, ArrAppUnreachable, ArrHealthWarningsHigh |
| Monitoring itself | Watchdog, TargetDown, PrometheusDiskFilling, AlertmanagerNotifyFailing |

**Gaps:** nothing outside the house notices when the whole cluster or the internet is down. `Watchdog` always fires for that
purpose, but is not connected to an outside service yet. History and open points:
[monitoring-plan.md](../monitoring-plan.md).
