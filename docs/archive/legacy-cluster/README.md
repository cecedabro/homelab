# Legacy files from the old `cluster/` and `infrastructure/` folders

Kept for history, **not applied by Flux** (the folders were not referenced by `clusters/homelab/kustomization.yaml`):
- `metallb-config.yaml`: the first MetalLB pool/advertisement export. Superseded by `apps/platform/metallb/address-pool.yaml`.
- `longhorn-values-empty.yaml`: an empty file (0 bytes). The real values are `apps/platform/longhorn/values.yaml`.
