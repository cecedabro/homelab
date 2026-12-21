# Cluster: k3s

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Cluster: k3s

- Single server (`k3s-cp-01`) with the embedded **SQLite** datastore (not etcd). Workers keep
  running their pods if the server is down, but nothing can be changed or rescheduled.
- k3s' built-in **ServiceLB is disabled** (`/etc/rancher/k3s/config.yaml` on cp-01:
  `disable: [servicelb]`), MetalLB hands out LoadBalancer IPs instead.
- k3s' built-in **NetworkPolicy controller** enforces the policies in `apps/platform/network-policies`.
- The datastore is backed up nightly, encrypted, to the NAS (`apps/platform/k3s-backup`).

## HA control plane (plan, not done)

An extra weak node can serve as a control plane, but **2 control planes is worse than 1**:
HA needs embedded **etcd** with quorum, which requires an odd number of servers (3 tolerates
losing 1; 2 tolerates losing 0 and doubles the ways it can break). Path:
1. Convert cp-01 from SQLite to embedded etcd (`--cluster-init`, one restart of k3s).
2. Join the spare node and one more machine as servers (3 total). The spare node can stay
   tainted `NoSchedule` so it only runs the control plane.
3. Switch the datastore backups to `k3s etcd-snapshot` with `--etcd-snapshot-dir` on the NAS.
4. Put a fixed address in front of the API (kube-vip or a DNS name) so kubeconfigs don't
   point at a single node.

## Known weak spots and the plan for them
1. **k3s-cp-01 is a single point of failure** for the control plane and the datastore. The NAS
   data survives a dead laptop (separate drive caddy), but backups on the NAS don't survive a
   dead NAS. Plan: off-site copy to Backblaze B2, and HA control plane (see below).
2. **The NAS has no redundancy** (LVM linear over 4 drives; data sits mostly on the first one). Backups are off-site in B2; media is not. Converting to RAID 5/10 is a planned project.
4. **Minecraft is not under Flux**, and `prune` is still off.


