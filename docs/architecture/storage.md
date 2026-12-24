# Storage

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Storage

| Storage | What lives there | Why | Protection |
|---|---|---|---|
| **Longhorn** (`longhorn` StorageClass) | app settings, databases, OpenBao, metrics, logs | an app can move to another node and find its data there | 3 replicas over all six nodes; nightly backup to the NAS (7 kept); weekly fstrim |
| **NAS / NFS** `192.168.50.10:/mnt/media-storage` | media, Longhorn backups, k3s datastore backups | large files; several apps need the same folder | ext4 on an **LVM linear volume over 4× 1 TB** (no redundancy: one dead drive breaks the filesystem). Backups go off-site to B2 every night; **media is not backed up** |
| `local-path` | Alertmanager (2 Gi), Portainer (10 Gi), both on worker-01 | left from their first install | none |

Two StorageClasses are marked as default (`local-path` and `longhorn`), so always name `storageClassName: longhorn` in a PVC.

Who sees what of the NAS: the arr apps and qBittorrent need the whole share (downloads + library on one
filesystem for hardlinks); Jellyfin only gets `movies` and `tv`, because it is on the
internet; Navidrome only gets `music`, read-only; Nextcloud mounts the whole share; the backup jobs read the folders on cp-01 directly.

NAS layout:
```
/mnt/media-storage
├── movies/      Radarr root folder  → Jellyfin "Movies" library
├── tv/          Sonarr root folder  → Jellyfin "Shows" library
├── books/       Readarr
├── music/       Lidarr root folder → Navidrome (read-only)
├── downloads/   qBittorrent (seeding copies; imports are hardlinked, so no double space)
├── longhorn-backups/   Longhorn backup target (exported to the pod network 10.42.0.0/16)
└── k3s-backups/        encrypted k3s datastore backups (root only)
```
Exports (`/etc/exports` on cp-01): the whole share to the LAN and Tailscale, plus
`longhorn-backups` to the pod network (Longhorn mounts it from inside its pods).

## What is in the nightly backup, and what is not (checked 2026-12-24)

A volume is backed up when it is in Longhorn's `default` group **and attached at 02:00**. New volumes join that group by
themselves, unless their PVC carries other `recurring-job` labels.

| Not backed up | Why |
|---|---|
| `ai-agent/home-devbox-0` | on purpose: the work is in git |
| all volumes in `assistant` | on purpose: keys, clones of git repos, a downloaded model, chats |
| `ruilingen-test` database | on purpose: throwaway data |
| `ruilingen/ruilingen-db-dumps` | **not on purpose**: only attached for moments, so the job skips it. The database volume itself *is* backed up. [Incident](../incidents/2026-12-24-ruilingen-dumps-not-in-nightly-backup.md) |
| `media/media-shared` (100 Gi) | never attached; no pod uses it |
| Alertmanager, Portainer | on `local-path` |

`monitoring/prometheus-server` is the other way around: it was meant to be left out (large, changes all the time, little
value), but its volume is in both groups and is backed up every night. See [open-followups.md](../open-followups.md).

Restoring: [runbook](../runbooks/backups-and-restores.md). Why three replicas: [decision](../decisions/0002-longhorn-three-replicas.md).
