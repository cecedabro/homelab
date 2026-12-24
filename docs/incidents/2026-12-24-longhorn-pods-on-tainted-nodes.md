# Longhorn on cp-01 and gpu-01 would not come back after an upgrade

- **Date noticed:** 2026-12-24
- **Status:** Open (nothing is broken now; the fix needs the owner's yes)
- **Affected:** every volume with a copy on `k3s-cp-01` or `k3s-gpu-01` (36 of 40), and Jellyfin
- **Noticed by:** Claude, while comparing the docs with the cluster

## Symptom
The Longhorn DaemonSets want 4 pods and have 6: `desiredNumberScheduled: 4`, `numberMisscheduled: 2`
(`longhorn-manager`, `longhorn-csi-plugin`, `engine-image-ei-a4d05f02`). MetalLB's speaker has the same with 1.

## Impact
None today. When those two pods are deleted, by a Longhorn upgrade or by hand, Kubernetes will not make them again. Expected then:
- `k3s-gpu-01` can no longer mount Longhorn volumes, so Jellyfin does not start.
- The copies on both nodes are lost to Longhorn. 15 volumes have two of their three copies there.

A normal reboot should not trigger it: the pod stays assigned to the node and `NoSchedule` does not remove it. Not tested.

## Investigation
- `kubectl get nodes`: cp-01 has taint `node-role.kubernetes.io/control-plane:NoSchedule`, gpu-01 has `dedicated=gpu:NoSchedule`.
- The pods on those nodes have only the standard tolerations, and Longhorn's setting `taint-toleration` is empty.
- All six Longhorn nodes are `Ready` and schedulable, so Longhorn itself shows nothing wrong.
- No earlier incident about this. When the taints were added is not in the change log.

## Cause
The nodes were tainted while the Longhorn pods were already running. `NoSchedule` only stops *new* pods.

## Fix
Not done. Proposal: give Longhorn (and the MetalLB speaker, if wanted) tolerations for both taints in their Helm values. Read the
Longhorn 1.12 documentation first: changing tolerations restarts its system pods and may require detached volumes, so plan it
as maintenance with recent backups.

## Verification
After the fix: `numberMisscheduled` is 0 and `desiredNumberScheduled` is 6 for the three Longhorn DaemonSets.

## Next time (quick check + fix)
```bash
kubectl get ds -A -o custom-columns='NS:.metadata.namespace,N:.metadata.name,WANT:.status.desiredNumberScheduled,MISPLACED:.status.numberMisscheduled'
```
Anything above 0 under MISPLACED will not return after a delete. **Until this is fixed: do not upgrade Longhorn (also not through a
Renovate PR) and do not delete Longhorn pods on cp-01 or gpu-01.**

## Prevention / follow-ups
- Tolerations for Longhorn: proposed, owner's yes needed.
- Alert on `kube_daemonset_status_number_misscheduled > 0`: proposed.
- Check DaemonSets before adding a taint to a node: noted in the add-a-node runbook (done).

## Recurrences
