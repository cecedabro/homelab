# Film helper in Scopeo: said that films could not be added

- **Date noticed:** 2026-12-26
- **Status:** Fixed (a real request through the helper is still to be confirmed)
- **Affected:** Scopeo's film helper (0.12.0 and 0.13.0), for the admin only
- **Noticed by:** Cédric

## Symptom
Asked for three good French films from the 60s, the helper named good ones, but said they were not available to be
added. Searching for the same films in Scopeo found them, with a normal request button.

## Impact
Wrong answer only. Requesting films by hand kept working.

## Investigation
- Seerr, asked read-only for French films from 1960 to 1969: 73 results. So the films can be found and requested.
- The text that the helper gives the model said "not here yet" for a film outside the library, and that the helper has
  no button to add films. Nothing said that the person can request it.
- The helper's film search had no language or years, so the model named films from memory.

## Cause
The helper's own wording. The model turned "not here yet" plus "no button" into "cannot be added".

## Fix
- Every film now comes with one of three conclusions: it is here, it is on its way, or it can be added.
- The film search takes language, years, genre and "best".
- The helper can add films to the person's own requests when they plainly ask (local-ai-agent PR 101, scopeo PR 6).
- Live with Scopeo 0.14.0, change row `2026-12-26-4`.

## Verification
The same question to the real model with made-up films, before the release: French films from the 60s, called "can be
added", and added only when asked. Automatic tests cover the three conclusions.

## Next time (quick check + fix)
1. Search the film in Scopeo. Found with a request button: the helper is wrong, not Seerr.
2. `kubectl -n assistant logs deploy/scopeo-talk` and `kubectl -n scopeo logs deploy/scopeo` for errors.
3. No errors: it is the wording. Add the question to `assistant/scopeo/tests/try_model.py` (local-ai-agent) and change the text there.

## Prevention / follow-ups
- Questions about adding are in `try_model.py`: done.
- One real request through the helper with Cédric's login: open.

## Recurrences
