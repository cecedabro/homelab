# GitOps: Flux and Renovate

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## GitOps: Flux and Renovate

```
 you edit a values.yaml / manifest ─┐
 Renovate opens a version-bump PR ──┤
 Flux writes a new image version ───┼─► GitHub main ──(Flux polls every minute)──► cluster
                                    │
 clusters/homelab/         Flux itself + Kustomization "apps"
 apps/kustomization.yaml   the list of what Flux applies: plain manifests + 20 HelmReleases
 apps/platform/flux/       HelmRepositories + HelmReleases (values = each app's values.yaml, via ConfigMaps)
```
**Why GitOps:** git shows what should run, who changed it and how to go back; a rebuild starts from this repo.

- **Flux v2** (namespace `flux-system`) reads this public repo without credentials and
  applies `apps/kustomization.yaml`. Helm apps are `HelmRelease`s that took over the releases
  that used to be installed by hand (no reinstall, no restarts).
- `prune: false` on the `apps` Kustomization: deleting a file from git does not delete
  the object ([why](../decisions/0004-flux-prune-false.md)). Helm drift detection is off: hand patches on Helm-managed
  objects survive.
- **k3s upgrades**: system-upgrade-controller (`apps/platform/system-upgrade`) with Plans pinned to the
  cluster's k3s version; Renovate proposes the bump, and the upgrade only runs on nodes you label
  `homelab/k3s-upgrade=allowed` (see [../runbooks/upgrade-k3s-and-os.md](../runbooks/upgrade-k3s-and-os.md)).
- **Renovate** (`renovate.json`) watches HelmRelease chart versions, the Flux install manifest
  and container images in manifests/values, and opens PRs on Saturdays. Major versions wait for
  approval on the Dependency Dashboard issue; Minecraft, own images and (for now) Longhorn are excluded. **It has not opened any PR so
  far** ([incident](../incidents/2026-12-24-renovate-never-ran.md)), so look for updates by hand until it does.

## Image automation: apps that update themselves

For apps built in their own repo, Flux watches ghcr.io, rewrites the marked image line to the newest version and commits that
to this repo as `fluxcdbot`, with a write deploy key (Secret `flux-system/homelab-git-write`). So pull before you push.
Configured in `apps/platform/flux/image-automation.yaml`.

| App | Follows |
|---|---|
| ruilingen, dewdrop, woodshed, agent-status, agent-devbox | release tags `X.Y.Z` |
| scrum-agent, weatherstation | release tags `vX.Y.Z` |
| ruilingen-test | every build of the `dev` branch (`dev-<time>-<commit>`) |

The devbox is special: a new image waits until the agent is idle (`devbox-rollout`, every 5 minutes), because a restart ends a
running job. **Not automatic on purpose:** Scopeo (tag by hand) and everything in `assistant` (digest by hand).

## What Flux does not manage

| What | Why |
|---|---|
| Traefik, CoreDNS, metrics-server, `local-path` | they come with k3s |
| Minecraft survival and creative | installed by hand with Helm; their probes are hand-patched |
| Portfolio sites (`portfolio`, `hva`) | deployed from their own repos |
| NVIDIA device plugin (`kube-system`) | installed by hand |
| Existing PV/PVC manifests such as `nfs-media` and `media-shared` | most of their fields cannot be changed after creation |
| Secrets and settings made by hand | see the list in [secrets.md](secrets.md) |

A rebuild from git alone does not bring these back.
