# searxng

## Purpose and URL
Private search engine, so that Dewdrop and the assistant can search the web. Cluster-internal: no URL. Two copies: `searxng` goes out
through the VPN gateway, `searxng-home` from the home address (Dewdrop's General and Clear Source).

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `searxng.yaml`, `searxng-home.yaml`, `namespace.yaml`.

## Namespace and node pinning
`searxng`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None. Secret `searxng` (`SEARXNG_SECRET`) is made by hand, not in git.

## Network policy
Dewdrop connects over TLS on 8443 only ([tls-front](../../platform/tls-front/README.md)). `searxng`: Dewdrop and the assistant's web reader may connect; out only to DNS and the [VPN gateway](../../platform/vpn-gateway/README.md).

## How to restart
`kubectl -n searxng delete pod -l app=searxng` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Internet. Used by dewdrop.

## Known gotchas and incidents
`sitecustomize.py` (in both ConfigMaps) keeps search words out of the logs. A change of it needs a pod restart.
Image pinned by tag. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n searxng get pods`.
