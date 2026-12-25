# Dewdrop cannot open Wikipedia or the PubMed website (403)

- **Date noticed:** 2026-12-25
- **Status:** Open (PubMed solved, Wikipedia not)
- **Affected:** Dewdrop's page reader, all profiles. The PubMed search service works
- **Noticed by:** Claude, while testing the VPN gateway

## Symptom
Opening `en.wikipedia.org` or `pubmed.ncbi.nlm.nih.gov` gives 403. Wikipedia answers "Please respect our robot policy".

## Impact
Dewdrop cannot read these pages. Search results and their short texts still come in. Since when is unknown.

## Investigation
- First conclusion, wrong: "the VPN is refused". It compared Dewdrop's Python client (httpx) through the VPN with curl from home.
- The same client on both ways: httpx gets 403 from home and through the VPN, curl gets 200 on both, with the same User-Agent.
- Ruled out: the User-Agent (also 403 with curl's), compression, HTTP/1.1 against HTTP/2 (curl works with both).

## Cause
These sites refuse the Python client itself, not the address. Hypothesis: they recognise how it sets up the connection. Not proven.

## Fix
PubMed: articles now come from the PubMed service instead of the website (local-ai-agent, branch `dewdrop-privacy`; live once merged).
Wikipedia: open. Its robot policy asks for a contact address, and the owner chooses which one. Then: use Wikipedia's own API in the way its robot policy asks, Not by posing as
a browser.

## Verification
Open.

## Next time (quick check + fix)
- Compare one program on two ways, not two programs: run the same httpx request in the Dewdrop pod with and without the proxy.

## Prevention / follow-ups
- A readable message in Dewdrop when a site refuses it: in the same change.

## Recurrences
