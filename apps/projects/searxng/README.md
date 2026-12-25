# searxng

## Purpose and URL
Private search engine, so that Dewdrop can search the web. Cluster-internal: no URL.

## Owner area
agents (peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `searxng.yaml`, `namespace.yaml`.

## Namespace and node pinning
`searxng`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None. Secret `searxng` (`SEARXNG_SECRET`) is made by hand, not in git.

## Network policy
In `searxng.yaml`: only Dewdrop may connect; out only to DNS and the [VPN gateway](../../platform/vpn-gateway/README.md). The node list lacks worker-03/04 ([open-followups](../../../docs/open-followups.md)).

## How to restart
`kubectl -n searxng delete pod -l app=searxng` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Internet. Used by dewdrop.

## Known gotchas and incidents
Image pinned by tag. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n searxng get pods`.
