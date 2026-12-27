# Sous-chef: the kitchen page gave "500" after the update to 0.8.0

- **Date noticed:** 2026-12-27, about 23:35
- **Status:** Fixed
- **Affected:** Sous-chef on the homelab, only the first page (the kitchen)
- **Noticed by:** Claude, in the check right after the release

## Symptom
`/` answered 500 three times in a row. `/cook`, `/me`, `/learn`, `/week`, `/elements` and a recipe answered 200. The pod was Running and ready.

## Impact
The kitchen page did not open between the start of 0.8.0 (pushed 23:33) and the way back to 0.7.0 (pushed 23:35), a few minutes. No data was lost or changed.

## Investigation
- No earlier case in this folder for this app.
- Pod log: `AttributeError: 'str' object has no attribute 'get'` in `look()` of `app/pages/kitchen.py`.
- Names and types of the settings in the live database, without the values: `look str`. All others have the type that the code expects.
- `git show v0.5.0:app/pages/settings.py`: `kitchen.set('look', form['look'])`, the art style.

## Cause
Up to 0.5.0 the setting `look` held the art style, a word. 0.6.0 dropped that choice but the word stayed in the database. 0.8.0 used the same name for the view of the kitchen, a dictionary.
The check with an old kitchen before the release did not catch it: that kitchen was made with 0.7.0 and never had this setting.

## Fix
- Back to 0.7.0 first (image tag in `apps/projects/sous-chef/app.yaml`).
- 0.8.1 keeps the view in `kitchen_view` (cecedabro/sous-chef pull request 14). The old word stays where it is; nothing reads it.
- Change rows: see `docs/changes/changes-2026-12.md`, Sous-chef 0.8.0 and 0.8.1.

## Verification
The same check on 0.8.1: every page above answers 200, the kitchen page too.

## Next time (quick check + fix)
1. `curl -s -o /dev/null -w '%{http_code}' https://sous-chef.home.cedricschippers.dev/` gives 500 while the pod is ready.
2. `kubectl logs -n sous-chef <pod> --tail=200`: which setting or table is in the error.
3. Set the image tag back to the version before and push. The kitchen data works with both.

## Prevention / follow-ups
- Done: `tests/test_old_settings.py` opens every page with settings of old versions; it fails on 0.8.0.
- Proposed: the health check of the app opens the kitchen page, so that a version that fails there never replaces the old one.

## Recurrences
