# vpn-gateway

## Purpose and URL
A way out through Mullvad for chosen apps, so that websites see Mullvad's address and not the home address. An HTTP proxy, cluster-internal
only: `http://vpn-gateway.vpn-gateway.svc.cluster.local:8888`. Live since 2026-12-25.

Used by: Prowlarr, FlareSolverr, Bazarr, SearXNG, Dewdrop and its browser for Uncensored, the assistant's web reader. Not for torrents: qBittorrent has its own VPN next to it.

## Owner area
platform (protected: owner's yes for any change). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests, Kustomization folder listed in `apps/kustomization.yaml`, applied by Flux. Image pinned, the same build as next to qBittorrent.

## Namespace and node pinning
`vpn-gateway`, not pinned to a node. The namespace allows privileged pods, because gluetun needs `NET_ADMIN` and `/dev/net/tun`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
`vpn-gateway/mullvad` with `WIREGUARD_PRIVATE_KEY` and `WIREGUARD_ADDRESSES` (made by the owner). A Mullvad device of its own: never the key
of qBittorrent, two pods with one key disturb each other.

## Network policy
`networkpolicy.yaml`. In: only the six apps, port 8888. Out: only WireGuard (UDP 51820) to the internet. The second rule also matters for
safety: gluetun's proxy can reach pods on its own node, tested on 2026-12-25, and the policy stops that. Never remove it.

## Which app sets the proxy where
Dewdrop uses it only for its Uncensored profile and can also go out directly; its own code keeps the two apart (`chat/coder/webroute.py`).
The others have no other way out: their network policy allows DNS, what they need inside the cluster, and this gateway.

| App | Proxy | Policy |
|---|---|---|
| SearXNG | `outgoing.proxies` in `settings.yml`, `HTTPS_PROXY` for the lists it fetches at start | its own folder |
| Dewdrop's browser for Uncensored (`browser-vpn`) | `VPN_PROXY_URL` | Dewdrop's folder; no other way out |
| Dewdrop, Uncensored only | `VPN_PROXY_URL`, and `VPN_SEARXNG_URL` for searching | its own folder, public web also allowed |
| The assistant's `web` | `HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY` | its own folder |
| FlareSolverr | `PROXY_URL`; `https_proxy` for the test browser at start | `network-policies/media-vpn-only.yaml` |
| Bazarr | `HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY` | the same |
| Prowlarr | **by hand, not in git**: Settings > General > Proxy, HTTP, this address, port 8888, ignored addresses `*.svc.cluster.local` and the LAN addresses of FlareSolverr, Sonarr, Radarr and Readarr | the same |

Add an app: allow it in `networkpolicy.yaml`, set its proxy, test, then take the public internet out of its own policy. Prowlarr and
FlareSolverr stay together: a Cloudflare pass only works from the address that got it.

## How to restart
`kubectl -n vpn-gateway delete pod -l app=vpn-gateway` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Mullvad, OpenBao (at the first sync). Alert `VpnGatewayDown`: Mullvad's own test page, asked through the gateway every minute.

## Known gotchas and incidents
- VPN down: the apps get a timeout, not the home address. In a test the health check still said "healthy" more than a minute later, so do not use it as the only sign.
- Some sites refuse VPN addresses. Seen on 2026-12-25: 1337x (its Cloudflare check is solved from home, never through the VPN).
  Wikipedia and the PubMed website refuse Dewdrop on both ways, so that is not the VPN
  ([incident](../../../docs/incidents/2026-12-25-dewdrop-wikipedia-403.md)).
- The web reader looks a site name up itself first, to refuse home addresses. That lookup still leaves from home; the visit does not. Dewdrop's Uncensored does no lookup.
- An app that ignores its proxy hangs or fails, it does not leak ([FlareSolverr](../../../docs/incidents/2026-12-25-flaresolverr-two-minute-start.md)).
- Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
From an allowed pod: `curl -x http://vpn-gateway.vpn-gateway.svc.cluster.local:8888 https://am.i.mullvad.net/connected` says it is Mullvad. Through the same
proxy an address inside the cluster must fail.
