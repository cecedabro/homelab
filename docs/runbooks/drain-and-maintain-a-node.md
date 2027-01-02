# Drain and maintain a node (reboot, cable swap)

**When to use:** hardware work, a reboot or an OS update on one node. Draining or rebooting a node needs the owner's yes.

**Prerequisites:** `kubectl` access, owner approval; check that Longhorn volumes are healthy first.

Scaling apps to 0? First check which StatefulSets delete their volume then ([incident](../incidents/2026-12-24-loki-volume-deleted-on-scale-down.md)).

## Steps

```bash
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=5m
# on the node, only when it is drained: fast power-off without the long wait. Never type --force twice (skips closing the disks)
sudo systemctl poweroff --force
# maintenance, start the node again, then:
kubectl uncordon <node>
```
After a memory change, do the first start with a screen and keyboard: the HP may wait for a key press.

For `k3s-cp-01`: a short unplug (< 1 min) is harmless; beyond ~5 min Kubernetes starts
rescheduling pods. `kubectl` doesn't work on worker nodes (no kubeconfig there).

## Verify

`kubectl get nodes` shows the node `Ready` after `uncordon`; `kubectl -n longhorn-system get volumes.longhorn.io` shows no degraded volumes; unseal OpenBao if its pod was moved ([after-power-cut.md](after-power-cut.md)).

## Undo

`kubectl uncordon <node>`.

## Related

[upgrade-k3s-and-os.md](upgrade-k3s-and-os.md)
