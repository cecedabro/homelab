# Assistant: "Radarr refused this" when switching to a better torrent

- **Date noticed:** 2026-12-24, 14:34
- **Status:** Open (cause known; fix written in local-ai-agent, not live yet)
- **Affected:** the AI tab of the assistant (`assistant` namespace); Radarr and qBittorrent themselves work
- **Noticed by:** Cédric (phone screenshot); Claude investigated

## Symptom
The AI offered a better-seeded torrent for "Control (2007)". After the owner approved, the card said "did not work:
Radarr refused this or did not answer". The AI then proposed to restart Radarr.

## Impact
No switch to another torrent. The first download kept running, slowly. Nothing was lost.

## Investigation
- Radarr log, 14:34:43: `POST /api/v3/release` failed with `DownloadClientException: Download client failed to add
  torrent by url`, from `AddFromMagnetLink`. So Radarr accepted the request and qBittorrent refused it.
- qBittorrent log, the same second: `Detected an attempt to add a duplicate torrent`, hash `7AC7D6C2...`.
- Radarr had itself grabbed that same torrent at 14:28:10. Its queue shows the same hash.
- The release list has it twice: from 1337x (61 seeders, no hash given) and from YTS (28 seeders, same hash).
- The AI's saved steps: it took the QxR release for the current one, although nothing in the list said so.
- The first card (`replace_stuck_download`) was right and left this torrent out. The owner answered it with text ("most
  seeds"), and the AI then used `download_release` with the running torrent.
- Ruled out: Radarr down (0 restarts, answers), qBittorrent without traffic (2 MB/s upload, connected).
- Why the download is slow: 3 to 4 of 27 listed seeders connected, 36 to 70 kB/s, most of its trackers are dead.

## Cause
Three gaps in the assistant's tools: the release list did not say which one was already downloading, `download_release`
did not check for a duplicate, and its error text hid the reason.

## Fix
Not live yet. In local-ai-agent, branch `assistant-duplicate-torrent`: the list marks the running release (by name or
hash), `download_release` refuses it before a card is shown, and the error names qBittorrent and says a restart does not help.

## Verification
Tests replay this case. The new code, run read-only against the live services, marked both listings and refused both.
After going live: ask the AI for a better torrent for a running download and check that the running one is marked.

## Next time (quick check + fix)
1. `kubectl -n media exec deploy/qbittorrent -c qbittorrent -- grep -i duplicate /config/qBittorrent/logs/qbittorrent.log | tail`
2. A line at the same time as the error means qBittorrent already has that torrent. Do not restart anything.
3. Use "replace the stuck download" instead: it removes the running torrent and tries other releases.

## Prevention / follow-ups
- Put the fix live (new `reader`, `web` and `hands` images): proposed.

## Recurrences
