# prometheus

## Purpose and URL
Metrics and alert rules, Alertmanager to ntfy; GPU exporter DaemonSet on k3s-gpu-01.

## Owner area
monitoring. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `externalsecret-ntfy.yaml`, `gpu-exporter.yaml`.

## Namespace and node pinning
`monitoring`; GPU exporter pinned to `k3s-gpu-01`.

## Storage and backup group
Prometheus volume in group `metrics` (trimmed, not backed up); Alertmanager on `local-path`.

## Secrets (OpenBao paths)
OpenBao `monitoring/ntfy` -> `alertmanager-ntfy`.

## Network policy
`apps/platform/network-policies/monitoring.yaml`.

## How to restart
`kubectl -n monitoring rollout restart deploy/prometheus-server` (Helm release managed by Flux)

## Dependencies
node-exporter, kube-state-metrics, Longhorn metrics.

## Known gotchas and incidents
Plan in `docs/monitoring-plan.md`; alert rules are in `values.yaml`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Prometheus targets up; test alert reaches ntfy.
