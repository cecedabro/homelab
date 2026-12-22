# Scopeo crash-looped on its first deploy (database migration could not import the app)

- **Date noticed:** 2026-12-22
- **Status:** Fixed
- **Affected:** Scopeo only (first deploy, no users yet)
- **Noticed by:** Claude check right after the deploy

## Symptom
Pod `scopeo` in `CrashLoopBackOff`; log: `ModuleNotFoundError: No module named 'app'` from `/srv/migrations/env.py`.

## Impact
Scopeo never started. Nobody could use it yet; nothing else was affected.

## Investigation
ExternalSecrets `SecretSynced`, database pod Running: not secrets or database. `logs --previous` showed the
traceback in `alembic upgrade head`, run by the entrypoint.

## Cause
`alembic.ini` had no `prepend_sys_path`, so the `alembic` command in the image could not import `app`. Tests ran
from the repo, where the path is already there, and CI built the image only on a tag and never started it.

## Fix
`cecedabro/scopeo`: `prepend_sys_path = .` in `alembic.ini`, release `v0.2.1`; here the image tag in
`apps/projects/scopeo/app.yaml`.

## Verification
New CI job `smoke` boots the image (read-only) against a real Postgres and checks `/healthz`: passed. In the
cluster: see the change log row for this day.

## Next time (quick check + fix)
`kubectl -n scopeo logs deploy/scopeo --previous`. An import error at start is an image bug: fix in the app
repo, release a new tag, change the tag here.

## Prevention / follow-ups
CI boots the image on every push (done).

## Recurrences
