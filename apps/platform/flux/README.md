# flux

## Purpose and URL
HelmRepositories, HelmReleases and Flux image automation (ImageRepository/ImagePolicy/ImageUpdateAutomation) for apps built in their own repos: which app follows what is in [gitops.md](../../../docs/architecture/gitops.md).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`: `helm-repositories.yaml`, `helmreleases.yaml`, `image-automation.yaml`. Flux itself lives in `clusters/homelab/flux-system`.

## Namespace and node pinning
`flux-system`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
Write deploy key `flux-system/homelab-git-write` (made by hand, not in OpenBao or git).

## Network policy
None.

## How to restart
Do not restart Flux casually; see [runbook](../../../docs/runbooks/change-with-flux.md).

## Dependencies
GitHub, ghcr.io.

## Known gotchas and incidents
`prune: false`; never `helm upgrade` an app listed here; changing sources or `prune` needs the owner's yes; image automation commits to main as fluxcdbot (pull before pushing). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n flux-system get kustomization,helmrelease` all `True`.
