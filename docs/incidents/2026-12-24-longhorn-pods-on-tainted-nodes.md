# Longhorn on cp-01 and gpu-01 would not come back after an upgrade

- **Date noticed:** 2026-12-24
- **Status:** Open (nothing is broken now; waits for a planned maintenance moment)
- **Affected:** every volume with a copy on `k3s-cp-01` or `k3s-gpu-01` (36 of 40), and Jellyfin
- **Noticed by:** Claude, while comparing the docs with the cluster

## Symptom
The Longhorn DaemonSets want 4 pods and have 6: `desiredNumberScheduled: 4`, `numberMisscheduled: 2`
(`longhorn-manager`, `longhorn-csi-plugin`, `engine-image-ei-a4d05f02`). MetalLB's speaker has the same with 1.

## Impact
None today. When those two pods are deleted, by a Longhorn upgrade or by hand, Kubernetes will not make them again. Expected then:
- `k3s-gpu-01` can no longer mount Longhorn volumes, so Jellyfin does not start.
- The copies on both nodes are lost to Longhorn. 15 volumes have two of their three copies there.

A reboot does not trigger it: the pods date from June 2026 and survived the full shutdown of 2026-12-11.

## Investigation
- `kubectl get nodes`: cp-01 has taint `node-role.kubernetes.io/control-plane:NoSchedule`, gpu-01 has `dedicated=gpu:NoSchedule`.
- The pods on those nodes have only the standard tolerations, and Longhorn's setting `taint-toleration` is empty.
- All six Longhorn nodes are `Ready` and schedulable, so Longhorn itself shows nothing wrong.
- No earlier incident about this. Who added the taints is not in the change log. The gpu-01 one dates from about 2026-06-17,
  right after the node joined; the cp-01 one was probably set by hand (it is not in the k3s arguments).

## Cause
The nodes were tainted while the Longhorn pods were already running. `NoSchedule` only stops *new* pods.

## Fix
Not done. Cédric decided on 2026-12-24 to keep the taints as they are (not option 2), so option 1 remains. Options:
1. Tolerations for both taints in the Longhorn Helm values. The Longhorn 1.12 documentation says to stop all workloads and detach all volumes
   first, so this means downtime for every app with a volume, Ruilingen included.
2. Change both taints from `NoSchedule` to `PreferNoSchedule`. The DaemonSets then want all six nodes and nothing restarts. Downside: ordinary
   pods may land on these nodes when the workers are full.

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
