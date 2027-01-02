# Incidents and fixes

Every bug, outage or odd behaviour that gets investigated or fixed gets one file here, so the next
time it happens (it usually does) we start from what worked instead of from zero.

**Rule: no fix is finished until its incident file exists.** Whoever fixes it (Cédric or Claude) writes it
in the same session, and commits it together with any manifest change.

## How to write one
1. Copy `TEMPLATE.md` to `docs/incidents/YYYY-MM-DD-short-slug.md` (date = day it was noticed).
2. Fill in every heading. Short and concrete beats complete: exact commands, exact log lines, numbers.
   Write "unknown" instead of guessing. Never paste secrets, tokens or passwords.
3. Add one line to the index below (newest first): date, link, area (media, minecraft, storage, network, ...) and `Status`.
   `docs/TIMELINE.md` is built from this table by `scripts/changes-index.sh`: run it afterwards.
4. If the fix changed the cluster (manifest, config, restart procedure), also add a row with undo steps
   to `docs/changes/changes-YYYY-MM.md` as usual and link the two.
5. If it can recur, put the quick check + fix in the file's "Next time" section. That section is what
   gets read first.
6. A recurring problem is the same file, not a new one: add a dated line under "Recurrences".

## Rules for the investigation itself
- Check this folder (and `git log --grep`) for earlier cases before starting; say so if there are none.
- Gather evidence before restarting anything (logs, counters, status), then restart. A restart wipes
  the evidence.
- Restart pods of Flux-managed plain manifests with `kubectl -n <ns> delete pod -l app=<name>`, not
  `rollout restart` (Flux strips the annotation and restarts the pod a second time; see docs/runbooks/restart-an-app.md).
- Do not claim a root cause you did not show. "Fixed by restart, cause unknown" is a valid result.

## Index (newest first)
| Date | Incident | Area | Status |
|---|---|---|---|
| 2027-01-02 | [Minecraft: nobody outside the home network could join](2027-01-02-minecraft-no-players-from-outside.md) | minecraft, network | Mitigated |
| 2027-01-02 | [Nextcloud wrote about 52 GB a day and wore out three SSDs](2027-01-02-nextcloud-wears-out-ssds.md) | nextcloud, storage | Fixed |
| 2027-01-02 | [Nextcloud service stuck on an old finalizer](2027-01-02-service-stuck-on-old-finalizer.md) | nextcloud, all LoadBalancer services | Mitigated |
| 2026-12-30 | [Sous-chef: endless requests from the Mac](2026-12-30-sous-chef-endless-requests-from-the-mac.md) | sous-chef | Mitigated |
| 2026-12-28 | [Dewdrop Uncensored: web searches found nothing](2026-12-28-vpn-web-search-finds-nothing.md) | searxng | Mitigated |
| 2026-12-27 | [Sous-chef: the kitchen page gave "500" after the update to 0.8.0](2026-12-27-sous-chef-kitchen-page-500.md) | sous-chef | Fixed |
| 2026-12-26 | [Film helper in Scopeo: said that films could not be added](2026-12-26-film-helper-says-films-cannot-be-added.md) | scopeo | Fixed |
| 2026-12-26 | [Assistant: every web search failed after the VPN gateway](2026-12-26-assistant-web-search-through-vpn.md) | assistant | Fixed |
| 2026-12-25 | [Flux could not build any app: a ConfigMap used .png files](2026-12-25-flux-build-failed-png.md) | platform | Fixed |
| 2026-12-25 | [Dewdrop cannot open Wikipedia or the PubMed website (403)](2026-12-25-dewdrop-wikipedia-403.md) | dewdrop | Open |
| 2026-12-25 | [FlareSolverr took two minutes to start behind the VPN gateway](2026-12-25-flaresolverr-two-minute-start.md) | media | Fixed |
| 2026-12-25 | [A DNS server on k3s-worker-01 does not exist (1.1.1.111)](2026-12-25-worker-01-dns-typo.md) | network | Fixed |
| 2026-12-24 | [Scopeo: "Problem, looking into it" on every new download](2026-12-24-scopeo-problem-while-connecting.md) | scopeo | Fixed |
| 2026-12-24 | [Assistant: "Radarr refused this" when switching to a better torrent](2026-12-24-assistant-duplicate-torrent.md) | assistant | Fixed |
| 2026-12-24 | [Homelab terminal: the web app gets its own local address](2026-12-24-terminal-local-address.md) | assistant | Fixed |
| 2026-12-24 | [Renovate never opened an update PR](2026-12-24-renovate-never-ran.md) | platform | Mitigated |
| 2026-12-24 | [Alert "Prometheus volume is predicted to fill" while it is not filling](2026-12-24-prometheus-disk-false-alarm.md) | monitoring | Fixed |
| 2026-12-24 | [Loki's log volume was deleted when Loki was scaled to 0](2026-12-24-loki-volume-deleted-on-scale-down.md) | storage | Fixed |
| 2026-12-24 | [Longhorn on cp-01 and gpu-01 would not come back after an upgrade](2026-12-24-longhorn-pods-on-tainted-nodes.md) | storage | Fixed |
| 2026-12-24 | [Ruilingen: the hourly database dumps are not in the nightly backup](2026-12-24-ruilingen-dumps-not-in-nightly-backup.md) | storage | Fixed |
| 2026-12-23 | [Homelab terminal: device added in Tailscale, but the terminal did not notice](2026-12-23-terminal-tailscale-login-link-expires.md) | network | Fixed |
| 2026-12-23 | [Homelab terminal: Tailscale would forget its login at every restart](2026-12-23-terminal-tailscale-state-in-memory.md) | network | Fixed |
| 2026-12-23 | [Radarr: finished film not in Jellyfin, import blocked](2026-12-23-radarr-import-blocked-matched-by-id.md) | media | Fixed |
| 2026-12-23 | [Scopeo: finished film still says "Looking for a download"](2026-12-23-scopeo-status-lags-behind-download.md) | media | Fixed |
| 2026-12-23 | [Scopeo: black "S" instead of the icon on an iPhone](2026-12-23-scopeo-black-s-home-screen-icon.md) | media | Mitigated |
| 2026-12-23 | [CI check red on every push: "INDEX.md is stale"](2026-12-23-ci-check-red-index-stale.md) | docs | Fixed |
| 2026-12-23 | [Radarr: old film never found, the default profile took only 1080p](2026-12-23-radarr-only-1080p-old-film-stuck.md) | media | Mitigated |
| 2026-12-23 | [Scopeo: Cloudflare "Bad gateway" after cancelling a request](2026-12-23-scopeo-502-cancel-page-again.md) | media | Fixed |
| 2026-12-22 | [Scopeo: posters on "Your requests" are stretched and nearly invisible](2026-12-22-scopeo-request-thumbnails.md) | scopeo | Fixed |
| 2026-12-22 | [All probes slow for ~20 min at 06:00 (upstream DNS timeouts)](2026-12-22-dns-upstream-timeouts-slow-probes.md) | network | Cause unknown (upstream) |
| 2026-12-22 | [Scopeo crash-looped on its first deploy](2026-12-22-scopeo-crashloop-first-deploy.md) | media | Fixed |
| 2026-12-21 | [Seerr: requests from the Guest account never download](2026-12-21-seerr-guest-requests-pending.md) | media | Fixed |
| 2026-12-16 | [Two episode torrents stalled at 0 B/s (dead or one-seeder swarms)](2026-12-16-torrents-stalled-no-seeders.md) | media | Fixed (to be confirmed) |
| 2026-12-12 | [Jellyfin cache volume fills to 100% during long 4K streams](2026-12-12-jellyfin-cache-pvc-full.md) | media | Fixed (to be confirmed) |
| 2026-12-12 | [Minecraft: two servers crash-loop after restart (server-udp-ports)](2026-12-12-minecraft-udp-ports-crashloop.md) | minecraft | Fixed |
| 2026-12-09 | [qBittorrent: no traffic until the pod is restarted](2026-12-09-qbittorrent-no-traffic.md) | media | Mitigated (restart), again on 2026-12-23; cause open |
| 2026-10-13 | Minecraft Bedrock 1.26.52 switched to NetherNet, players could not connect (no file; see `docs/changes/changes-2026-10.md` "Minecraft" and `apps/minecraft/service-nethernet.yaml`) | minecraft | Fixed |
| 2026-07/08 | qBittorrent + gluetun with ProtonVPN kept failing (commits `7f240d3`, `d9cbaf5`, `f4e17eb`, `9e860da`); fixed by switching to Mullvad (`d4f3390`) | media | Fixed |
