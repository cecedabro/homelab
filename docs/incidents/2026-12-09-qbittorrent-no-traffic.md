# qBittorrent: movie downloads stall, no traffic in or out

- **Date noticed:** 2026-12-09
- **Status:** Mitigated (pod restart); root cause open
- **Affected:** qBittorrent (`media` namespace) and so Radarr/Sonarr/Seerr downloads
- **Noticed by:** Cédric ("I've had this plenty of times before"); Claude investigated

## Symptom
A newly grabbed movie (`Haps Crime Doesnt Pay (2025)`, added 12:29) sat at 0 bytes. Cédric reports that
qBittorrent shows no traffic in or out and that this has happened several times before.

## Impact
Downloads stop until someone restarts the pod. Nothing is lost; the pod looks healthy while it is stuck.

## Investigation
Before the restart (12:30-12:40):
- Pod `qbittorrent` 2/2 Running, 0 restarts, 52 days old; gluetun sidecar ready, 0 restarts.
- VPN tunnel itself worked: `https://am.i.mullvad.net/json` showed a Mullvad exit (NL, Amsterdam) and a
  100 MB test download through the pod finished at full speed. So not an expired Mullvad account and not
  a dead tunnel. (Mullvad is time-based, there is no data cap.)
- gluetun log: only routine lines (daily block-list download, occasional DNS-over-TLS "renewing tls
  connection" warnings, two ICMP healthcheck "mismatching sequence number" warnings).
- `tun0` counters over 5 s: about 8 packets, i.e. no torrent traffic at all.
- qBittorrent: 30 torrents, only the new one incomplete (0 MB). Its `.torrent` has no tracker URLs
  (DHT only). qBittorrent's web API needs a login, so live seed/peer counts were not read.
- Radarr health only "update available"; Prowlarr: Readarr unreachable for 6 h (unrelated).
- Earlier history: no earlier entry in docs or `.claude`; git history only has the July/August ProtonVPN +
  gluetun problems (commits `7f240d3`, `d9cbaf5`, `f4e17eb`, `9e860da`), solved by moving to Mullvad
  (`d4f3390`). No recorded case of "stalls until restart" on Mullvad.

### Follow-up the same day (seeding looked dead after the restart)
- The 30 old torrents were all restored with their files present. Their saved `last_upload` times are
  6-7 Dec, so uploading worked until about then and stopped around the stall.
- 12:49: tun0 about 3 kB/s down, 9 kB/s up, only 6-9 TCP peer connections for 30 torrents. Several torrents
  have leechers (e.g. GoT S02 60, Hacksaw Ridge 27), so upload should ramp up as trackers are re-announced.
- Mullvad has no inbound port forwarding: we only upload to peers we connect to ourselves, so seeding is
  slow and bursty by design. A well-seeded new torrent (The Dark Knight 4K) downloaded at about 4.4 MB/s,
  so the outbound path works.
- qBittorrent's per-torrent state (Seeding/Stalled/Error/Missing files) could not be read without its login.

## Cause
Unknown. Hypotheses, none proven: (1) the pod's long-lived WireGuard/NAT state goes stale after weeks
(Mullvad offers no inbound port forwarding, so peers can only be reached outbound); (2) qBittorrent's
listen socket or DHT stops working while gluetun stays "healthy" (its healthcheck only pings 1.1.1.1/8.8.8.8
through the tunnel); (3) this one torrent simply had no reachable peers.

## Fix
Restarted the pod (gluetun is a native sidecar, so one restart covers both) at 12:41. After it, `tun0`
carried about 69 kB/s within a minute. (Claude used `kubectl rollout restart`, which Flux reverted and so
restarted the pod a second time at about 12:44; use `delete pod` instead.)

## Verification
After the second (Flux-triggered) restart `tun0` received about 4.4 MB/s while the torrent downloaded. First restart showed 69 kB/s while peers were still being found.

## Next time (quick check + fix)
1. Check traffic inside the pod (no login needed):
   `kubectl --context homelab -n media exec deploy/qbittorrent -c qbittorrent -- sh -c 'a=$(awk "/tun0/{print \$2}" /proc/net/dev); sleep 20; b=$(awk "/tun0/{print \$2}" /proc/net/dev); echo $(( (b-a)/20 )) B/s'`
   Near 0 with a download active = stuck.
2. Record evidence first: `kubectl -n media logs deploy/qbittorrent -c gluetun --tail=50` and the qBittorrent
   log `/config/qBittorrent/logs/qbittorrent.log`.
3. Fix: `kubectl --context homelab -n media delete pod -l app=qbittorrent`, wait for 2/2 Ready, re-run step 1.

## Prevention / follow-ups
- Done 2026-12-09 (Cédric agreed): qBittorrent network interface set to `tun0` and "reannounce when IP or
  port changed" enabled (hypothesis 2: a socket bound to a stale VPN address would otherwise go silent).
  Logged in `docs/changes-2026-10.md`. If the stall comes back with these set, hypothesis 2 is out.
- Haps Crime Doesn't Pay itself is a thin swarm (all 6 indexer results have 3-9 seeders, 4 indexers enabled
  and healthy in Prowlarr); with no inbound port, thin swarms often never connect. Not a cluster fault.
- Proposed: a Prometheus alert on `tun0` receive rate staying near 0 for 30 min while Radarr/Sonarr have a queue.
- Proposed: a gluetun-side healthcheck that tests real traffic, or a weekly pod restart (like Minecraft's Monday job).
- Proposed: next time it happens, capture the gluetun log and qBittorrent log lines from the minutes
  before the restart, to turn the hypotheses above into a cause.

## Recurrences
- Before 2026-12-09: Cédric says it has happened before, those cases were not written down.
- **2026-12-23, about 15:43 to 16:14.** Two new torrents ("Het Paard van Sinterklaas", listed with 4 seeders, and "My
  Fault", 36) stayed on "downloading metadata". The last good download had finished at 15:09. Before the restart:
  pod 2/2 with 0 restarts and 2d20h old, VPN working (Mullvad exit 185.184.222.67), `tun0` 3 to 6 kB/s in with 32
  peer connections, no lines in the gluetun or qBittorrent log between 15:09 and 15:43 that explain it. gluetun had
  restarted the VPN by itself on 2026-12-22 23:39 (health check failed), and four films downloaded fine after that.
  Restart (`delete pod`, 16:14): 2.9 to 4.3 MB/s within half a minute, exit 194.36.27.121.
  New about the cause: it can start within days of a restart, so "after weeks" (hypothesis 1) is too narrow, and it
  came back with the interface set to `tun0`, which speaks against hypothesis 2. A few kB/s is not healthy:
  the check in step 1 must be read as "far below 100 kB/s while something should be downloading".
