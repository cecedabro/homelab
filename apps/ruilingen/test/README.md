# ruilingen-test

## Purpose and URL
Ruilingen shift-swap site, test copy following the `dev` branch: https://test.ruilingen.app (public via the tunnel). 2 replicas. Other people use it.

## Owner area
ruilingen (PROTECTED: everything except read-only checks needs the owner's yes). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `namespace.yaml`, `deployment.yaml` (image tag moved by Flux image automation, marker comment), `postgres.yaml`, `externalsecret*.yaml`, `pvc.yaml`.

## Namespace and node pinning
`ruilingen-test`; Postgres 16 StatefulSet; node selection per manifest.

## Storage and backup group
Postgres 2 Gi Longhorn, not in the backup on purpose (throwaway data); old SQLite PVC kept until the owner confirms.

## Secrets (OpenBao paths)
OpenBao `ruilingen/test`, `ruilingen/test-db`; created by the owner, not in git.

## Network policy
`apps/platform/network-policies/ruilingen-test.yaml` (`db-ingress` allows only app pods on 5432).

## How to restart
Owner's yes first. Then `kubectl -n ruilingen-test delete pod -l app=ruilingen-test`.

## Dependencies
Image repo `cecedabro/ruilingen-portaal`, OpenBao, SMTP.

## Known gotchas and incidents
Deploy = push to the `dev` branch of the app repo; every build goes live here ([runbook](../../../docs/runbooks/ruilingen.md)); do not rotate `SESSION_SECRET` casually. Rollback after the first Postgres write loses data: ask. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Read-only: `/healthz`, `kubectl -n ruilingen-test get pods`.
