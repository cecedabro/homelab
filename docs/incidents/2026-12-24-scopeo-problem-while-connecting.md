# Scopeo: "Problem, looking into it" on every new download

- **Date noticed:** 2026-12-24
- **Status:** Fixed (Scopeo 0.11.0)
- **Affected:** the requests page and title pages of Scopeo; the downloads themselves were fine
- **Noticed by:** Cédric

## Symptom
A new request said "Problem, looking into it" once the torrent was in qBittorrent, until about 1% was downloaded.

## Impact
Only a wrong message, but one that makes people think their request failed.

## Investigation
- Radarr's queue for a new film (*Control*, 14:28) changed between `downloading` and `warning` within minutes while
  nothing was wrong. The log of qBittorrent has no error, and the tunnel passed about 2 MB/s.
- Radarr's code and texts: a torrent that qBittorrent calls "stalledDL" (nobody connected yet) becomes `warning` with
  the text "The download is stalled with no connections". Real errors are `warning` too, with another text.
- Seerr's `downloadStatus` passes on the status but not the text (`/app/dist/lib/downloadtracker.js`).
- Scopeo turned every `warning` into "Problem", and then refreshed the page every 15 seconds instead of every 5.
- Ruled out: qBittorrent's DHT and queue limits (not limited in its config).

## Cause
Scopeo read "nobody connected yet" as an error, because Seerr leaves out the reason. The slower refresh kept the
message on the screen longer than it was true.

## Fix
Scopeo 0.11.0 reads the queues of Radarr and Sonarr itself (keys and network access were already there):
- no connections: "Connecting"; after 10 minutes it says that nobody shares it right now
- "Problem" only for a real error that lasts a minute; a stall of under 30 seconds in a running download is not shown
- the page refreshes every 2 seconds while something is on its way, and shows the speed
- every step is kept for 90 days with Radarr's own reason

## Verification
Automatic tests for each status, a pretend request through all phases in the browser, and 45 seconds against the real
Radarr with *Control*.

## Next time (quick check + fix)
1. `kubectl --context homelab -n scopeo exec deploy/scopeo -- python -m app.cli history "<title>"`
2. Or in Scopeo as administrator: the title page, "What happened".
3. "stalled with no connections" for hours: nobody shares that copy; pick another release in Radarr. All downloads at
   once: see [qBittorrent: no traffic](2026-12-09-qbittorrent-no-traffic.md).

## Prevention / follow-ups
- A blocked import now shows as "Problem" too, instead of "Almost ready" for ever: done.

## Recurrences
