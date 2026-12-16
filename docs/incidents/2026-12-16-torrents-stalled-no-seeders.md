# Two episode torrents stalled at 0 B/s (dead or one-seeder swarms)

- **Date noticed:** 2026-12-16
- **Status:** Fixed (replacement releases grabbed; to be confirmed when imported)
- **Affected:** Sonarr / qBittorrent, series "The Fated Magical Princess Who Made Me a Princess" S01
- **Noticed by:** Cédric ("newest torrent is stalled / downloading slow"); Claude investigated

## Symptom
S01E11 sat at 0% and S01E01 at 58% with 0 B/s in qBittorrent. Sonarr showed ETA 2026-12-24 for E01.

## Impact
Two of 16 episodes missing; E02-E05 had never been grabbed at all (no queue entry, no file).

## Investigation
- Earlier cases: `docs/incidents/2026-12-09-qbittorrent-no-traffic.md` (pod stuck). Checked its quick test first:
  `tun0` carried about 12 kB/s while two torrents were active, DHT 358 nodes, status "connected", so not the
  same problem.
- qBittorrent WebUI API (read in the browser pane after Cédric logged in): E11 seeds 0 / swarm seeds 0 /
  10 leechers, availability 0; E01 seeds 1 / 23 leechers, availability 1.58.
- Sonarr release search (`/api/v3/release?episodeId=...`, uses all Prowlarr indexers): no season pack exists;
  every missing episode had a ToonsHub 1080p WEB-DL with 13-25 seeders.

## Cause
Swarm problem, not the VPN: the chosen Tsundere-Raws release of E11 had no seeder (the indexer's seeder
count was stale), and the Kitsune release of E01 had one seeder shared by 24 downloaders. "Stalled" in
qBittorrent only means "active but no data arriving"; here it was really missing seeders.

## Fix
With Cédric's OK: removed both queue items with blocklist and removed their data from qBittorrent
(`DELETE /api/v3/queue/{id}?removeFromClient=true&blocklist=true`), then grabbed the ToonsHub release for
E01, E02, E03, E04, E05 and E11 through Sonarr (`POST /api/v3/release`).

## Verification
20 s later five of six were downloading at 0.2-1.7 MB/s (E04 was still finding peers). Import still to be seen.

## Next time (quick check + fix)
1. Compare `tun0` rate (see the 2026-12-09 file). If the tunnel moves data, look at the torrent.
2. qBittorrent WebUI: seeds / swarm seeds. 0 seeders = dead.
3. Sonarr > episode > Interactive Search, pick a release with real seeders, blocklist the dead one.
   Do not trust the indexer's seeder number alone.

## Prevention / follow-ups
- proposed: nothing automatic; Sonarr cannot see peer counts. A "stalled for > 1 h" alert would need qBittorrent metrics.

## Recurrences
- (none yet)
