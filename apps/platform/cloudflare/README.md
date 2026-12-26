# cloudflare

## Purpose and URL
cloudflared tunnel connectors: the only way in from the internet (all public names: [network.md](../../../docs/architecture/network.md)). It dials out, so no port is open at home.

## Owner area
main infrastructure (owner approval for any change). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `deployment.yaml` (2 replicas, pinned version), `externalsecret.yaml`.

## Namespace and node pinning
`cloudflare`; not pinned.

## Storage and backup group
None.

## Secrets (OpenBao paths)
OpenBao `cloudflare/cloudflared-token` -> `TUNNEL_TOKEN`.

## Network policy
`apps/platform/network-policies/cloudflare.yaml`.

## How to restart
Delete one pod, wait until it is back, then the other: `kubectl -n cloudflare delete pod <pod>` (plain manifest).

## Dependencies
Cloudflare account, OpenBao.

## Known gotchas and incidents
`/home-ca/ca.crt` is the homelab's own certificate authority ([tls-front](../tls-front/README.md)), for routes to `https` addresses inside; the pod reads it at start.
Cloudflare tunnel, Access and public hostnames need the owner's yes. Secret is read only at start. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Cloudflare dashboard shows the tunnel healthy; `https://ruilingen.app` answers.
