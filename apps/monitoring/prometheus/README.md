# prometheus

## Purpose and URL
Everything that collects: Prometheus (metrics, 42 alert rules), Alertmanager (to ntfy), Loki and Alloy (logs), and the exporters.
https://prometheus.home.cedricschippers.dev and https://alertmanager.home.cedricschippers.dev (basic auth). Which alert covers what:
[maintenance-and-monitoring.md](../../../docs/architecture/maintenance-and-monitoring.md).

## Owner area
monitoring. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Three Helm releases via Flux (`apps/platform/flux/helmreleases.yaml`): `prometheus` (`values.yaml`), `loki` (`loki-values.yaml`), `alloy`
(`alloy-values.yaml`, rights in `alloy-rbac.yaml`). Plain manifests listed in `apps/kustomization.yaml`: `blackbox-exporter.yaml` (sites, DNS,
internet), `exportarr.yaml` (arr apps), `gpu-exporter.yaml`, `jellyfin-exporter.yaml`, `smart-exporter.yaml` (disks), `externalsecret-ntfy.yaml`.

## Namespace and node pinning
`monitoring`. GPU exporter on `k3s-gpu-01`; Loki on worker-03 or 04 (keeps it off worker-02); Alloy, node-exporter and smart-exporter
on every node. smart-exporter is privileged, because it reads the disks directly (owner approved).

## Storage and backup group
Prometheus 20 Gi (drops the oldest data at 16 GB) and Loki 10 Gi (14 days) on Longhorn; Alertmanager 2 Gi on `local-path` (no backup).
Loki and Prometheus are both in the nightly backup. For Prometheus that was not the plan: its volume is in group `metrics` *and* `default`
([open-followups](../../../docs/open-followups.md)).

## Secrets (OpenBao paths)
`monitoring/ntfy` -> `alertmanager-ntfy`; `monitoring/exportarr` -> `exportarr-keys`.

## Network policy
`apps/platform/network-policies/monitoring.yaml`.

## How to restart
Helm: `kubectl -n monitoring rollout restart deploy/prometheus-server`. Loki: `kubectl -n monitoring delete pod loki-0`. The plain exporters:
delete the pod.

## Dependencies
node-exporter, kube-state-metrics, Longhorn metrics.

## Known gotchas and incidents
Plan in `docs/monitoring-plan.md`; alert rules are in `values.yaml`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Prometheus targets up; test alert reaches ntfy.
