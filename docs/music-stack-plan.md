# Music stack plan (Lidarr + Navidrome + Soulseek)

Status: PLAN ONLY (written 2026-12-21). Nothing in the cluster has changed. Owner: media session.
Each phase needs Cédric's OK before it starts, and a row in `docs/changes-YYYY-MM.md` when it does.

## Goal
One library at `/media/music`, fed by every free source (torrents through Prowlarr, Soulseek through slskd),
played through Navidrome. FLAC preferred, MP3 320 accepted when nothing better exists, and upgraded to
FLAC later when it shows up.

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
Plan: start with option 1 (Soularr) because it works on stock Lidarr; revisit 2 if plugins prove stable.

Flow: add album in Lidarr -> Lidarr tries Prowlarr/qBittorrent -> if missing, Soularr searches Soulseek via slskd
-> files land in `/media/downloads/soulseek` -> Lidarr imports (hardlink/move) into `/media/music` ->
Navidrome rescans.

## Phases
**Phase 1: core**
1. `/media/music` on the NFS volume, same filesystem as `/media/downloads` (hardlinks). NAS folder and permissions:
   main chat.
2. `apps/lidarr/` (Flux, same pattern as Sonarr). Quality profile: FLAC first, MP3 320 as fallback, upgrade until FLAC.
3. Prowlarr: add Lidarr as application; qBittorrent category `music-lidarr`.
4. `apps/navidrome/` (small PVC for its DB, music mounted read-only).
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
- Soularr/plugin versions vs current Lidarr and slskd: verify README requirements before building.
- slskd behind a VPN sidecar: verify it works like the qBittorrent pod.
- Soulseek only helps if someone shares the files; imports sometimes fail on bad tags.
- Everything here is Flux-managed: nothing is live until manifests are pushed. Secrets (API keys) created by hand
  are not in git; say so in the change log.

## Sources
- Soularr: https://hub.docker.com/r/mrusse08/soularr , https://hub.docker.com/r/binhex/arch-soularr
- Lidarr plugins (Slskd, Tubifarry): https://wiki.servarr.com/lidarr/plugins
- Lidarr metadata troubleshooting: https://wiki.servarr.com/lidarr/metadata-troubleshooting
- Navidrome Docker install: https://www.navidrome.org/docs/installation/docker
- Soulbeet (all-in-one): https://github.com/terry90/soulbeet/wiki
