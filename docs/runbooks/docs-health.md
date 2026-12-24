# Docs health check (monthly)

**When to use:** once a month, and after any change to nodes or apps.

## Steps
1. `scripts/check.sh` passes (it checks READMEs, indexes, links and the rule block).
2. Compare README.md and AGENTS.md node tables with `kubectl get nodes -o wide`; fix differences.
3. Compare the stack and services lists with `kubectl get ns` and `apps/kustomization.yaml`.
4. Every app folder has a README that still matches reality (restart command, storage, secrets). Test the restart label with
   `kubectl -n <ns> get pods -l <label>`: it must find the pods.
5. Compare with the cluster: `kubectl get svc -A | grep LoadBalancer` and `kubectl get ingress -A` (network.md), `kubectl get externalsecret -A`
   (secrets.md), `kubectl get cronjob -A` (maintenance-and-monitoring.md), `kubectl get helmrelease,imagepolicy -A` (gitops.md), and
   `lastBackupAt` of every Longhorn volume (storage.md).
6. Move finished plans to `docs/plans/done/`; keep the status line of each plan current.
7. Renovate runs: its "Dependency Dashboard" issue is recent, and the paths in `renovate.json` still exist.
8. Check the Claude memory folder for facts that only live there and copy useful ones into `docs/open-followups.md`.

## Verify
`scripts/check.sh` is green; the date in README.md ("Last checked") is updated.

## Undo
Documentation only: `git revert`.

## Related
[../README.md](../README.md)
