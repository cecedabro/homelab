# atlas

## Purpose and URL
Serves the homelab atlas, the interactive map of everything, at https://atlas.home.cedricschippers.dev (home network
and Tailscale only). The page is built by [scripts/atlas](../../../scripts/atlas/README.md).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests, listed in `apps/kustomization.yaml`: one small nginx.

## Namespace and node pinning
`atlas`, any node.

## Storage and backup group
No volume. The page is in ConfigMap `atlas-page`, **not in git**, because this repo is public. After a rebuild, run
`scripts/atlas/update.sh`.

## Secrets (OpenBao paths)
`monitoring/dashboard-login`: the same login as Prometheus and Longhorn.

## Network policy
In `atlas.yaml`: only Traefik, Homepage and monitoring get in, nothing goes out.

## How to restart
`kubectl -n atlas delete pod -l app=atlas`

## Dependencies
Traefik, OpenBao (for the login).

## Known gotchas and incidents
A new page shows up about a minute after `publish.sh`, without a restart. A 404 means `atlas-page` is missing.
Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`curl -I https://atlas.home.cedricschippers.dev` returns 401 (login), and the page opens after logging in.
