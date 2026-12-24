# Loki's log volume was deleted when Loki was scaled to 0

- **Date noticed:** 2026-12-24, 10:35
- **Status:** Fixed
- **Affected:** Loki (central logs) only
- **Noticed by:** Claude, during planned maintenance: 40 Longhorn volumes where there had been 41

## Symptom
After scaling all apps with a volume to 0, `storage-loki-0` and its Longhorn volume `pvc-e8136aaa-…` were gone.

## Impact
The logs between the nightly backup (2026-12-24 03:04) and about 10:38 are lost. Older logs were restored. No app data was touched.

## Investigation
- Longhorn event: `Deleting volume pvc-e8136aaa-…`, right after it was detached.
- `kubectl get sts -A` with the PVC retention policy: only `monitoring/loki` had `whenScaled: Delete`. All other StatefulSets have `Retain`.

## Cause
The Loki chart (7.7.0) sets `persistentVolumeClaimRetentionPolicy` to `Delete` for the single binary by default. Scaling to 0 then
deletes the PVC, and the storage class `longhorn` (reclaim policy `Delete`) deletes the volume. Claude did not check this before scaling down.

## Fix
- Volume restored under the same name from backup `backup-414eaa788994412a`, PV and PVC made by hand, Loki started on it.
- `whenScaled` and `whenDeleted` are now `Retain` in `apps/monitoring/prometheus/loki-values.yaml` (`3c993d7`).

## Verification
Log queries return lines from 30, 12 and 8 hours ago and from now; the StatefulSet shows `Retain` twice; the volume is healthy with 3 copies.

## Next time (quick check + fix)
Before scaling any StatefulSet to 0:
```bash
kubectl get sts -A -o custom-columns='NS:.metadata.namespace,N:.metadata.name,SCALED:.spec.persistentVolumeClaimRetentionPolicy.whenScaled,DEL:.spec.persistentVolumeClaimRetentionPolicy.whenDeleted'
```
`Delete` under SCALED means the data goes away. If it happened: restore the newest Longhorn backup under the same volume name, then make
the PV and PVC again **before** starting the app.

## Prevention / follow-ups
- Retention set to `Retain`: done.
- Check added to the maintenance runbook (drain-and-maintain-a-node): done.

## Recurrences
