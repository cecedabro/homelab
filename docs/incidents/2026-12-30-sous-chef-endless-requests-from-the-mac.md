# Sous-chef: 2 to 8 requests a second from the Mac, and guests at home got "That is a lot at once"

- **Date noticed:** 2026-12-30 (it had been going on since about 2026-12-29 15:07)
- **Status:** Mitigated (it stopped; why the program did it is unknown)
- **Affected:** Sous-chef on the home address, guests at home
- **Noticed by:** Claude, while looking at the log and the limits

## Symptom
The home address of Sous-chef got 2 to 8 requests a second without a break, about 370,000 in total. Guests at home sometimes
got "That is a lot at once" (429).

## Impact
All guests at home share one address behind Traefik, so they share one limit (60 pages a minute), and this traffic used it up.
Signed-in people and the public address were not affected. The pod did not restart.

## Investigation
- The requests came from the Mac on the home network, not from the internet.
- First idea: a page in a Safari tab that loads itself again. Not confirmed.
- The UX chat followed the connection to the program behind it: the **Passwords app** of macOS.
- Sous-chef pull request 59 ("a page never keeps loading itself") is a precaution and not the fix: the pages were not the cause.

## Cause
The Passwords app on the Mac kept asking the home address. Why it did not stop is unknown.

## Fix
Nothing was changed on the cluster. The traffic stopped by itself, or because the app was closed: not known which.

## Verification
2026-12-30 16:56: 0.033 requests a second, which is the normal health check.

## Next time (quick check + fix)
1. `kubectl -n sous-chef logs deploy/sous-chef --since=1m | wc -l`: normal is a few lines, not hundreds.
2. On the Mac, `lsof -nP -iTCP | grep <address of Traefik>` shows which program has the connections.
3. Is it Passwords: quit it and open it again.

## Prevention / follow-ups
- A page that is refused stays on screen and does not load again (Sous-chef 0.15.0): done.
- An alert on many requests a second for one app: proposed.

## Recurrences
- None yet.
