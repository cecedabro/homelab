# grafana

## Purpose and URL
Dashboards, https://grafana.home.cedricschippers.dev. Dashboards live in git (`dashboards/`).

## Owner area
monitoring. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `externalsecret.yaml`. In `dashboards/`: cluster overview, GPU, hardware, apps and uptime, logs; `values.yaml` also loads dashboards from grafana.com.

## Namespace and node pinning
`monitoring`.

## Storage and backup group
Longhorn volume (default backup group).

## Secrets (OpenBao paths)
OpenBao `monitoring/grafana` -> `grafana-admin`.

## Network policy
`apps/platform/network-policies/monitoring.yaml`.

## How to restart
`kubectl -n monitoring rollout restart deploy/grafana` (Helm release managed by Flux)

## Dependencies
Data sources Prometheus and Loki.

## Known gotchas and incidents
Plan in `docs/monitoring-plan.md`. Admin password changes also need a reset inside the app. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Login works; dashboards show data.
