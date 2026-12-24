# Ruilingen operations

**When to use:** releasing or restarting Ruilingen. Everything except read-only checks needs the owner's yes: other people use it.

**Prerequisites:** `kubectl` access; app README in `apps/`.

## Steps

- **Deploy = release**: in the app repo, `git tag vX.Y.Z && git push origin vX.Y.Z`. CI builds image
  `X.Y.Z`; Flux image automation picks it up within ~5 min, commits the bump here and deploys it.
  Pushes to `main` build images but don't deploy.
- Rollback: set the previous tag on the marked image line in `apps/ruilingen/prod/deployment.yaml`
  (pull first) and push. Migrations only go forward, so going back over a schema change also
  needs the database restored (Postgres: hourly dumps, nightly volume backup), which loses newer data: ask the owner.
- Restart: 2 replicas, so delete one pod, wait until the new one is Ready, then the other: `kubectl -n ruilingen delete pod <pod>`.
  `-l app=ruilingen` takes both down at the same time.
- Test copy (https://test.ruilingen.app, namespace `ruilingen-test`): every build of the `dev` branch is deployed by itself.
- Admin login link: `kubectl -n ruilingen exec deploy/ruilingen -- python -m app.cli admin-link "Name"`.
- Secrets: OpenBao `ruilingen/app` (`SESSION_SECRET`: don't rotate casually, it logs everyone out).

## Verify

App answers on its URL; pods Ready.

## Undo

See the change rows of the app in [../changes/INDEX.md](../changes/INDEX.md).

## Related

[incidents](../incidents/README.md)
