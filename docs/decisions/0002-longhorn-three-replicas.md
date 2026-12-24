# Longhorn with 3 replicas, nightly backups to the NAS and B2

Status: accepted (decision already in force when written, 2026-12-21).

## Context
App volumes need to survive the loss of a node; the NAS has no redundancy.

## Decision
Longhorn is the default StorageClass with 3 replicas across the Longhorn nodes, daily backup at 02:00 (7 kept) to the NAS, weekly fstrim, and an encrypted nightly copy of the backups to Backblaze B2. Prometheus has its own group without backups (in practice it is also in the default group and is backed up; seen 2026-12-24).

## Why
Replicas cover node failure; backups cover mistakes and volume loss; B2 covers loss of the NAS.

## Consequences
Three copies cost disk space on each node and `storageOverProvisioningPercentage` is 150. Media on the NAS is not replicated or backed up (LVM linear, no redundancy: RAID is an open project).
