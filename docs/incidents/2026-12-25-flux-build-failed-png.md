# Flux could not build any app: a ConfigMap used .png files

- **Date noticed:** 2026-12-25
- **Status:** Fixed
- **Affected:** updates of all apps under `apps/` for a few minutes. Nothing stopped running
- **Noticed by:** Claude, checking the rollout of the new atlas

## Symptom
`kubectl -n flux-system get kustomization apps`: `kustomize build failed ... open .../apps/platform/atlas/app/icon-180.png: no such file or directory`.
The new atlas pod did not come.

## Impact
Between commit `2e382bc` and `90071c9` no change in `apps/` could go live. Running apps were not touched.

## Investigation
- The files were in git, and `kubectl kustomize` and `scripts/check.sh` were fine on the Mac.
- Flux makes its own copy of the repo, and by default leaves out images and archives (`.png`, `.jpg`, `.gif`, `.zip`, `.tar.gz` and a few more).

## Cause
`configMapGenerator` in `apps/platform/atlas/kustomization.yaml` pointed at three `.png` icons, which are not in Flux's copy.
`apps/` is one Kustomization, so one broken folder stops all of them.

## Fix
The icons are stored without an extension (`app/icon-180`), and `server.py` serves them as `/icon-180.png`.

## Verification
`apps` is `Applied revision: main@sha1:90071c9...`, the new pod runs, `/icon-180.png` answers 200.

## Next time (quick check + fix)
1. A change does not go live: `kubectl -n flux-system get kustomization apps`.
2. "no such file" for a file that is in git: look at its extension, and rename it.

## Prevention / follow-ups
- done: `scripts/check_repo.py` refuses such files in a `configMapGenerator`.

## Recurrences
- (none yet)
