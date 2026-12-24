# Renovate never opened an update PR

- **Date noticed:** 2026-12-24
- **Status:** Open (settings repaired and tested; the owner switches the app out of Silent mode)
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
- The app is installed: GitHub made a `renovate` check suite on commits since at least 2026-10-31
  (`gh api repos/cecedabro/homelab/commits/<sha>/check-suites`), always with 0 runs.
- Renovate 45.50.1 as a dry run on the public repo (`--platform=local --dry-run=lookup`): `renovate.json` is valid and it finds updates for charts and
  images. k3s and GitHub Actions were not looked up, because that needs a GitHub token, which the hosted app has.

## Cause
Very likely Silent mode, not yet confirmed in the Mend portal: when the app is installed for "All repositories", it only looks
and makes no PRs and no issues ([Renovate docs](https://docs.renovatebot.com/mend-hosted/hosted-apps-config/)). That fits everything above.

## Fix
- `renovate.json`: the three paths corrected. Without that, the rule that keeps Minecraft from being updated did not work either.
- All own images (`ghcr.io/cecedabro/`) are left to Flux or to hand updates; Longhorn is blocked until
  [its incident](2026-12-24-longhorn-pods-on-tainted-nodes.md) is fixed.
- Ruilingen and the torrent/VPN pod got their own groups that wait for a tick on the dashboard, so they never ride along in a PR for other apps.
- To do by the owner: sign in on https://developer.mend.io with GitHub, open `cecedabro/homelab`, Settings, and change Silent to Interactive.

## Verification
A "Dependency Dashboard" issue appears in the repo.

## Next time (quick check + fix)
No dashboard issue, or no update in it for two weeks: Renovate is not running. Check Silent/Interactive in the Mend portal, then the paths in `renovate.json`.

## Prevention / follow-ups
- After moving folders, check the paths in `renovate.json`: added to the docs-health runbook (done).

## Recurrences
