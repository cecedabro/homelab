# Radarr: old film never found, the default profile took only 1080p

- **Date noticed:** 2026-12-23 15:20
- **Status:** Mitigated (profile changed, the film is queued in qBittorrent but not in yet)
- **Affected:** requests for titles that do not exist in 1080p, first seen with "Het Paard van Sinterklaas" (2005)
- **Noticed by:** the media session, while checking the requests page

## Symptom
Scopeo kept showing "looking for a download"; Radarr had searched and taken nothing.

## Impact
Such a request waits forever.

## Investigation
Radarr's search (`/api/v3/release?movieId=128`) found 4 releases, all rejected. The only one with seeders (4) was
rejected for "DVD is not wanted in profile". The other three had 0 seeders.

## Cause
Seerr's default profile was HD-1080p in both Radarr and Sonarr, and that profile accepts nothing below 1080p.

## Fix
New profiles in Radarr and Sonarr: `2160p or lower`, `1080p or lower`, `720p or lower`, `480p or lower`. Best
first, no cinema recordings, and a lower copy is replaced when the chosen quality appears. Seerr's default is now
`1080p or lower`. The film was moved to it and searched again: the DVD release was taken at once.

## Verification
The release was taken at once, but only started downloading after a qBittorrent restart at 16:14, which was a separate
problem: [2026-12-09](2026-12-09-qbittorrent-no-traffic.md).

## Next time (quick check + fix)
Radarr, the film, Interactive Search: the red icon says why a release is rejected. Wrong profile: edit the film,
choose `1080p or lower`, search again.

## Prevention / follow-ups
- "Athos: The Holy Mountain" and "My Fault" moved to `1080p or lower` and searched again (Cédric's yes). Athos: no
  release exists on any indexer. My Fault was never a quality problem: it was imported on 2026-10-31, and on
  2026-12-10 Radarr found its folder gone from `/media/movies` (`MissingFromDisk`; who or what removed it is not
  known). The old download is still in `/media/downloads`. It was removed from
  Radarr and Seerr the same day (Cédric asked).

## Recurrences
- 2026-12-28, Sonarr, Game of Thrones seasons 5 and 6 (requested 01:57): the series is on the `Ultra-HD` profile, which
  takes only 2160p. The search took 4 minutes and found 2 of the 20 episodes (S06E01 and S06E06). The 1080p copies of
  season 5 (about 100 seeders) were rejected with "not wanted in profile". Sonarr had only two working indexers for
  video, LimeTorrents and Nyaa: 1337x refuses the [VPN gateway](../../apps/platform/vpn-gateway/README.md), and Knaben
  and The Pirate Bay carry only the `music` tag in Prowlarr. Knaben does list season 5 in 2160p. Fixed the same
  night: Prowlarr and FlareSolverr left the VPN gateway (owner's choice), 1337x passed its test in Prowlarr and Sonarr
  and had a 2160p HDR pack of both seasons (167 and 148 GB). Both were taken by hand from Sonarr's interactive search,
  the two loose episodes were removed. The profile stays 4K only, on purpose.
