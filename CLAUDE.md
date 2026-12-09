# Homelab repo instructions

- Every investigated or fixed bug, outage or odd behaviour gets an incident file: follow
  `docs/incidents/README.md` (template in `docs/incidents/TEMPLATE.md`). The fix is not finished until the
  file is written, indexed, and committed together with any manifest change.
- Before investigating, look in `docs/incidents/` and `git log --grep` for earlier cases; gather evidence
  before restarting anything.
- Every cluster change is also logged with undo steps in `docs/changes-YYYY-MM.md`.
- Restart Flux-managed plain-manifest pods with `kubectl delete pod -l app=<name>`, not `rollout restart`
  (see `docs/operations.md`). Always `git pull --rebase` before pushing (Flux commits to main as fluxcdbot).
- Secrets created by hand with kubectl are not in git; say so in the change log.
