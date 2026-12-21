# One OpenBao with manual unseal

Status: accepted (decision already in force when written, 2026-12-21).

## Context
Secrets must stay out of git; the cluster is small and run by one person.

## Decision
A single OpenBao (Helm, namespace `openbao`) with Shamir manual unseal, read through External Secrets with a read-only policy.

## Why
Simple, no cloud KMS cost; apps keep running while it is sealed because their Secrets are already synced.

## Consequences
After a restart or power cut someone must unseal (3 keys in the password manager). New or changed secrets wait while sealed. Flux's write deploy key lives outside OpenBao (needed before anything else syncs).
