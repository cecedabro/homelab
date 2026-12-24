# Music stack plan (Lidarr + Navidrome + Soulseek)

Status (2026-12-24): **phase 1 (Lidarr, Navidrome) is live since 2026-12-21**, and Woodshed uses both. Phase 2 (Soulseek) is not started and waits
for Cédric's decision. The text below is the plan as written on 2026-12-21. Owner: music-stack session.
Each phase needs Cédric's OK before it starts, and a row in `docs/changes/changes-YYYY-MM.md` when it does.

## Goal
One library at `/media/music`, fed by every free source (torrents through Prowlarr, Soulseek through slskd),
played through Navidrome. FLAC preferred, MP3 320 accepted when nothing better exists, and upgraded to
FLAC later when it shows up.

## Verification results (2026-12-21, from GitHub APIs and READMEs; nothing deployed or tested yet)
| Item | Finding |
|---|---|
| Soularr | Real repo is `mrusse/soularr` (not JPDVM2014: that fork is stale, last push 2025-01). v1.2.3 released 2026-10-22, last commit the same day, 1031 stars, 27 open issues. Images: ghcr.io/mrusse/soularr and `mrusse08/soularr`. Needs an slskd API key and Lidarr must see slskd's download dir (`download_dir` in config.ini). Imports automatically once downloads finish. **Verdict: maintained, usable.** |
| slskd | v0.26.2 (2026-10-23), pushed 2026-12-12, 4467 stars. Maintained. Has `slsk.listen_port` setting. |
| Lidarr | Stable v3.1.6.5079 (2026-10-26); prereleases 3.2.x and 4.0.0.5292 (2026-12-09). Active repo. |
| Tubifarry (plugin) | v2.4.0 (2026-11-23), pushed 2026-12-18. Supports slskd as indexer AND download client, but its README also pulls from Spotify/YouTube (needs FFmpeg), which we do not want by default. Needs a plugin-capable Lidarr build (System > Plugins). **Verdict: alive, optional; Soularr is the simpler start.** |
| Navidrome | v0.65.0 (2026-11-29), very active (25k stars). |
| Soulbeet | v1.0.0-beta-4 (2026-12-20): beta, so not for the first version. |
| slskd behind a VPN | slskd's docs say a listen port plus port forwarding gives full connectivity; without it expect **poor search results and being unable to browse or fetch info from some users**. Mullvad has no port forwarding (see `docs/incidents/2026-12-09-qbittorrent-no-traffic.md`). slskd has open issues about gluetun routes (#1821) and downloads stuck in "Requested" with a VPN (#1894). **Verdict: it will work but degraded; this is the biggest real risk.** |

Consequences for the plan: Soulseek runs without an inbound port, so test with a few albums and judge before
building more on it. If it is too limited, options are (a) a VPN with port forwarding for the slskd pod only
(e.g. ProtonVPN, which gluetun supports; it needs a second VPN account and is a networking decision for the main
chat), or (b) skip Soulseek and add Usenet later. Do not point slskd at the cluster's normal egress without a VPN.

## Roles (same shape as the movie stack)
| Role | Movies | Music |
|---|---|---|
| Requester UI | Seerr | Lidarr's own UI (Seerr does not do music) |
| Brain / fetcher (wanted list, grabs, import, rename, upgrades) | Radarr / Sonarr | **Lidarr** |
| Indexer hub | Prowlarr | Prowlarr (same instance) |
| Download client | qBittorrent + gluetun | qBittorrent + gluetun, plus **slskd** (Soulseek) |
| Player | Jellyfin | **Navidrome** (Subsonic API for phone apps) |

Seerr is not the fetcher: it only passes requests to Radarr/Sonarr, which do the finding and importing.

## How Soulseek fits
Soulseek is its own peer-to-peer network, not an indexer or a torrent, so it needs its own client (slskd).
Lidarr cannot talk to it natively. Ways to connect them (found in research, not yet tested here):
1. **Soularr** (Python script, repo JPDVM2014/soularr; Docker images exist, e.g. `mrusse08/soularr`,
   `binhex/arch-soularr`): reads Lidarr's wanted list, searches and downloads through slskd's API, then
   Lidarr imports. Needs an API key in `slskd.yml` and a `config.ini` with both API keys; the path slskd
   downloads to must be the same path Lidarr sees (mount the same volume at the same path).
2. **Lidarr plugins** (Servarr wiki plugin list): the Slskd plugin (needs Lidarr >= 3.1.6.5079 and slskd >= 0.26.0,
   plugins branch of Lidarr) or **Tubifarry** (slskd as indexer and downloader). Needs the plugins/nightly image.
3. **Soulbeet** (all-in-one compose with Navidrome + slskd) as a different approach with less wiring.
4. **slskdN** (fork of slskd with built-in Lidarr workflow).
Plan: start with option 1 (Soularr, verified maintained, works on stock Lidarr); revisit 2 later.

Flow: add album in Lidarr -> Lidarr tries Prowlarr/qBittorrent -> if missing, Soularr searches Soulseek via slskd
-> files land in `/media/downloads/soulseek` -> Lidarr imports (hardlink/move) into `/media/music` ->
Navidrome rescans.

## Phases
**Phase 1: core**
1. `/media/music` on the NFS volume, same filesystem as `/media/downloads` (hardlinks). NAS folder and permissions:
   main chat.
2. `apps/media/lidarr/` (Flux, same pattern as Sonarr). Quality profile: FLAC first, MP3 320 as fallback, upgrade until FLAC.
3. Prowlarr: add Lidarr as application; qBittorrent category `music-lidarr`.
4. `apps/media/navidrome/` (small PVC for its DB, music mounted read-only).
5. Hostname + login for Navidrome (Traefik/Cloudflare/Access): hand to the main chat.
6. Test with one album; incident/change-log entries.

**Phase 2: Soulseek**
1. `apps/slskd/` with its own VPN sidecar (Soulseek exposes your IP to peers, never run it unprotected).
2. Soularr (or plugin), same download volume path in slskd, Soularr and Lidarr.
3. Verify with one album that is missing from torrents.

**Phase 3: polish**
Upgrade-until-cutoff, lyrics (`.lrc` / LRCLIB), optional Usenet provider as a third source.

## Choices and alternatives
| Piece | Choice | Why | Alternatives |
|---|---|---|---|
| Manager | Lidarr | Same family as Sonarr/Radarr; Prowlarr, qBittorrent and hardlink import already work | Beets (manual), Headphones (dead) |
| Server | Navidrome | Light, album/artist browsing, Subsonic apps | Jellyfin music, Plex/Plexamp, Gonic |
| Storage | `/media/music` next to downloads | Hardlinks, no double space | Separate volume forces copies |
| Quality | FLAC first, MP3 320 fallback | Best available, small disk cost for fallback | MP3 only |

## Sources available today
Prowlarr indexers with the audio category (checked 2026-12-21): **1337x** (needs FlareSolverr, tag 1),
**LimeTorrents**, **Nyaa.si** (mostly anime/Japanese). YTS is movies only. This is thin for music; dedicated music
indexers should be looked at in Phase 1 (not checked yet).

## Coverage compared to Spotify (estimate, not measured)
Spotify has over 100 million tracks. Torrents cover most big albums but the long tail, singles and obscure or
regional music are patchy; Soulseek reaches much deeper into rare music when someone shares it; Usenet is the most
reliable but costs money. Expect a library of albums you choose, not the whole catalogue. No discovery or
recommendations.

## How to listen
- Home: Navidrome web UI or any Subsonic app. Away from home needs a public hostname with login (main chat).
- Mobile data: Navidrome can transcode FLAC to MP3/Opus on the fly.
- Apps (not verified current): iPhone Substreamer, Amperfy, Narjo; Android Symfonium (paid), Ultrasonic, DSub;
  desktop: web UI or Feishin. No TV app; Jellyfin/Infuse can play the same folder.

## Risks and open checks
- Lidarr depends on the Servarr metadata server (MusicBrainz copy); it has had recovery periods that block
  adding artists. Self-hosted alternatives exist (nuLMD, Limbo) but are unsupported by the Lidarr team.
- Still to test: slskd behind a gluetun sidecar on this cluster (known issues #1821/#1894) and the missing port forwarding with Mullvad.
- Soulseek only helps if someone shares the files; imports sometimes fail on bad tags.
- Everything here is Flux-managed: nothing is live until manifests are pushed. Secrets (API keys) created by hand
  are not in git; say so in the change log.

## Sources
- Soularr: https://hub.docker.com/r/mrusse08/soularr , https://hub.docker.com/r/binhex/arch-soularr
- Lidarr plugins (Slskd, Tubifarry): https://wiki.servarr.com/lidarr/plugins
- Lidarr metadata troubleshooting: https://wiki.servarr.com/lidarr/metadata-troubleshooting
- Navidrome Docker install: https://www.navidrome.org/docs/installation/docker
- Soulbeet (all-in-one): https://github.com/terry90/soulbeet/wiki
