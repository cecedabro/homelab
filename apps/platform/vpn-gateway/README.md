# vpn-gateway

## Purpose and URL
A way out through Mullvad for chosen apps, so that websites see Mullvad's address and not the home address. An HTTP proxy, cluster-internal
only: `http://vpn-gateway.vpn-gateway.svc.cluster.local:8888`. **Prepared on 2026-12-25, not started yet (`replicas: 0`), no app uses it.**

Meant for: Prowlarr, FlareSolverr, Bazarr, SearXNG, Dewdrop, the assistant's web reader. Not for torrents: qBittorrent has its own VPN next to it.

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

## How to start it (first time)
1. Owner: make a new device in the Mullvad account (WireGuard configuration, Netherlands). `PrivateKey` and the IPv4 `Address` (with `/32`) go into
   OpenBao at `vpn-gateway/mullvad`.
2. List `externalsecret.yaml` in `kustomization.yaml`, take its line out of `scripts/unlisted-manifests.txt`, push, and check `SecretSynced`.
3. `replicas: 1`, push, and check as described at the bottom. Add an alert for a gateway that is down.
4. Move one app at a time: set the proxy, test, then take the public internet out of that app's network policy, so that it cannot
   fall back to the home address.

| App | Where the proxy is set |
|---|---|
| SearXNG | `outgoing.proxies` in `settings.yml` |
| FlareSolverr | variable `PROXY_URL` |
| Prowlarr, Bazarr | in the app's own settings (not in git); leave local addresses out of the proxy |
| Dewdrop, web reader | `HTTPS_PROXY`, `HTTP_PROXY` and `NO_PROXY` (httpx reads them). They look a name up themselves first, to refuse home addresses, so that lookup still leaves from home |

Prowlarr and FlareSolverr move together: a Cloudflare pass only works from the address that got it.

## How to restart
`kubectl -n vpn-gateway delete pod -l app=vpn-gateway` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Mullvad, OpenBao (at the first sync).

## Known gotchas and incidents
- VPN down: the apps get a timeout, not the home address. In a test the health check still said "healthy" more than a minute later, so do not use it as the only sign.
- Some search engines and indexers block VPN addresses.
- Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
From an allowed pod: `curl -x http://vpn-gateway.vpn-gateway.svc.cluster.local:8888 https://am.i.mullvad.net/connected` says it is Mullvad. Through the same
proxy an address inside the cluster must fail.
