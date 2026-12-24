# Ruilingen: the hourly database dumps are not in the nightly backup

- **Date noticed:** 2026-12-24
- **Status:** Open (the fix needs the owner's yes)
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
Not done. Options:
1. Set `allow-recurring-job-while-volume-detached` to `true` (recommended). Longhorn then attaches such volumes itself for the backup. It
   applies to every detached volume in the group, so also to `media-shared` and `ruilingen-data`.
2. Let the dump job also write a copy to the NAS, which goes to B2 every night.

## Verification
After the fix, `ruilingen-db-dumps` has a `lastBackupAt` from the last night.

## Next time (quick check + fix)
```bash
kubectl -n longhorn-system get volumes.longhorn.io -o custom-columns='PVC:.status.kubernetesStatus.pvcName,STATE:.status.state,LAST:.status.lastBackupAt'
```
No date under LAST means no backup. The intended exceptions are in [storage.md](../architecture/storage.md).

## Prevention / follow-ups
- Alert on a volume in the backup group without a recent backup: proposed.
- Volumes used only by a CronJob need this check when they are made: noted in the add-a-new-app runbook (done).

## Recurrences
