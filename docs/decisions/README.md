# Decisions (short ADRs)

One file per decision already taken: context, decision, why, consequences. Add a new file `NNNN-slug.md` when a
choice would otherwise be re-argued. Write only what is known; mark unknowns.

| # | Decision |
|---|---|
| [0001](0001-postgres-per-app-no-operator.md) | Postgres per app as a plain StatefulSet, no operator |
| [0002](0002-longhorn-three-replicas.md) | Longhorn with 3 replicas, nightly backups to the NAS and B2 |
| [0003](0003-metallb-instead-of-servicelb.md) | MetalLB instead of the k3s ServiceLB |
| [0004](0004-flux-prune-false.md) | Flux with `prune: false` |
| [0005](0005-one-openbao.md) | One OpenBao with manual unseal |
