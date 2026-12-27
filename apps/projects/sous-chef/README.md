# sous-chef

## Purpose and URL
Cédric's kitchen app: what is in the house, what to cook with it, a food encyclopedia. https://sous-chef.home.cedricschippers.dev,
home network and Tailscale only. Code: repo `cecedabro/sous-chef`.

## Owner area
sous-chef (own chat). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests in this folder, listed in `apps/kustomization.yaml`, applied by Flux. Image tag pinned in `app.yaml`
(no image automation). To update: push a tag `vX.Y.Z` in the app repo, wait for its CI, then change the tag here.

## Namespace and node pinning
`sous-chef` (restricted Pod Security). Not on `k3s-gpu-01`.

## Storage and backup group
`sous-chef-data`, 1 Gi on Longhorn: one SQLite file with stock, meals and allergies. In the nightly backup (default group).
The recipes and the encyclopedia are inside the image.

## Secrets (OpenBao paths)
None.

## Network policy
`networkpolicy.yaml`: in from Traefik, Homepage, monitoring and node probes; out to nothing, not even DNS. The AI helper is not
connected; connecting it needs a key in OpenBao, `ai.yaml` and a rule to the model gateway.

## How to restart
`kubectl -n sous-chef delete pod -l app.kubernetes.io/name=sous-chef`

## Dependencies
Traefik and Longhorn.

## Known gotchas and incidents
**No login:** everybody on the home network can open and change it. It answers only to the name in `SOUS_CHEF_HOSTS`; another name
gives 403. Never put it on the tunnel like this. `Recreate`: a new version means a short time without the page.

## How to verify it works
Pod ready, the page opens, Homepage dot green. `/healthz` says `ok`.
