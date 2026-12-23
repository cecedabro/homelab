# homepage

## Purpose and URL
Dashboard with a status dot per app, https://home.cedricschippers.dev (PWA icons in `pwa/`).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here.

## Namespace and node pinning
`homepage`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None in git. Made by hand: ConfigMap `homepage-links`, for addresses with the Tailscale name in them (key `terminal`):
`kubectl -n homepage create configmap homepage-links --from-literal=terminal=https://homelab-terminal.<tailnet>.ts.net`

## Network policy
`apps/platform/network-policies/homepage.yaml`.

## How to restart
`kubectl -n homepage rollout restart deploy/homepage` (Helm release managed by Flux)

## Dependencies
Every app tile points at a service.

## Known gotchas and incidents
New app means a new tile in `values.yaml`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Open the page; dots are green.
