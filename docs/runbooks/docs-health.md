# Docs health check (monthly)

**When to use:** once a month, and after any change to nodes or apps.

## Steps
1. `scripts/check.sh` passes (it checks READMEs, indexes, links and the rule block).
2. Compare README.md and AGENTS.md node tables with `kubectl get nodes -o wide`; fix differences.
3. Compare the stack and services lists with `kubectl get ns` and `apps/kustomization.yaml`.
4. Every app folder has a README that still matches reality (restart command, storage, secrets).
5. Move finished plans to `docs/plans/done/`; keep the status line of each plan current.
6. Check the Claude memory folder for facts that only live there and copy useful ones into `docs/open-followups.md`.

## Verify
`scripts/check.sh` is green; the date in README.md ("Last checked") is updated.

## Undo
Documentation only: `git revert`.

## Related
[../README.md](../README.md)
