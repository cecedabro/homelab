# Dewdrop Uncensored: web searches found nothing

- **Date noticed:** 2026-12-28, about 14:20
- **Status:** Mitigated
- **Affected:** web search through the VPN: Dewdrop's Uncensored profile and the assistant
- **Noticed by:** Claude, while checking a Dewdrop release

## Symptom
Every text search through `searxng` gave 0 results. Pictures were found. The same searches through `searxng-home` gave 20.

## Impact
No text results over the VPN, from an unknown moment until the fix. At home it worked, but on one engine only (Google CSE).

## Investigation
- Made-up searches with `format=json` list the engines that refuse (`unresponsive_engines`). VPN: Brave "too many requests", DuckDuckGo "access denied",
  Google CSE "too many requests". Home: Brave "HTTP error", DuckDuckGo "CAPTCHA".
- The VPN itself works: pages and pictures load through it.
- Other engines, asked one by one through the VPN: Yahoo 7 good results; Startpage, Qwant, Mojeek, Yep, Marginalia and Wikipedia none.
- Bing answers 10 results, but only on the first word: "best running shoes…" gives the town of Best. The same from home, and with a language set.

## Cause
The engines refuse the VPN's address, which it shares with many others. SearXNG has only a few general engines on by default, and all of them refused.

## Fix
Yahoo turned on in both copies (`engines` in `searxng.yaml` and `searxng-home.yaml`). Bing's text search stays off, because its answers would push out good ones.

## Verification
2026-12-28, from Dewdrop's pod after the change: four made-up searches over the VPN gave 7 good results each, in 0.7 to 2.7 seconds; from home 8 each (the most it asks for), in under a second.
Brave, DuckDuckGo and Google CSE still refuse the VPN's address.

## Next time (quick check + fix)
1. From Dewdrop's pod, ask `/search?q=test&format=json` and read `unresponsive_engines`.
2. All refused: ask single engines with `&engines=NAME`, look at the titles, not only the number, and turn on one that is good.

## Prevention / follow-ups
- Tell the user "the search engines refuse" instead of "nothing found": proposed.
