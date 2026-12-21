# Handle a full disk or full volume

**When to use:** alert `NodeDiskAlmostFull` or `PersistentVolumeAlmostFull`, or a pod fails with "No space left".

**Prerequisites:** `kubectl` access. Deleting data, volumes or backups needs the owner's yes.

## Steps
1. Find what is full: `kubectl get nodes`, Grafana "Node Exporter Full", or for a volume the Prometheus metric
   `kubelet_volume_stats_available_bytes`. Look at [incidents](../incidents/README.md) first (Jellyfin cache, 2026-12-12).
2. **Node root filesystem** with unused space in LVM: grow it online (done on worker-04 and gpu-01 on 2026-12-20):
   `kubectl debug node/<n> --profile=sysadmin -it --image=ubuntu -- chroot /host lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv`.
3. **Longhorn volume**: edit the PVC `spec.resources.requests.storage` (Longhorn expands online); put the change in git if the PVC is in git.
4. **NAS** (`/mnt/media-storage` on cp-01): `du -sh /mnt/media-storage/*`; free space by removing things only with the owner's yes.
5. **Pod-local emptyDir** (Jellyfin `/transcode`): delete the pod; the emptyDir is wiped.

## Verify
`df -h` on the node or the volume usage metric shows free space; the alert resolves.

## Undo
Growing is not undoable (ext4 cannot shrink online) and does not need undoing.

## Related
[incidents/2026-12-12-jellyfin-cache-pvc-full.md](../incidents/2026-12-12-jellyfin-cache-pvc-full.md)
