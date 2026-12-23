# Scopeo: black "S" instead of the purple icon on an iPhone home screen

- **Date noticed:** 2026-12-23 15:05
- **Status:** Mitigated (fixed on the server, not yet confirmed on an iPhone)
- **Affected:** the Scopeo home screen icon on iPhones
- **Noticed by:** Cédric ("it was the nice purple play button but now its a black S")

## Symptom
The home screen icon is a black square with an S.

## Impact
Looks only.

## Investigation
- The icon file did not change (one commit since it exists, b4d5694); `GET /static/icon.png` answers 200 without a cookie.
- iOS draws the first letter of the name itself when it finds no icon.
- `/apple-touch-icon.png` and `/apple-touch-icon-precomposed.png`, which iPhones also try, answered 404 (the
  locked page), and so did `HEAD /static/icon.png`.
- The locked page did not mention an icon at all, so a home screen icon made from it always becomes a letter.

## Cause
Most likely one of those two gaps. Which one it was on this phone is not known: the pod's log of that moment was
gone after the update to 0.6.2, and the site was also away for some seconds during each update that day.

## Fix
Scopeo 0.7.0: the icon also answers on the two fixed names and to HEAD, and the locked page points to it.

## Verification
All three addresses answer 200 `image/png` without a cookie (also a test in the scopeo repo). An existing home
screen icon does not change by itself: remove it and add it again.

## Next time (quick check + fix)
`curl -sI https://scopeo.cedricschippers.dev/apple-touch-icon.png` must say 200 and image/png.

## Prevention / follow-ups
- Test for the icon addresses: done.

## Recurrences
