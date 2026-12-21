# MetalLB instead of the k3s ServiceLB

Status: accepted (decision already in force when written, 2026-12-21).

## Context
k3s ships ServiceLB, which uses node ports and host IPs.

## Decision
ServiceLB is disabled (`disable: [servicelb]` in `/etc/rancher/k3s/config.yaml` on cp-01); MetalLB (L2) hands out 192.168.50.100-200.

## Why
Stable per-service IPs independent of the node, and Traefik at a fixed 192.168.50.100.

## Consequences
Changing the pool affects every service IP. Some legacy LB IPs remain, to be replaced by the https names.
