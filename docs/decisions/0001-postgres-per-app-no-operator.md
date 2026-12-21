# Postgres per app as a plain StatefulSet, no operator

Status: accepted (decision already in force when written, 2026-12-21).

## Context
Ruilingen, weatherstation, woodshed, scrum-agent and the portfolio need a relational database; Ruilingen moved from SQLite to Postgres on 2026-12-20.

## Decision
Each app gets its own `postgres:16` StatefulSet in its namespace (`postgres.yaml`), with a Longhorn PVC, credentials from OpenBao via ExternalSecret, and an app-only NetworkPolicy. No Postgres operator.

## Why
Few small databases, one owner; an operator adds CRDs, upgrades and failure modes for little gain. Per-app isolation keeps one app's problem away from the others.

## Consequences
Backups are Longhorn backups plus (Ruilingen) hourly `pg_dump -Fc` into a dump PVC; major-version upgrades are manual dump and restore. Restore drills: docs/runbooks/restore-a-postgres-dump.md.
