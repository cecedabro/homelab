# Change something through Flux (GitOps)

**When to use:** any change to manifests or Helm values, and when debugging a failing Flux Kustomization or HelmRelease.

**Prerequisites:** Fresh `git pull --rebase --autostash`; read the app README. Stop and ask for the items on the owner list in [AGENTS.md](../../AGENTS.md).

## Steps

Since 13 Oct 2026 Flux applies the repo. **Flux also commits to it** (image bumps for
eight apps, author `fluxcdbot`, list in [gitops.md](../architecture/gitops.md)), so always `git pull` before you edit. The normal way to change anything is:
1. Edit the file (`apps/<group>/<app>/values.yaml`, a manifest, or a version in `apps/platform/flux/helmreleases.yaml`).
2. Commit + push to `main`. Flux picks it up within a minute (Helm values ConfigMaps trigger
   the upgrade immediately). Force it now with:
   ```bash
   kubectl -n flux-system annotate gitrepository flux-system reconcile.fluxcd.io/requestedAt="$(date +%s)" --overwrite
   ```
3. Check: `kubectl -n flux-system get kustomization,helmrelease`: everything `True`.
   A failure shows the reason in the STATUS column.

**Don't** `helm upgrade` an app that Flux manages (see `apps/platform/flux/helmreleases.yaml`); Flux
would undo it at the next sync. Traefik comes with k3s; Minecraft survival and creative, Scopeo's
tag and the assistant's images are updated by hand.

**Emergency: stop Flux from touching things** (e.g. while debugging by hand):
```bash
kubectl -n flux-system patch kustomization apps --type merge -p '{"spec":{"suspend":true}}'
# ... and resume with "suspend":false
```

**Renovate PRs**: review the release notes linked in the PR, merge, and Flux deploys it.
**Do not merge a Longhorn upgrade** until [this incident](../incidents/2026-12-24-longhorn-pods-on-tainted-nodes.md) is fixed.
Majors only appear after you tick them on the "Dependency Dashboard" issue.

## Verify

`kubectl -n flux-system get kustomization,helmrelease` all `True`; if one is not, `kubectl -n flux-system describe <kind> <name>` shows the reason; `kubectl -n flux-system logs deploy/kustomize-controller --tail=50`; run `scripts/check.sh` before pushing.

## Undo

`git revert` the commit and push. `prune: false` means objects removed from git stay in the cluster: delete them by hand (ask first if it is a volume or namespace).

## Related

[restart-an-app.md](restart-an-app.md), [../architecture/gitops.md](../architecture/gitops.md)
