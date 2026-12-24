# Add or replace a node

**When to use:** a new worker joins the cluster, or a worker is replaced. Adding, removing or replacing a node needs the owner's yes.

**Prerequisites:** Owner approval, SSH access to the new node (after the setup: keys only, see [2026-12-23](../changes/changes-2026-12.md#2026-12-23-27), and no sudo without a password), `open-iscsi` and `nfs-common` installed.

## Steps

1. Install k3s agent (or server, see the HA plan in [../architecture/cluster.md](../architecture/cluster.md)).
   Worker join (run on the new node; token is on cp-01 in `/var/lib/rancher/k3s/server/node-token`):
   ```bash
   curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION=v1.35.5+k3s1 K3S_URL=https://192.168.50.10:6443 K3S_TOKEN=<token> sh -
   ```
   Needs `open-iscsi nfs-common` installed first.
2. **Blacklist Longhorn devices for multipath** (Ubuntu ships multipathd):
   ```bash
   printf 'blacklist {\n    devnode "^sd[a-z0-9]+"\n}\n' | sudo tee -a /etc/multipath.conf
   sudo systemctl restart multipathd && sudo multipath -F
   ```
3. Check the link speed: `sudo ethtool <iface> | grep Speed` → `1000Mb/s` (alert NodeLinkNotGigabit).
4. Add its flannel addresses (`10.42.<n>.0/32` and `.1/32`, see `kubectl get node -o
   jsonpath='{.spec.podCIDR}'`) to `apps/platform/network-policies/*.yaml` and `apps/platform/openbao/networkpolicy.yaml`.
5. **Before adding a taint to a node**, check that the DaemonSets it needs (Longhorn, MetalLB) tolerate it. Running pods stay, so
   nothing looks wrong until an upgrade ([incident](../incidents/2026-12-24-longhorn-pods-on-tainted-nodes.md)).

### Checklist used for k3s-worker-03/04 (2026-12-20)
- Reserve the IP in the router (DHCP reservation, by MAC) and note it in README.md and AGENTS.md.
- Install `open-iscsi` and `nfs-common`, add the multipath blacklist, then join (steps above).
- Read the pod CIDR (`kubectl get node <n> -o jsonpath='{.spec.podCIDR}'`) and add `<cidr>/32` and the `.1/32` address
  to the NetworkPolicies named in step 4. Other apps keep their own node lists (scrum-agent, scopeo, searxng, woodshed,
  weatherstation, dewdrop, ai-agent/status): tell their owning sessions. Still to do for worker-03/04 (2026-12-24).
- Grow the root filesystem if the installer left space: [handle-a-full-disk.md](handle-a-full-disk.md).
- Never store the node token; read it from cp-01 when joining.


## Verify

`kubectl get nodes` shows `Ready`; Longhorn UI lists the node schedulable; a test pod schedules there; link speed is `1000Mb/s`; README.md and AGENTS.md node tables updated.

## Undo

`kubectl drain <node> --ignore-daemonsets --delete-emptydir-data`, `kubectl delete node <node>`, on the node `sudo /usr/local/bin/k3s-agent-uninstall.sh`, revert the NetworkPolicy commit, delete the Longhorn node.

## Related

[../changes/INDEX.md](../changes/INDEX.md) category `[node]`
