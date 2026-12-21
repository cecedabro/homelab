# Restore a Postgres dump into a scratch database (restore drill)

**When to use:** to prove a dump works, or to inspect old data. Restoring on the live database needs the owner's yes; a scratch database does not.

**Prerequisites:** the database pod and its dump PVC (Ruilingen: `ruilingen-db` StatefulSet, PVC `ruilingen-db-dumps` with `/dumps/hourly` and `/dumps/daily`, CronJob `ruilingen-db-dump`, see `apps/ruilingen/prod/db-backup.yaml`). Ruilingen is protected: ask the owner before touching anything there; for other databases use their own README.

## Steps
1. Pick a dump: list `/dumps/hourly` and `/dumps/daily` from a pod that mounts the PVC.
2. Create a scratch database: `createdb scratch_restore` using the credentials of the app Secret (never print them).
3. Restore: `pg_restore --no-owner -d scratch_restore /dumps/hourly/<file>`.
4. Compare row counts of the main tables with the source.
5. Drop the scratch database when done.

## Verify
Counts match; `pg_restore --list <file>` runs without error.

## Undo
`dropdb scratch_restore`. The live database is never touched.

## Related
[backups-and-restores.md](backups-and-restores.md), the 2026-12-20 rehearsal row in [../changes/INDEX.md](../changes/INDEX.md)
