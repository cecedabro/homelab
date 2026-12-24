# Alert "Prometheus volume is predicted to fill" while it is not filling

- **Date noticed:** 2026-12-24, about 11:55
- **Status:** Fixed (false alarm)
- **Affected:** nobody; only the alert `PrometheusDiskFilling`
- **Noticed by:** Cédric (alerts on the phone)

## Symptom
`PrometheusDiskFilling` fired twice (for worker-03 and worker-04) after the maintenance of that morning.

## Impact
None. No data lost, the volume was 67% full.

## Investigation
- `df` in the pod: 6.5 of 9.7 GiB used.
- Use over nine days: always between 62% and 67%, no upward trend.
- Limits: `retentionSize: 8GB` and 15 days, so old data is dropped before the volume is full.
- The old rule was also true at several moments on 20, 22 and 23 December.

## Cause
The rule drew a line through only 6 hours. Prometheus writes blocks and merges them later, so usage climbs for hours and then drops; the
line through a climb points to "full". The node updates made it worse: the pod moved between nodes, which gave several short series.

## Fix
The rule now looks at a full day, joins the series of all nodes, and only fires below 25% free (`apps/monitoring/prometheus/values.yaml`).

## Verification
The new expression gives no result over the past nine days; the alert is gone after the reload.

## Next time (quick check + fix)
`kubectl -n monitoring exec deploy/prometheus-server -c prometheus-server -- df -h /data`. Above about 85%: lower `retentionSize`.

## Prevention / follow-ups
- Better rule: done.
- `PersistentVolumeAlmostFull` (under 15% free) still guards every volume, this one too.

## Recurrences
