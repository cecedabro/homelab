# Change log (one file per month)

Every cluster change gets one table row in `docs/changes/changes-YYYY-MM.md` of the month it happened, with undo
steps. Nothing is ever deleted or shortened here: this is the permanent record.

## Row format
Tables have three columns: `Change | Where | Undo`. Start the first cell with an anchor and one category tag:

```
| <a id="2026-12-21-3"></a>[app-change] What changed (date, who asked, details) | files or live place | undo steps |
```
- Anchor id = `YYYY-MM-DD-N` (date of the change, N = next free number that day in the file).
- Tags: `[app-new]` `[app-change]` `[incident]` `[node]` `[storage]` `[network]` `[secret]` `[monitoring]`
  `[backup]` `[ruilingen]` `[docs]`. One tag per row; pick the main one.
- Put the date of the change in the first cell text too, e.g. `(2026-12-21, ...)`. Say when a secret was made by hand.
- New month: create the file with a `# Changes of <Month> <Year>` heading and a `| Change | Where | Undo |` table.

## Index and timeline
Run `scripts/changes-index.sh` after editing a log. It rebuilds [INDEX.md](INDEX.md) (one table per category) and
[../TIMELINE.md](../TIMELINE.md) (changes and incidents by date). `scripts/check.sh` and CI fail when they are stale.

## History
`docs/changes-2026-10.md` used to hold all rows from October to December 2026. It was split by entry date on
2026-12-21 into the month files here and is now a stub that links to them, so old links keep working.
