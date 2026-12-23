# Radarr: finished film not in Jellyfin, import blocked

- **Date noticed:** 2026-12-23 (stuck since 2026-12-21)
- **Status:** Fixed
- **Affected:** Radarr, one film: "Ebenezer Scrooge: A Christmas Carol Horror" (2026)
- **Noticed by:** Claude check, while looking at the queue for another film

## Symptom
The download was at 100% but the film was not in the library. Radarr queue: `importBlocked`, "Found matching movie via
grab history, but release was matched to movie by ID. Manual Import required."

## Impact
One film missing in Jellyfin for two days. Nothing told anyone.

## Investigation
- Release name "Scrooge A Christmas Carol Horror (2026)" differs from the film title in Radarr.
- `/api/v3/manualimport?downloadId=...` proposed the right film with no rejections.
- Right file: subtitles name Ebenezer Scrooge, last subtitle at 1:21:07, listed runtime 85 min.

## Cause
The title in the release name does not match the film title or an alternative title, so Radarr only knew the film by its ID
and asks a person to confirm.

## Fix
Radarr API command `ManualImport` (importMode auto) for movie 115. The file is hardlinked, the download copy stayed.

## Verification
Radarr `hasFile` true, file and subtitle in `/media/movies/Ebenezer Scrooge - A Christmas Carol Horror (2026)/`, link count 2,
queue entry gone.

## Next time (quick check + fix)
1. Radarr > Activity > Queue: orange entry at 100% with "Manual Import required".
2. Check that the file is the right film (length, subtitles).
3. Click the person icon (manual import) on that row and import.

## Prevention / follow-ups
- Alert when a Radarr or Sonarr queue item stays `importBlocked` for an hour: proposed.

## Recurrences
