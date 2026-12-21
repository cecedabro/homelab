# <app name>

Copy this file to `apps/<name>/README.md` and keep every heading. Short and true beats long; write "none" or
"unknown" instead of leaving a heading out. Delete this paragraph.

## Purpose and URL
## Owner area
(main infrastructure, media, music, monitoring, ruilingen, agents/weatherstation; protected apps are listed in AGENTS.md)
## Deployment
(Helm via Flux HelmRelease in `apps/platform/flux/helmreleases.yaml`, or plain manifests listed in `apps/kustomization.yaml`; files in this folder)
## Namespace and node pinning
## Storage and backup group
## Secrets (OpenBao paths)
## Network policy
## How to restart
## Dependencies
## Known gotchas and incidents
## How to verify it works
