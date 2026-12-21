# Add an internal HTTPS name for an app

**When to use:** an app needs `https://<app>.home.cedricschippers.dev`. Public hostnames, Cloudflare and DNS need the owner's yes.

**Prerequisites:** The app has a Service; the wildcard certificate already covers `*.home`.

## Steps

Add a rule to `apps/platform/traefik/ingresses.yaml`:
```yaml
- host: <app>.home.cedricschippers.dev
  http: {paths: [{path: /, pathType: Prefix, backend: {service: {name: <svc>, port: {number: <port>}}}}]}
```
The wildcard certificate and DNS already cover every `*.home` name. For an app without its own
login, add the annotation
`traefik.ingress.kubernetes.io/router.middlewares: <ns>-basic-auth@kubernetescrd` and create
the middleware + secret in that namespace (see the existing ones). If the namespace has a
NetworkPolicy, Traefik is already allowed.

## Verify

`curl -I https://<app>.home.cedricschippers.dev` returns 200/302; the Homepage tile (if any) is green.

## Undo

Remove the rule from `apps/platform/traefik/ingresses.yaml` and push.

## Related

[add-a-new-app.md](add-a-new-app.md)
