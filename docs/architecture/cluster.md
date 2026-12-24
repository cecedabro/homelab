# Cluster: k3s

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Cluster: k3s

- Six nodes, k3s v1.35.12, Ubuntu 24.04. One server (`k3s-cp-01`) with the embedded **SQLite** datastore (not etcd).
  Workers keep running their pods if the server is down, but nothing can be changed or rescheduled.
- k3s' built-in **ServiceLB is disabled** (`/etc/rancher/k3s/config.yaml` on cp-01: `disable: [servicelb]`), MetalLB
  hands out LoadBalancer IPs instead ([why](../decisions/0003-metallb-instead-of-servicelb.md)).
- k3s' built-in **NetworkPolicy controller** enforces the policies in `apps/platform/network-policies` and in the app folders.
- The datastore is backed up nightly, encrypted, to the NAS (`apps/platform/k3s-backup`).

## What runs where, and why

| Node | Pod network | Taint | Runs |
|---|---|---|---|
| `k3s-cp-01` | 10.42.0.0/24 | `node-role.kubernetes.io/control-plane:NoSchedule` | control plane, NFS server, the two backup jobs (they read the NAS disks directly), Longhorn replicas |
| `k3s-worker-01` | 10.42.1.0/24 | none | general; pinned here: Minecraft, Open WebUI and the waker (all by manifest), Alertmanager and Portainer (their `local-path` disk is here) |
| `k3s-worker-02` | 10.42.2.0/24 | none | general |
| `k3s-worker-03` | 10.42.3.0/24 | none | general; Loki may run here or on worker-04 |
| `k3s-worker-04` | 10.42.6.0/24 | none | general; Loki may run here or on worker-03 |
| `k3s-gpu-01` | 10.42.4.0/24 | `dedicated=gpu:NoSchedule` | Jellyfin, the assistant's model, the GPU exporter, Longhorn replicas |

- **The taints** keep ordinary apps away from the control plane and the GPU node. Only pods that tolerate them land there.
- **Longhorn runs on the tainted nodes too**, on purpose: it has tolerations for both taints (`apps/platform/longhorn/values.yaml`,
  [incident](../incidents/2026-12-24-longhorn-pods-on-tainted-nodes.md)).
- **One GPU, shared**: Jellyfin requests the only `nvidia.com/gpu`. The assistant's model and the GPU exporter use the
  `nvidia` runtime class *without* requesting it, so all three share the card. A test showed that a 4K transcode stays
  faster than playback next to the model ([results](../assistant-phase0/README.md)).
- **Open WebUI** needs Tailscale on its node to reach the PC, which is why it is pinned.
- **Loki** is pinned to the two newest workers to keep its load off worker-02.

## HA control plane (plan, not done)

An extra weak node can serve as a control plane, but **2 control planes is worse than 1**:
HA needs embedded **etcd** with quorum, which requires an odd number of servers (3 tolerates
losing 1; 2 tolerates losing 0 and doubles the ways it can break). Path:
1. Convert cp-01 from SQLite to embedded etcd (`--cluster-init`, one restart of k3s).
2. Join two more machines as servers (3 total). They can stay tainted `NoSchedule` so they only run the control plane.
3. Switch the datastore backups to `k3s etcd-snapshot` with `--etcd-snapshot-dir` on the NAS.
4. Put a fixed address in front of the API (kube-vip or a DNS name) so kubeconfigs don't
   point at a single node.

**When (owner, 2026-12-24):** not yet. First the new RAM in the four workers (memory test on each), then `k3s-worker-05`,
then from one to three servers in one sitting with the owner at the machines; never stop at two. Owner's yes needed again before the start.

**Rehearsed 2026-12-24** with three throwaway k3s v1.35.12 containers (not on the real nodes, and without Longhorn, MetalLB or Flux):
- SQLite to etcd with `--cluster-init`: all data kept, API away for 4 s.
- A worker becomes a server in place: stop the agent, start `k3s server --server https://<cp-01>:6443` on the same data
  folder with the same node name and the same server flags as cp-01. Node identity and pod network stay the same.
- One of three servers stopped: writing still works. Two stopped: writes are refused, as expected.
- Restore from an etcd snapshot (`--cluster-reset --cluster-reset-restore-path`) works. Going back to SQLite works too, by putting
  back `server/db/state.db` and `server/token` from before the switch; every later change is lost.
- Disks (fio, 2300-byte writes with fdatasync, 30 s): 99% within 2.8 ms on worker-03 and worker-04 (etcd wants under 10 ms).
- `k3s-datastore-backup` only works with SQLite, so step 3 belongs in the same session.

## Known weak spots and the plan for them
1. **k3s-cp-01 is a single point of failure** for the control plane, the datastore and the NAS. The NAS data survives a
   dead laptop (separate drive caddy), and the backups are also off-site in B2. Plan: the HA control plane above.
2. **The NAS has no redundancy** (LVM linear over 4 drives; data sits mostly on the first one). Backups are off-site in
   B2; media is not. Replacing it is an open project ([open-followups.md](../open-followups.md)).
3. **Two Minecraft servers are not under Flux**, and Flux `prune` is still off
   ([why](../decisions/0004-flux-prune-false.md)).
4. **Longhorn replicas are uneven**: most sit on the four older nodes, because automatic rebalancing is off and existing
   volumes do not move by themselves. Losing worker-03 or 04 costs little; the older nodes carry the space.
