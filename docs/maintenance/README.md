# Move / full shutdown runbook (2026-12-11)

**Snapshot, not a current runbook**: there were four nodes then, now six. After a power cut use
[runbooks/after-power-cut.md](../runbooks/after-power-cut.md).

State saved before shutting the cluster down for a physical move.

- `replicas-before-move-2026-12-11.txt`: namespace, kind, name, replicas of every Deployment and StatefulSet.
- Flux Kustomizations and HelmReleases were suspended (`spec.suspend: true`) so they did not undo the scale-down.

## Start up again
1. Power on **k3s-cp-01 first** (control plane, and the NAS: NFS `/mnt/media-storage`), wait ~2 min.
2. Power on k3s-worker-01, k3s-worker-02 and k3s-gpu-01 (full power-on, not wake-on-LAN from sleep).
3. `kubectl get nodes` until all four are Ready. `kubectl -n longhorn-system get volumes.longhorn.io` should be all `detached`/healthy.
4. Resume Flux (brings every HelmRelease and manifest back, including replica counts):
   ```bash
   kubectl get kustomization,helmrelease -A -o name | xargs -I{} kubectl -n flux-system patch {} --type merge -p '{"spec":{"suspend":false}}'
   ```
   Anything still at 0 replicas that is not in git: scale it back to the number in the replicas file.
5. Unseal OpenBao (three keys): `kubectl -n openbao exec -it openbao-0 -- bao operator unseal`.
6. `kubectl get pods -A | grep -vE 'Running|Completed'`.
7. If the IP addresses change at the new place, see `docs/architecture.md` (MetalLB range 192.168.50.100-200, NAS 192.168.50.10).

8. Un-suspend the three cronjobs I suspended for the move (Flux resume does not touch them):
   ```bash
   kubectl -n ai-agent patch cronjob devbox-rollout -p '{"spec":{"suspend":false}}'
   kubectl -n scrum-agent patch cronjob scrum-agent-tick -p '{"spec":{"suspend":false}}'
   kubectl -n minecraft patch cronjob minecraft-restart -p '{"spec":{"suspend":false}}'
   ```
