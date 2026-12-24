# hva

## Purpose and URL
Portfolio site database secret and NetworkPolicy; the app is deployed from the portfolio repo.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Only `externalsecret-portfolio-db.yaml` and `networkpolicy-portfolio-db.yaml` live here.

## Namespace and node pinning
`hva` (and `portfolio`).

## Storage and backup group
Postgres 15 (`hva/portfolio-db`), deployed from the portfolio repo, not by Flux.

## Secrets (OpenBao paths)
OpenBao `hva/portfolio-db-secret`.

## Network policy
`networkpolicy-portfolio-db.yaml`, `apps/platform/network-policies/hva.yaml`, `portfolio.yaml`.

## How to restart
Portfolio repo deployment; see its docs.

## Dependencies
Cloudflare tunnel for the public site.

## Known gotchas and incidents
Public site: changes to exposure need the owner's yes. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
https://cedricschippers.dev and https://hva-portfolio.cedricschippers.dev answer.
