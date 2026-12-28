# flaresolverr

## Purpose and URL
Solves Cloudflare challenges for Prowlarr indexers. Internal only.

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `deployment.yaml`, image pinned by digest.

## Namespace and node pinning
`media`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
`apps/platform/network-policies/media.yaml`, and `egress-media.yaml`: public websites only, from the home address. Keep it on the
same way out as Prowlarr: a Cloudflare pass only works from the address that got it.

## How to restart
`kubectl -n media delete pod -l app=flaresolverr` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
Prowlarr uses it (LB 192.168.50.109).

## Known gotchas and incidents
Pinned to v3.5.2 on purpose. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n media get pods -l app=flaresolverr`; Prowlarr indexer test passes.
