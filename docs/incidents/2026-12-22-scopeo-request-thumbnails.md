# Scopeo: posters on "Your requests" are stretched and nearly invisible

- **Date noticed:** 2026-12-22
- **Status:** Fixed
- **Affected:** Scopeo 0.2.0 to 0.2.2, the `/requests` page, all users
- **Noticed by:** Claude check, while making screenshots for a user guide

## Symptom
The small poster next to each request shows as an empty box.

## Impact
Cosmetic only. Titles, status and progress bars are correct.

## Investigation
The rendered HTML holds an `<img>` with `width="342" height="513"` inside `.thumb`. `style.css` sizes `.poster img` but has
no rule for `.thumb img`, so only `max-width: 100%` applies: the image keeps its 513 px height in a 56 px wide box.
Reproduced with a local render, and seen on the live site by Cédric on 2026-12-23.

## Cause
Missing CSS rule.

## Fix
Released in Scopeo 0.3.0 (2026-12-23). In `cecedabro/scopeo` `app/static/style.css`:
`.thumb img { width: 100%; height: 100%; object-fit: cover; }`.

## Verification
With that rule added to a local render, both posters show in full.

## Next time (quick check + fix)
Empty or stretched image: check that its container class has an `img` sizing rule in `style.css`.

## Prevention / follow-ups
A screenshot check of the pages with posters after styling changes: proposed.

## Recurrences
