# Secrets: add, change, find

**When to use:** adding or changing a secret value, or finding where a credential lives. Any new or changed OpenBao path needs the owner's yes. Never print values.

**Prerequisites:** OpenBao unsealed; token login in the OpenBao UI.

## Steps

Add or change a value in the OpenBao UI (https://openbao.home.cedricschippers.dev, token
login), then either wait up to an hour or force the sync:
```bash
kubectl -n <ns> annotate externalsecret <name> force-sync=$(date +%s) --overwrite
```
Apps that read a secret only at start (Grafana admin, Nextcloud admin, gluetun, cloudflared)
need a restart; Grafana and Nextcloud also need their password reset inside the app (commands
in their `externalsecret.yaml`).
New secret: put it in OpenBao, copy an existing `externalsecret.yaml`, change namespace/name/
path/keys, apply, and check `kubectl get externalsecret -A` shows `SecretSynced`.

### Credentials (where to find them)

| What | Where |
|---|---|
| OpenBao root token, unseal keys | password manager only |
| Grafana admin | OpenBao `monitoring/grafana` |
| Nextcloud admin | OpenBao `nextcloud/nextcloud-admin` |
| Longhorn/Prometheus/Alertmanager login | OpenBao `monitoring/dashboard-login` |
| ntfy topic (alerts) | OpenBao `monitoring/ntfy` |
| k3s backup passphrase | OpenBao `kube-system/k3s-backup` (+ password manager) |
| B2 key + crypt password (off-site) | OpenBao `backup/b2` (+ password manager: needed to restore if the cluster is gone) |

## Verify

`kubectl get externalsecret -A` shows `SecretSynced`; restart apps that read the secret only at start.

## Undo

Restore the previous value in OpenBao (KV v2 keeps versions) and force-sync.

## Related

[../architecture/secrets.md](../architecture/secrets.md)
