# cert-manager

## Purpose and URL
Issues the wildcard Let's Encrypt certificate `*.home.cedricschippers.dev` (DNS-01 on Cloudflare).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `clusterissuers.yaml`, `externalsecret-cloudflare.yaml`.

## Namespace and node pinning
`cert-manager`; not pinned.

## Storage and backup group
None.

## Secrets (OpenBao paths)
OpenBao `cert-manager/cloudflare` (token with Zone DNS:Edit only) -> Secret `cloudflare-api-token`.

## Network policy
None.

## How to restart
`kubectl -n cert-manager rollout restart deploy/cert-manager` (Helm release managed by Flux)

## Dependencies
Cloudflare DNS, OpenBao, External Secrets.

## Known gotchas and incidents
Cloudflare and DNS changes need the owner's yes. The certificate itself is `apps/platform/traefik/home-certificate.yaml`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl get certificate -A` is `True`; https names work without warnings.
