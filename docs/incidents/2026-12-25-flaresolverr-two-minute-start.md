# FlareSolverr took two minutes to start behind the VPN gateway

- **Date noticed:** 2026-12-25
- **Status:** Fixed
- **Affected:** FlareSolverr, and so the indexers with a Cloudflare check
- **Noticed by:** Claude, while testing the move to the VPN gateway

## Symptom
After FlareSolverr moved behind the [VPN gateway](../../apps/platform/vpn-gateway/README.md) its port refused connections, while the pod was Ready.
The log stopped at `Launching web browser...`.

## Impact
About two minutes without FlareSolverr, during planned work.

## Investigation
- Log: `Launching web browser...` at 14:17:06, `Test successful!` at 14:19:20. The start on 2026-12-24 took 2 seconds (Loki).
- Two test pods without the network policy, with and without `PROXY_URL`: 3 seconds each. So the image and the variable are fine.
- `/app/utils.py`: the browser test at start opens Chromium without the proxy from `PROXY_URL`.

## Cause
That test browser tried the internet directly, which the new network policy blocks, and waited for its timeout. That it is this timeout follows from the
tests above; it was not traced inside Chromium. The pod had no readiness probe, so it counted as Ready before it listened.

## Fix
`https_proxy`, `http_proxy` and `no_proxy` in `apps/media/flaresolverr/deployment.yaml`, which Chromium reads itself, and a readiness probe on `/health`
(commit `b767863`).

## Verification
Start takes 3 seconds. A page opened through FlareSolverr says "You are connected to Mullvad".

## Next time (quick check + fix)
- `kubectl -n media logs -l app=flaresolverr`: stuck at `Launching web browser...` means that the browser has no way out.
- Check the gateway: `probe_success{job="probe-vpn-gateway"}`.

## Prevention / follow-ups
- done: readiness probe, alert `VpnGatewayDown`.

## Recurrences
