# Restart an app (and unstick a volume)

**When to use:** an app hangs, needs to reload config or a secret, or a pod is stuck on its Longhorn volume.

**Prerequisites:** `kubectl` access. Gather logs and status first: a restart wipes the evidence (see [incident rules](../incidents/README.md)).

## Steps

```bash
kubectl -n media rollout restart deploy/jellyfin
kubectl -n media rollout status deploy/jellyfin
```
For **plain manifests applied by Flux** (cloudflared, FlareSolverr, qBittorrent, Bazarr, Lidarr, Navidrome, and the own projects) use
`kubectl -n <ns> delete pod -l app=<name>` instead (Scopeo, weatherstation and Woodshed: `-l app.kubernetes.io/name=<name>`): Flux strips the `rollout restart`
annotation on its next sync, which would restart the pod a second time. (cloudflared and
Ruilingen have 2 replicas: delete one pod, wait until it's back, then the other. Ruilingen needs the owner's yes.)

Every app with a Longhorn volume uses the `Recreate` strategy, so the old pod releases the
volume before the new one starts. **Don't** `kubectl delete pod` repeatedly: it restarts the
attach/detach cycle. If a pod is stuck on its volume:
```bash
kubectl -n media scale deploy/radarr --replicas=0
# wait until the Longhorn volume shows "detached"
kubectl -n media scale deploy/radarr --replicas=1
```
"already mounted or mount point busy" on a new node: check `multipathd` on that node
(Longhorn's iSCSI devices must be blacklisted, see [add-a-node.md](add-a-node.md)).

## Verify

`kubectl -n <ns> get pods` shows the new pod `Running` and `Ready`; the app answers on its URL.

## Undo

Restarts need no undo. Do not repeat `kubectl delete pod` on a Longhorn volume; use the scale-down method above.

## Related

[incidents/2026-12-09-qbittorrent-no-traffic.md](../incidents/2026-12-09-qbittorrent-no-traffic.md); the app README says which restart command applies
