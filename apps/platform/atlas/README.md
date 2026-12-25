# atlas

## Purpose and URL
Serves the homelab atlas, the interactive map of everything, at https://atlas.home.cedricschippers.dev (home network
and Tailscale only), behind Face ID or a password. The page is built by [scripts/atlas](../../../scripts/atlas/README.md).

## Owner area
Monitoring session (since 2026-12-25; [plan for the live version](../../../docs/atlas-live-plan.md)). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests, listed in `apps/kustomization.yaml`: one small Python server
(`app/server.py`) that checks the login and then serves the page. It uses Dewdrop's public image for its libraries only.
Python 3.13 no longer has `crypt`, which the password check needs: keep that in mind when changing the image.

## Namespace and node pinning
`atlas`, any node.

## Storage and backup group
Volume `atlas-data` (1 Gi, Longhorn) holds the passkeys (public keys only) and sessions (hashed). Lost it? Sign in with
the password and turn on Face ID again. The page is in ConfigMap `atlas-page`, **not in git**, because this repo is public. After a rebuild, run
`scripts/atlas/update.sh`.

## Secrets (OpenBao paths)
`monitoring/dashboard-login`: the same login as Prometheus and Longhorn, used for the first
sign-in and as a backup. After 8 wrong passwords in ten minutes it stops for a while; Face ID keeps working.

## Network policy
In `atlas.yaml`: only Traefik, Homepage and monitoring get in, nothing goes out.

## How to restart
`kubectl -n atlas delete pod -l app=atlas`. Also needed after a change in `app/`.

## Dependencies
Traefik, OpenBao (for the login).

## Known gotchas and incidents
A session ends after two hours without use, and after a day at most. Adding or removing a device needs a sign-in of at
most 15 minutes ago. Passkeys belong to the name `atlas.home.cedricschippers.dev`: another name means adding them again.
A new page shows up about a minute after `publish.sh`, without a restart. An error 500 after signing in means `atlas-page` is missing.
Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`curl https://atlas.home.cedricschippers.dev/api/me` returns 401, and the page opens after signing in.
Tests of the login: `apps/platform/atlas/tests/run.sh` (needs Docker).
