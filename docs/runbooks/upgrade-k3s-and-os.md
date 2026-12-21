# Upgrade k3s and OS updates

**When to use:** Renovate opened a k3s version PR, or a node shows `/var/run/reboot-required`. Draining and rebooting nodes needs the owner's yes.

**Prerequisites:** Owner approval; healthy Longhorn volumes; OpenBao keys at hand.

## Steps

Renovate opens a PR when a new k3s patch release exists (minor versions wait for approval on the
Dependency Dashboard). After merging it, nothing happens until you allow nodes:
```bash
kubectl label nodes --all homelab/k3s-upgrade=allowed
kubectl -n system-upgrade get plans,jobs -w      # server first, then agents one by one (drained)
kubectl get nodes                                # all on the new version
kubectl label nodes --all homelab/k3s-upgrade-
```
Then unseal OpenBao if its node was drained (alert `OpenBaoSealed`).

### OS updates

`unattended-upgrades` installs Ubuntu security updates nightly on every node, without rebooting.
If `/var/run/reboot-required` exists on a node, reboot it when convenient: drain → reboot →
uncordon (see "Node maintenance").

## Verify

`kubectl get nodes` all on the new version and `Ready`; OpenBao unsealed; no stuck pods.

## Undo

Remove the label `homelab/k3s-upgrade` to stop; a downgrade of k3s is not supported: restore from the datastore backup only with the owner.

## Related

[drain-and-maintain-a-node.md](drain-and-maintain-a-node.md)
