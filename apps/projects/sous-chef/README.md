# sous-chef

## Purpose and URL
Cédric's kitchen app: what is in the house, what to cook with it, a food encyclopedia. https://sous-chef.home.cedricschippers.dev,
home network and Tailscale. Ready for the public name `sous-chef.cedricschippers.dev`; the route in Cloudflare is made by hand by the owner. Code: repo `cecedabro/sous-chef`.

## Owner area
sous-chef (own chat). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests in this folder, listed in `apps/kustomization.yaml`, applied by Flux. Image tag pinned in `app.yaml`
(no image automation). To update: push a tag `vX.Y.Z` in the app repo, wait for its CI, then change the tag here.

## Namespace and node pinning
`sous-chef` (restricted Pod Security). Not on `k3s-gpu-01`.

## Storage and backup group
`sous-chef-data`, 1 Gi on Longhorn: `accounts.db` (only hashes of passwords) and `kitchens/`, one SQLite file per person. In the nightly backup (default group).
The recipes and the encyclopedia are inside the image.

## Secrets (OpenBao paths)
None.

## Network policy
`networkpolicy.yaml`: in from Traefik, cloudflared, Homepage, monitoring and node probes; out to nothing, not even DNS. The AI helper is not
connected; connecting it needs a key in OpenBao, `ai.yaml` and a rule to the model gateway.

## How to restart
`kubectl -n sous-chef delete pod -l app.kubernetes.io/name=sous-chef`

## Dependencies
Traefik and Longhorn.

## Known gotchas and incidents
**Login:** its own accounts, by invite of the owner; guests only read. The owner is made once in the pod with
`python -m app.owner NAME`; a forgotten password: `python -m app.owner --password NAME`. It answers only to the names in
`SOUS_CHEF_HOSTS`; another name gives 403. **Public name:** since 2026-12-29 everything here is ready; the route in the tunnel is
`sous-chef.cedricschippers.dev` to `http://sous-chef.sous-chef.svc.cluster.local:80`, no Access policy. Invite links carry the public name
(`SOUS_CHEF_PUBLIC`), so they work only once that route is there. The app believes `Cf-Connecting-IP`: only cloudflared may bring it, Traefik takes it out. The old `kitchen.db` from before the accounts stays on the volume; it is not used. `Recreate`: a new version means a short time without the page.

## How to verify it works
Pod ready, the page opens, Homepage dot green. `/healthz` says `ok`.
