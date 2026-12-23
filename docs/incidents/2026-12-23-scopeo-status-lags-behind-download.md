# Scopeo: a finished film still says "Looking for a download"

- **Date noticed:** 2026-12-23 14:04
- **Status:** Fixed
- **Affected:** Scopeo and Seerr status of every new request (the downloads themselves were fine)
- **Noticed by:** Cédric, first real request from an iPhone ("I don't think adding a movie works yet")

## Symptom
"How the Grinch Stole Christmas" was requested at 14:04:17 and said "Looking for a download". At 14:14 it
still did, while Radarr had imported the film at 14:09:00.

## Impact
No download was lost. A person thinks the request failed. The wrong text lasted about 6 minutes after the
film was finished.

## Investigation
- Radarr history: grabbed 14:04:28 (11 s after the request), imported 14:09:00, `hasFile: true`. So requests work.
- Seerr: media status 3 (processing) with an empty `downloadStatus` at 14:13 and 14:14.
- Jellyfin log: library refresh at 14:10:00, one minute after the import (its library monitor waits 60 s).
- Seerr log: "Recently Added Scan" ran 14:10:00-14:10:08, so just too early; the next one was at 14:15 and set
  the film to available (`updatedAt` 14:15:00).
- Radarr's and Sonarr's Jellyfin connections (scan after import) exist and work: ruled out.

## Cause
1. Seerr looked for new titles in Jellyfin only every 5 minutes, and that lined up badly with Jellyfin's wait.
2. Between "gone from the download list" and "in Jellyfin", Seerr reports the same as before the download was
   found. Scopeo showed that as "Looking for a download".

## Fix
- Seerr job "Jellyfin Recently Added Scan": every minute instead of every 5 (live setting, in Seerr's own volume).
- Scopeo 0.6.0: remembers that a title was downloading and then says "Almost ready"; a request younger than
  3 minutes says "Requested" with a line about what happens next.

## Verification
The job ran at 14:18:00 and finished in 8 s without errors. The film says "Ready to watch" since 14:15. The
labels are covered by `tests/test_suggest.py` in the scopeo repo. Not yet seen on a new real download.

## Next time (quick check + fix)
Radarr → History: is it imported? Then the request worked and only the status is behind. Seerr → Settings →
Jobs → "Jellyfin Recently Added Scan" → Run now. If Radarr shows no "grabbed", there is no suitable release.

## Prevention / follow-ups
- Faster scan and honest labels: done.
- The memory of downloads is in the Scopeo process: after a restart, or if nobody had the page open during the
  download, it can still say "Looking for a download" for the last minute or two. Accepted.

## Recurrences
- 2026-12-23 14:55, the reverse: Cédric removed the torrent of Dune: Part Two from qBittorrent and Scopeo said
  "Almost ready", because the 0.6.0 fix took every download that left the list for a finished one. Radarr showed
  a "grabbed" event, no import and no file. Fixed in 0.6.2: only a download last seen at 90% or more, importing,
  or with less than a minute left counts as finished. Covered by a test. The film itself stays wanted in Radarr.
