# Jellyfin cache volume fills to 100% during long 4K streams

- **Date noticed:** 2026-12-12 (user: "notified that the PVC claim for jellyfin on the gpu server gets near full", while watching Game of Thrones)
- **Status:** Fixed (config), to be confirmed on the next long stream
- **Affected:** Jellyfin (`media/jellyfin` on k3s-gpu-01), PVC `jellyfin-cache` (10 Gi, Longhorn)
- **Noticed by:** user, then Alertmanager rule `PersistentVolumeAlmostFull`

## Symptom
Alert "PVC media/jellyfin-cache has <10% free" while playing, and the stream felt slow.

## Impact
Playback of 4K files could stall when the cache filled; transcode writes also went over the network to two Longhorn replicas.

## Investigation
- Config volume `jellyfin-config`: 23% used, max 22.5% over 7 days. Not the problem.
- Prometheus `kubelet_volume_stats` for `jellyfin-cache`: reached 100% on Dec 5 (about 7 h), Dec 6, Dec 7 and Dec 9 to Dec 10 (until the planned shutdown).
- `/config/config/encoding.xml`: `EnableSegmentDeletion=false`, `EnableThrottling=false`, `SegmentKeepSeconds=720`, no `TranscodingTempPath`, so HLS chunks went to `/cache/transcodes` on the replicated volume and were never deleted.
- No "No space left" lines in the Jellyfin logs of Dec 10-12 (the Dec 10 playback errors were the empty GoT files, ffmpeg exit 183, a different problem).

## Cause
Transcoded 4K chunks (HEVC + TrueHD files that clients cannot direct-play) accumulate without deletion or throttling and exceed 10 Gi in one long session.

## Fix
- `encoding.xml` (on the config volume, backup `encoding.xml.bak-20261212`): throttling on, segment deletion on, `SegmentKeepSeconds` 300, `TranscodingTempPath=/transcode`.
- `apps/jellyfin/values.yaml`: `emptyDir` (sizeLimit 10Gi, node-local disk) mounted at `/transcode`.

## Verification
After the rollout: pod Running, `/transcode` mounted and writable, `encoding.xml` kept the new values, and the `jellyfin-cache` volume stays near 0% during a long stream.

## Next time (quick check + fix)
- Check: `kubectl -n media exec deploy/jellyfin -- du -sh /transcode /cache`.
- Fix: delete the stuck transcode with `kubectl -n media delete pod -l app.kubernetes.io/name=jellyfin` (the emptyDir is wiped).

## Prevention / follow-ups
- done: delete segments + throttle + node-local transcode dir.
- proposed: prefer direct play for 4K (client or file with a compatible codec/audio), so no transcode is needed.
- proposed: watch the emptyDir against the node's free space (gpu-01 has about 19 GB free).

## Recurrences
- (none yet)
