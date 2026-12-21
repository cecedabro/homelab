# Flux with prune: false

Status: accepted (decision already in force when written, 2026-12-21).

## Context
Flux has applied this repo since 2026-10-13; many objects were adopted from hand-made installs.

## Decision
The Kustomization `apps` has `prune: false`: removing a file from git does not delete the object.

## Why
Safety while the GitOps flow was new: a wrong commit cannot delete volumes or namespaces.

## Consequences
Deleting an app needs git removal plus a manual delete (owner's yes). Switching to `prune: true` is on the owner's must-ask list.
