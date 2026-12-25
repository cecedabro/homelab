# scopeo

## Purpose and URL
Invite-only request portal for family on top of Seerr, with download progress: https://scopeo.cedricschippers.dev
(public through the Cloudflare tunnel, no Access policy; without a device cookie everyone sees a "this page is private" page).
Code: repo `cecedabro/scopeo`.

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests in this folder, listed in `apps/kustomization.yaml`, applied by Flux. Image tag pinned in
`app.yaml` and `cinema.yaml` (no image automation): to update, change both tags.
`cinema.yaml`: a daily job (05:40) that reads the film titles from the homepage of uitkijk.nl for the page `/uitkijk`.
It asks for one page a day, plus the page of a new film without a year, 5 seconds apart as their robots.txt asks.

## Namespace and node pinning
`scopeo` (restricted Pod Security). Not on `k3s-gpu-01`.

## Storage and backup group
Postgres 1 Gi on Longhorn (users, invites, devices, audit log). Losing it only means sending new invites.

## Secrets (OpenBao paths)
`secret/scopeo/app`: `SECRET_KEY`, `POSTGRES_PASSWORD`. Created by hand, not in git. Changing
`POSTGRES_PASSWORD` later does not change it inside an existing database.
`secret/scopeo/keys`: `RADARR_API_KEY`, `SONARR_API_KEY`, `SEERR_API_KEY`, by hand, only for cancelling requests and
deleting titles. Optional: without it those buttons are hidden. After a change: restart the pod.
Secret `scopeo-helper` (`HELPER_ASK_KEY`, `HELPER_SWITCH_KEY`, `HELPER_LOOKUP_KEY`): random, made by hand with kubectl, not in git or
OpenBao, for the film helper (administrators only). The same values are in namespace `assistant`. Lost: make new ones in both places. The helper
also needs its two addresses in `app.yaml`; without all of it the button is not there.

## Network policy
In from cloudflared and node probes, and on port 8001 from `scopeo-talk` in `assistant`; out also to `scopeo-talk` and `scopeo-copies` there; out to DNS, its database, Seerr, Radarr and Sonarr only (`networkpolicy.yaml`, whose node list lacks
worker-03/04; the daily job may also reach the internet over HTTPS, `cinema.yaml`), plus `apps/platform/network-policies/scopeo-seerr.yaml` in `media`.

## How to restart
`kubectl -n scopeo delete pod -l app.kubernetes.io/name=scopeo`

## Dependencies
Seerr (login and all data), the Cloudflare tunnel, OpenBao and External Secrets.

## Known gotchas and incidents
Rate limits trust `CF-Connecting-IP`, so only cloudflared may reach the pod. Admin only from the command line:
`kubectl -n scopeo exec deploy/scopeo -- python -m app.cli invite-create <jellyfin-username>`
(also `invite-list`, `device-list`, `device-revoke`, `user-disable`, `stats`, `audit`, and `history [title]`:
every step of a request and its download).

## How to verify it works
Pod ready; the public address shows the "private" page (HTTP 404 is normal); an invite link leads to the sign-in page; after sign-in
Discover shows posters.
