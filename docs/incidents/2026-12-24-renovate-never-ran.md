# Renovate never opened an update PR

- **Date noticed:** 2026-12-24
- **Status:** Open (settings repaired; the owner checks the GitHub App)
- **Affected:** version updates of everything outside Flux image automation
- **Noticed by:** Claude, while looking for security updates

## Symptom
The repo has no Renovate PR and no "Dependency Dashboard" issue, although the docs say PRs come every Saturday.

## Impact
No warning about new versions. Jellyfin (public) stayed on 10.11.8 of April; k3s, OpenBao, Nextcloud, Open WebUI and others are behind too.

## Investigation
- `gh pr list --state all` and `gh issue list --state all`: nothing by Renovate. Issues are enabled in the repo.
- `renovate.json` still pointed at the folders from before 2026-12-21: `apps/flux`, `apps/system-upgrade` and `apps/minecraft`. That explains missing
  chart and k3s updates since then, not the silence since October.
- Whether the GitHub App is installed for this repo cannot be seen with the command line login used here.

## Cause
Unknown. Most likely the Renovate GitHub App is not installed on this repo, or it is paused.

## Fix
- `renovate.json`: the three paths corrected. Without that, the rule that keeps Minecraft from being updated did not work either.
- All own images (`ghcr.io/cecedabro/`) are left to Flux or to hand updates; Longhorn is blocked until
  [its incident](2026-12-24-longhorn-pods-on-tainted-nodes.md) is fixed.
- To do by the owner: check on https://github.com/apps/renovate that the app is installed for `cecedabro/homelab`.

## Verification
A "Dependency Dashboard" issue appears in the repo.

## Next time (quick check + fix)
No dashboard issue, or no update in it for two weeks: Renovate is not running. Check the app, then the paths in `renovate.json`.

## Prevention / follow-ups
- After moving folders, check the paths in `renovate.json`: added to the docs-health runbook (done).

## Recurrences
