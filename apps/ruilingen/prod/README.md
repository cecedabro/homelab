# ruilingen

## Purpose and URL
Ruilingen shift-swap site, production: https://ruilingen.app (public via the tunnel). 2 replicas, so one pod can restart while the other answers. Other people use it.

## Owner area
ruilingen (PROTECTED: everything except read-only checks needs the owner's yes). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `namespace.yaml`, `deployment.yaml` (image tag moved by Flux image automation, marker comment), `postgres.yaml`, `externalsecret*.yaml`, `db-backup.yaml`.

## Namespace and node pinning
`ruilingen`; Postgres 16 StatefulSet; node selection per manifest.

## Storage and backup group
Postgres 5 Gi Longhorn plus `ruilingen-db-dumps` 2 Gi (hourly `pg_dump`, 72 hourly + 14 daily). The database volume is in the nightly backup; the dumps should be from 2026-12-25 on ([incident](../../../docs/incidents/2026-12-24-ruilingen-dumps-not-in-nightly-backup.md)). Old SQLite PVC `ruilingen-data` is kept until the owner agrees to delete it.

## Secrets (OpenBao paths)
OpenBao `ruilingen/app`, `ruilingen/db`; created by the owner, not in git.

## Network policy
`apps/platform/network-policies/ruilingen.yaml` (`db-ingress` allows only app pods on 5432).

## How to restart
Owner's yes first. Then one pod at a time: `kubectl -n ruilingen delete pod <pod>`, wait until the new one is Ready, then the other (`-l app=ruilingen` takes both down at once).

## Dependencies
Image repo `cecedabro/ruilingen-portaal`, OpenBao, SMTP.

## Known gotchas and incidents
Deploy = release by git tag in the app repo ([runbook](../../../docs/runbooks/ruilingen.md)); do not rotate `SESSION_SECRET` casually. Rollback after the first Postgres write loses data: ask. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Read-only: `/healthz`, `kubectl -n ruilingen get pods`.
