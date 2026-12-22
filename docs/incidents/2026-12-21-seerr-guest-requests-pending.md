# Seerr: requests from the Guest account never download

- **Date noticed:** 2026-12-21
- **Status:** Fixed
- **Affected:** Seerr user "Guest" (used by Cédric's dad); Radarr never received the requests
- **Noticed by:** Cédric ("requests aren't getting through"); Claude investigated

## Symptom
Guest added movies in Seerr, nothing appeared in Radarr or qBittorrent.

## Impact
Six movie requests (21 Dec 15:40-15:43) waited for an admin that nobody was watching.

## Investigation
- Earlier cases: none in `docs/incidents/`.
- Seerr API (`/api/v1/user`, `/api/v1/request`, run with node inside `seerr-0`, no curl there): Guest has
  permissions 32 (`REQUEST`) only; Zara has 160 (`REQUEST` + `AUTO_APPROVE`) and her requests went through.
  Guest's six requests were status 1 (pending approval), media status 2 (pending). Default for new users: 32.

## Cause
Not a bug: requests need an admin's approval unless the user has `AUTO_APPROVE`. Guest did not.

## Fix
With Cédric's OK: approved requests 29-34 (`POST /request/{id}/approve`), set Guest permissions to 160, and added
a quota of 5 movies per 7 days (`/user/3/settings/main`: `movieQuotaLimit=5`, `movieQuotaDays=7`).

## Verification
Requests now status 2 (approved), media status 3 (processing); Radarr shows six new movies added 15:48.
Downloading itself was not yet seen when this was written.

## Next time (quick check + fix)
1. Seerr > Users, or the API: look for `AUTO_APPROVE` (128) in the user's permissions.
2. Requests with status 1 = pending: approve in Seerr > Requests, or give the user auto-approve.

## Prevention / follow-ups
- proposed: new users default to `REQUEST` only; raise `defaultPermissions` only if you want everyone auto-approved.

## Recurrences
- (none yet)
