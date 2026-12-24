# Add a new app (checklist)

**When to use:** a new service should run in the cluster.

**Prerequisites:** the owner agreed to the app; an area owner is named (see [AGENTS.md](../../AGENTS.md)).

## Steps
1. Create `apps/<group>/<name>/` with the manifests (or `values.yaml` plus a HelmRelease in `apps/platform/flux/helmreleases.yaml`).
   Namespace with restricted Pod Security where possible; resource requests and limits; pinned image tag or digest.
2. List every plain manifest in `apps/kustomization.yaml` (Flux only applies what is listed).
3. NetworkPolicy in `apps/platform/network-policies/` (default deny; allow Traefik, Homepage, monitoring as needed).
4. Secrets: ExternalSecret that reads an OpenBao path; the owner creates the path (not in git).
5. Ingress rule in `apps/platform/traefik/ingresses.yaml` ([add-a-hostname.md](add-a-hostname.md)); Homepage tile in `apps/platform/homepage/values.yaml`.
6. Storage: Longhorn PVC; say whether it is in the nightly backup group (volume label) or not, and why. A volume that only a CronJob uses
   is detached at 02:00 and gets **no** backup ([incident](../incidents/2026-12-24-ruilingen-dumps-not-in-nightly-backup.md)).
7. `apps/<group>/<name>/README.md` from `apps/README-TEMPLATE.md`.
8. Change-log row with tag `[app-new]` and undo steps, then `scripts/changes-index.sh` and `scripts/check.sh`.
9. Push, then check Flux and the app.

## Verify
`kubectl -n flux-system get kustomization,helmrelease` all `True`; pod Ready; URL works; Homepage dot green.

## Undo
Remove the entries from `apps/kustomization.yaml` and `git revert`; with `prune: false` delete the namespace by hand (ask the owner first).

## Related
[change-with-flux.md](change-with-flux.md), [secrets.md](secrets.md)
