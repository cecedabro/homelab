# Assistant: every web search failed after the VPN gateway

- **Date noticed:** 2026-12-26, about 00:20
- **Status:** Fixed
- **Affected:** web search in the assistant's tab of the homelab terminal (Cédric)
- **Noticed by:** Claude, while testing web search for the film helper with the real model

## Symptom
The tool `web_search` answered within 0.1 seconds with "the search engine did not answer". The model then said that it found nothing.

## Impact
No web search in the assistant from 2026-12-25 14:13 until the fix, about 10 hours. Dewdrop was not affected.

## Investigation
- SearXNG was up and its log showed nothing at that time, so the question never arrived there.
- Network rules: `searxng-from-assistant-web` allows the pod, and from inside the pod
  `http://searxng.searxng.svc.cluster.local:8080/search` answered 200 with results. So not the rules, and not SearXNG.
- The same address in its short form, `http://searxng.searxng:8080`, answered 500 "server error".
- Log of the VPN gateway: `dial tcp: lookup searxng.searxng on 127.0.0.1:53: no such host`.

## Cause
Commit `32d72e4` sent the web part's traffic through the VPN gateway, except names that end in `.svc.cluster.local` (`NO_PROXY`). The program's
own default for the search engine is the short name `searxng.searxng`, which does not end in that. So the search went to the gateway, which
does not know names inside the cluster.

## Fix
`SEARXNG_URL` with the full name in `apps/projects/assistant/web.yaml`. The default in the code (local-ai-agent) becomes the full name too.

## Verification
The same call to `web_search` gives pages again (see the change log row).

## Next time (quick check + fix)
A program behind the VPN gateway cannot reach something inside the cluster:
1. `kubectl -n vpn-gateway logs deploy/vpn-gateway --all-containers | grep "no such host"` shows a name from inside the cluster.
2. Use the full name, ending in `.svc.cluster.local`, in that program's settings.

## Prevention / follow-ups
- Default in the code changed to the full name: done in local-ai-agent, with the next image.
- After putting a program behind the gateway, also test what it does inside the cluster: proposed.
- The gateway writes the address of a failed request in its log, search words included. After this fix no searches go there: done.

## Recurrences
