# Nextcloud wrote about 52 GB a day and wore out three SSDs

- **Date noticed:** 2027-01-02
- **Status:** Fixed (Nextcloud removed)
- **Affected:** the SSDs of the three nodes holding a copy of `nextcloud-nextcloud` (cp-01, gpu-01, worker-02; worker-01 until that day)
- **Noticed by:** Claude, while checking SSD wear for Cédric

## Symptom
The NVMe of cp-01 was 30% used after about 4,800 hours and wrote 146 GB/day (9-day average). gpu-01 and worker-01
wrote 109 GB/day each, worker-03 and worker-04 only 11 and 15. Nextcloud used 889 MB of its 5 GB volume.

## Impact
No outage. At 146 GB/day cp-01 had roughly 2 years left to its rated wear (estimate).

## Investigation
- `longhorn_volume_write_throughput` put `nextcloud-nextcloud` far above every other volume.
- First reading of about 100 GB/day for the app was wrong: cAdvisor reports the pod and the container separately and the
  sum counted both. With `container="nextcloud"`: 11-13 GB/day on 23-25 Dec, 29 on 28 Dec, 49-52 from 29 Dec.
- Access log: 930 `PROPFIND` in 10 minutes, all from the macOS client (mirall 35.0.6). Per day: 24,000-57,000 on
  23-27 Dec, 68,767 on 28 Dec, about 133,700 from 29 Dec. No PUT, DELETE, MKCOL or MOVE in 10 days.
- The database was SQLite, on the Longhorn volume.
- Test: Cédric quit the Mac client, last `PROPFIND` at 13:05:02, server left on. GB/day:

| | 1 h to 13:05 (client on) | 13:08-13:45 (client off) |
|---|---|---|
| Nextcloud container | 52.4 | 0.1 |
| cp-01 NVMe | 163.9 | 60.6 |
| gpu-01 | 122.5 | 20.1 |
| worker-02 | 113.6 | 11.6 |
| worker-04 (no copy) | 19.5 | 17.3 |
| worker-03 (no copy) | 9.3 | 8.4 |
| worker-01 (no copy any more) | 2.5 | 2.4 |

## Cause
Shown: the polling of the Mac client caused the writes, and each SSD with a copy wrote about 102-103 GB/day because
of it, twice what the container itself wrote.
Not shown: why a read request like `PROPFIND` leads to writes (probably SQLite bookkeeping), why the disks see double,
and why the polling rose on 28 Dec (probably the Mac staying awake day and night).

## Fix
Cédric hardly used Nextcloud and chose to remove it. Done by the main Homelab chat, commits `781ed6b` and `56b79e6`,
with undo steps in [change 2027-01-02-3](../changes/changes-2027-01.md#2027-01-02-3). Final backup:
`nextcloud-final-20270102`. The NAS files were not touched.

## Verification
The table above, on a 37-minute window. After the removal: nothing left in the namespace, the final backup is
`Completed`, all 39 attached volumes healthy.

## Next time (quick check + fix)
1. Writes per disk in GB/day: `sum by (node,instance,device)(rate(node_disk_written_bytes_total[1d]))*86400/1e9`.
2. Writes per container (always filter `container!=""`, otherwise it counts double):
   `topk(10, sum by (namespace,pod,container)(rate(container_fs_writes_bytes_total{container!=""}[1d])))*86400/1e9`.
3. Nodes with high writes that share a replica of one volume point to that volume.
4. Look in the app's access log for a client that polls, stop that client and measure again.

## Prevention / follow-ups
- Measure a full day of writes on cp-01 before giving a new lifetime estimate (skip 2027-01-02 13:45-13:55, backup and restore test): proposed.
- Alert when a node SSD writes more than about 100 GB/day for a day (monitoring chat): proposed.

## Recurrences
- None.
