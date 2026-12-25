# Backups and restores (Longhorn, k3s datastore, B2)

**When to use:** checking backups, restoring a volume, restoring the k3s datastore, or restoring from Backblaze B2. Restoring over a live volume or changing schedules needs the owner's yes; drills on scratch copies do not.

**Prerequisites:** Passphrases and B2 keys in the password manager; a scratch target (new volume or database) for drills.

## Steps

| What | Where | Check |
|---|---|---|
| Longhorn volumes (daily 02:00, 7 kept; [what is left out](../architecture/storage.md)) | NAS `longhorn-backups/` | Longhorn UI → Backup |
| Ruilingen database dumps (hourly, 72 + 14 daily kept) | volume `ruilingen-db-dumps`, only inside the cluster | [restore a dump](restore-a-postgres-dump.md) |
| k3s datastore (daily 01:30, 14 kept, encrypted) | NAS `k3s-backups/` | `kubectl -n kube-system get jobs` |

**Restore a Longhorn volume**: Longhorn UI → Backup → pick the backup → Restore (to a new
volume), then create a PV/PVC for it (or use "Create PV/PVC" in the UI) and point the app at it.

**Restore the k3s datastore** (cp-01 lost its disk): reinstall k3s on cp-01, stop it, then
```bash
openssl enc -d -aes-256-cbc -pbkdf2 -in /mnt/media-storage/k3s-backups/k3s-<ts>.tar.gz.enc | tar xz
sudo cp state.db /var/lib/rancher/k3s/server/db/state.db
sudo cp token /var/lib/rancher/k3s/server/token
sudo systemctl start k3s
```
The passphrase is the `k3s-backup-passphrase` secret: keep a copy in the password manager,
otherwise the backups can't be opened when the cluster is gone:
```bash
kubectl -n kube-system get secret k3s-backup-passphrase -o jsonpath='{.data.passphrase}' | base64 -d; echo
```

### Off-site backups (Backblaze B2)

Nightly 05:00 `kube-system/offsite-backup` copies `/mnt/media-storage/longhorn-backups` and
`/mnt/media-storage/k3s-backups` to B2, encrypted with rclone crypt (OpenBao `backup/b2`).
Alerts: `BackupJobFailed`, `OffsiteBackupStale` (no success for 2 days).
Cost: ~$7/TB/month, first 10 GB free; ~30 GB of backups is about $0.15/month. Backblaze account caps
(Caps & Alerts): storage $0.10/day (~440 GB), download $0.50/day (~50 GB), alerts by mail at 75%/100%.
Hitting the storage cap makes uploads fail with `403 storage_cap_exceeded`: raise the cap.
Old versions: the bucket has no rule that removes them (checked 2026-12-25), so every changed or deleted file stays there: 214 GB of old versions next to
34 GB of current files. A deleted backup is therefore not gone from B2. A lifecycle rule would delete them; that needs the owner's yes.
Run it now:
```bash
kubectl -n kube-system create job --from=cronjob/offsite-backup offsite-backup-manual
```
**Restore from B2** (NAS lost): on any machine with rclone, set up the same two remotes from the
values in Bitwarden (B2 key ID + application key, bucket, crypt password), then
```bash
export RCLONE_CONFIG_B2_TYPE=b2 RCLONE_CONFIG_B2_ACCOUNT=<keyID> RCLONE_CONFIG_B2_KEY=<appKey>
export RCLONE_CONFIG_OFFSITE_TYPE=crypt RCLONE_CONFIG_OFFSITE_REMOTE=b2:<bucket>/homelab
export RCLONE_CONFIG_OFFSITE_PASSWORD=$(rclone obscure '<crypt password>')
rclone copy offsite:longhorn-backups ./longhorn-backups    # point Longhorn's backup target here
rclone copy offsite:k3s-backups ./k3s-backups             # then see "Restore the k3s datastore"
```

## Verify

Restored volume or database opens, row counts match the source; `kubectl -n kube-system get jobs` shows recent successful backup jobs.

**Last test: 2026-12-24, passed.** Repeat about every three months.

| What | From | Result |
|---|---|---|
| Newest backup of all 30 volumes: every block present and checksum right | NAS | ok, 19 GiB in 25 min |
| Ruilingen database and Bazarr, restored with Longhorn to new volumes | NAS | ok, about a minute; `pg_amcheck` and SQLite integrity check clean |
| The same two, rebuilt without Longhorn | B2 | ok, download 41 s, one day older than the NAS (sync is at 05:00 UTC) |
| k3s datastore: decrypts, SQLite integrity ok, token present | B2 | ok |

Not tested: starting a new cluster from the k3s backup, and the other volumes in B2 (the nightly job compares their sizes only).

**Repeat it**: [`scripts/backup-check/`](../../scripts/backup-check/): `verify.py` checks all volumes on the NAS (mount `longhorn-backups` read-only
in a temporary pod); `rebuild.py` makes a disk image from the backup files of one volume, for when Longhorn is gone too. A volume's files are in
`backupstore/volumes/<first 2>/<next 2 characters of the sha512 of the volume name>/<volume name>`. For a Longhorn restore: a new Volume with
`fromBackup` set to the backup's URL. Restored copies hold real data: no network access, and delete them right after.

## Undo

Delete the scratch restore. Never restore over a live volume without the owner.

## Related

[restore-a-postgres-dump.md](restore-a-postgres-dump.md), [../architecture/storage.md](../architecture/storage.md)
