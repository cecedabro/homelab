# Nextcloud's service did not go away when the app was removed

- **Date noticed:** 2027-01-02, 13:49
- **Status:** Mitigated
- **Affected:** removal of Nextcloud only; the same can happen to eight other services
- **Noticed by:** Claude, while removing Nextcloud

## Symptom
`kubectl delete helmrelease nextcloud` timed out after 60 s. The pod was gone, but `service/nextcloud` stayed, with a deletion
time, and the HelmRelease kept waiting for it.

## Impact
None for users. The address 192.168.50.108 stayed taken for a few minutes.

## Investigation
- The service had the finalizer `service.kubernetes.io/load-balancer-cleanup`.
- k3s runs with `--disable servicelb`, and MetalLB hands out the addresses.
- All services of type LoadBalancer compared: Traefik, FlareSolverr, Jellyfin, Prowlarr, qBittorrent, Radarr, Readarr, Sonarr and
  Grafana have the same finalizer. Homepage, OpenBao, Open WebUI and the three Minecraft services do not.

## Cause
Nothing in the cluster removed the finalizer, so Kubernetes kept the service. Most likely it was added when k3s's own load balancer
(servicelb) was still on, and nobody handles it since that was switched off. That is a hypothesis: the date of that switch was not checked.

## Fix
Finalizer removed from this one service, which was already being deleted:
`kubectl -n nextcloud patch svc nextcloud --type=json -p '[{"op":"remove","path":"/metadata/finalizers"}]'`

## Verification
The service and the HelmRelease disappeared within seconds, and 192.168.50.108 is free.

## Next time (quick check + fix)
1. An uninstall hangs: `kubectl -n <namespace> get svc <name> -o jsonpath='{.metadata.finalizers} {.metadata.deletionTimestamp}'`
2. Only if it shows this finalizer AND a deletion time: run the patch above for that service.

## Prevention / follow-ups
- Remove the old finalizer from the other services: proposed. Harmless as long as they are not deleted.

## Recurrences
