# Ruilingen: the hourly database dumps are not in the nightly backup

- **Date noticed:** 2026-12-24
- **Status:** Fixed (setting changed 2026-12-24, first nightly backup seen 2026-12-25)
- **Affected:** the volume `ruilingen/ruilingen-db-dumps`
- **Noticed by:** Claude, while comparing the docs with the cluster

## Symptom
Longhorn has no backup of `ruilingen-db-dumps` since it was made on 2026-12-20. `apps/ruilingen/prod/db-backup.yaml` says it is
in the nightly backup and the B2 copy.

## Impact
No data lost. The hourly dumps work, and the database volume itself (`data-ruilingen-db-0`) is backed up every night. But the dumps
exist only inside the cluster: if the cluster is lost, the newest copy of the data is the nightly one, not the last hour.

## Investigation
- The volume is in the `default` backup group, like the volumes that do have backups.
- Its state is `detached`: it is only attached for the moments the dump job runs, at 7 minutes past the hour.
- Longhorn's setting `allow-recurring-job-while-volume-detached` is `false`.
- `media/media-shared` is also in the group, also detached, and also has no backup.
- The alerts stay quiet: `RuilingenDbDumpStale` watches the dump job, `BackupStale` watches the backup job as a whole.

## Cause
Most likely: the 02:00 backup job skips volumes that are detached at that moment. This follows from the setting and from which
volumes have no backup; the backup job's own log was not checked.

## Fix
`allowRecurringJobWhileVolumeDetached: true` in `apps/platform/longhorn/values.yaml` (2026-12-24, Cédric agreed). Longhorn now attaches such
volumes itself for the backup. It applies to every detached volume in the group, so also to `ruilingen-data` (and `media-shared`, which was deleted later that day).
Checked first with `helm template`: only the settings ConfigMap changes, so no Longhorn pod restarts (that matters, see
[the tainted nodes](2026-12-24-longhorn-pods-on-tainted-nodes.md)).

Not chosen: letting the dump job also write a copy to the NAS.

## Verification
Checked on 2026-12-25 at 08:12 UTC:
- `ruilingen-db-dumps`: `lastBackupAt` 2026-12-25T02:00:57Z, backup `Completed` (283 MB), while the volume was detached.
- `ruilingen-data` (also detached): 02:01:19Z, `Completed`. `data-ruilingen-db-0`: 02:02:44Z, `Completed`.
- No volume in the `default` group is without a backup from this night.
- The dump job kept working: all 16 runs that Prometheus saw in the last 14 hours succeeded, also the one of 02:07 UTC, right
  after the backup.
- The off-site copy to B2 finished at 05:44 UTC. Not tested: restoring the dumps from this backup.

## Next time (quick check + fix)
```bash
kubectl -n longhorn-system get volumes.longhorn.io -o custom-columns='PVC:.status.kubernetesStatus.pvcName,STATE:.status.state,LAST:.status.lastBackupAt'
```
No date under LAST means no backup. The intended exceptions are in [storage.md](../architecture/storage.md).

## Prevention / follow-ups
- Alert on a volume in the backup group without a recent backup: proposed.
- Volumes used only by a CronJob need this check when they are made: noted in the add-a-new-app runbook (done).

## Recurrences
