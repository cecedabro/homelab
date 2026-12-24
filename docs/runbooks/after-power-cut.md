# After a reboot or power outage

**When to use:** the cluster or a node was off or rebooted.

**Prerequisites:** `kubectl` access; three OpenBao unseal keys from the password manager (never paste them in chat or git).

## Steps

1. Check nodes: `kubectl get nodes` (all `Ready`).
2. **Unseal OpenBao**: the Homepage dot for OpenBao is red while sealed. Run three times, with
   three different unseal keys from the password manager:
   ```bash
   kubectl -n openbao exec -it openbao-0 -- bao operator unseal
   ```
   The https page of OpenBao gives 503 while it is sealed (Traefik skips a pod that is not ready), so use this command.
   Apps keep working while sealed (their Secrets are already synced); only new/changed secrets wait.
3. Check for stuck pods: `kubectl get pods -A | grep -vE 'Running|Completed'`.

## Verify

`kubectl get nodes` all `Ready`; Homepage dot for OpenBao green; no stuck pods (command in step 3).

## Undo

Nothing to undo. If a full shutdown was planned, use [../maintenance/README.md](../maintenance/README.md).

## Related

[incidents](../incidents/README.md), [maintenance runbook](../maintenance/README.md)
