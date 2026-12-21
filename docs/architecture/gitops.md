# GitOps: Flux and Renovate

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## GitOps: Flux and Renovate

```
 you edit a values.yaml / manifest ─┐
 Renovate opens a version-bump PR ──┼─► GitHub main ──(Flux polls every minute)──► cluster
                                    │
 clusters/homelab/   Flux itself + Kustomization "apps"
 apps/kustomization.yaml   what Flux applies: 45 plain manifests + 14 HelmReleases
 apps/platform/flux/   HelmRepositories + HelmReleases (values = apps/<app>/values.yaml via ConfigMaps)
```
- **Flux v2.9.5** (namespace `flux-system`) reads this public repo without credentials and
  applies `apps/kustomization.yaml`. Helm apps are `HelmRelease`s that took over the releases
  that used to be installed by hand (no reinstall, no restarts).
- `prune: false` on the `apps` Kustomization: deleting a file from git does not (yet) delete
  the object. Helm drift detection is off: hand patches on Helm-managed objects survive.
- **Outside Flux** on purpose: Traefik (owned by k3s), the two Minecraft releases (hand-patched
  probes), PV/PVC manifests. Longhorn and MetalLB were added on 14 Oct (no restarts).
- **k3s upgrades**: system-upgrade-controller (`apps/platform/system-upgrade`) with Plans pinned to the
  cluster's k3s version; Renovate proposes the bump, and the upgrade only runs on nodes you label
  `homelab/k3s-upgrade=allowed` (see [../runbooks/upgrade-k3s-and-os.md](../runbooks/upgrade-k3s-and-os.md)).
- **Flux image automation** (`apps/platform/flux/image-automation.yaml`): for apps built in their own repo
  (ruilingen) Flux watches ghcr.io, rewrites the marked image line to the newest `main` build and
  commits that to this repo with a write deploy key (Secret `flux-system/homelab-git-write`).
- **Renovate** (`renovate.json`) watches HelmRelease chart versions, the Flux install manifest
  and container images in manifests/values, and opens PRs on Saturdays. Major versions wait for
  approval on the Dependency Dashboard issue; Minecraft is excluded.

## Known weak spots and the plan for them
1. **k3s-cp-01 is a single point of failure** for the control plane and the datastore. The NAS
   data survives a dead laptop (separate drive caddy), but backups on the NAS don't survive a
   dead NAS. Plan: off-site copy to Backblaze B2, and HA control plane (see below).
2. **The NAS has no redundancy** (LVM linear over 4 drives; data sits mostly on the first one). Backups are off-site in B2; media is not. Converting to RAID 5/10 is a planned project.
4. **Minecraft is not under Flux**, and `prune` is still off.
