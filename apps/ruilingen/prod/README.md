# ruilingen

## Purpose and URL
Ruilingen shift-swap site, production: https://ruilingen.app (public via the tunnel). Other people use it.

## Owner area
ruilingen (PROTECTED: everything except read-only checks needs the owner's yes). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `namespace.yaml`, `deployment.yaml` (image tag moved by Flux image automation, marker comment), `postgres.yaml`, `externalsecret*.yaml`, `pvc.yaml`, `db-backup.yaml`.

## Namespace and node pinning
`ruilingen`; Postgres 16 StatefulSet; node selection per manifest.

## Storage and backup group
Postgres 5 Gi Longhorn plus `ruilingen-db-dumps` 2 Gi (hourly `pg_dump`, 72 hourly + 14 daily). Old SQLite PVC `ruilingen-data` is kept until the owner agrees to delete it.

## Secrets (OpenBao paths)
OpenBao `ruilingen/app`, `ruilingen/db`; created by the owner, not in git.

## Network policy
`apps/platform/network-policies/ruilingen.yaml` (`db-ingress` allows only app pods on 5432).

## How to restart
Owner's yes first. Then `kubectl -n ruilingen delete pod -l app=ruilingen`.

## Dependencies
Image repo `cecedabro/ruilingen-portaal`, OpenBao, SMTP.

## Known gotchas and incidents
Deploy = release by git tag in the app repo ([runbook](../../../docs/runbooks/ruilingen.md)); do not rotate `SESSION_SECRET` casually. Rollback after the first Postgres write loses data: ask. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Read-only: `/healthz`, `kubectl -n ruilingen get pods`.
