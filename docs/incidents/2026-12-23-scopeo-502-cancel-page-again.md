# Scopeo: Cloudflare "Bad gateway" after cancelling a request

- **Date noticed:** 2026-12-23 15:58
- **Status:** Fixed
- **Affected:** the cancel page of a request that was already cancelled; also the look of every Scopeo error page
- **Noticed by:** Cédric (screenshot, iPhone)

## Symptom
Cloudflare's page "Bad gateway, Error code 502, Host Error" on scopeo.cedricschippers.dev. Gone after leaving the page.

## Impact
Looked like the site was down. It was not, and the cancel (Dune: Part Two) had worked.

## Investigation
- Pod ready with 0 restarts, all health checks 200, no Scopeo error in the cloudflared logs, nodes Ready.
- Scopeo's log: `/requests?done=cancelled` at 15:57:31, then `GET /requests/40/remove` four times between 15:58:36
  and 15:59:19, each answered by Scopeo itself with 502, because Seerr said 404 for request 40.

## Cause
1. The cancel page was opened again after the request was gone (for example by going back). Scopeo treated
   "Seerr does not know this request" like "Seerr is broken".
2. Scopeo's own error page used status 502. Cloudflare replaces 502 pages from a site with its own.

## Fix
Scopeo 0.9.0: such a page leads to the requests list, and error pages use 503.

## Verification
Tests in the scopeo repo for both. After the rollout the live address `/requests/40/remove` leads to the list.

## Next time (quick check + fix)
`kubectl -n scopeo logs deploy/scopeo --timestamps | grep '" 50'`: a line there means Scopeo answered the error itself;
the line above it says why. No line: look at the pod and cloudflared.

## Prevention / follow-ups
- None.

## Recurrences
