# Storage

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Storage

Who sees what of the NAS: the arr apps and qBittorrent need the whole share (downloads + library on one
filesystem for hardlinks); Jellyfin only gets `movies` and `tv`, because it is the one app on the
internet; the backup jobs read `longhorn-backups` and `k3s-backups` on cp-01 directly.

| Storage | What lives there | Protection |
|---|---|---|
| **Longhorn** (`longhorn` StorageClass) | app config volumes, databases, OpenBao, Prometheus | 3 replicas across the Longhorn nodes; nightly backup to the NAS (7 kept); weekly fstrim |
| **NAS / NFS** `192.168.50.10:/mnt/media-storage` | media (`movies`, `tv`, `books`, `downloads`), Longhorn backups, k3s datastore backups | ext4 on an **LVM linear volume over 4× 1 TB** (spanned, no redundancy: one dead drive breaks the filesystem). Backups are copied off-site to B2 every night; media is not |
| `local-path` | Alertmanager, Portainer (node-bound, on worker-01) | none |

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
