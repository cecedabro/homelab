# CI check red on every push: "INDEX.md is stale"

- **Date noticed:** 2026-12-23 15:25
- **Status:** Fixed
- **Affected:** the GitHub `check` workflow of this repo
- **Noticed by:** Cédric

## Symptom
Every push to main failed since 2026-12-22 (last green: bb532a5), while `scripts/check.sh` passed on the Mac.
Log: `docs/changes/INDEX.md is stale` and `docs/TIMELINE.md is stale`.

## Impact
No effect on the cluster: Flux does not wait for this check. A real mistake would not have stood out.

## Investigation
- All other steps of the check passed (schema, repo rules, shell scripts).
- Same script in an Ubuntu container: identical output with mawk, one different line with gawk and `LANG=C.UTF-8`.
- That line is change row 2026-12-22-9: longer than 110 characters and with an "é" in it.

## Cause
`scripts/changes-index.sh` cuts summaries at 110 with awk. gawk counts characters in a UTF-8 locale, the awk of
macOS counts bytes, so a long row with an "é" is cut one letter earlier on the Mac than on GitHub.

## Fix
`export LC_ALL=C` at the top of `scripts/changes-index.sh`: bytes everywhere.

## Verification
The script's `--check` passes on macOS and in Ubuntu with gawk on the same files.

## Next time (quick check + fix)
`gh run list -L 5`, then `gh run view <id> --log-failed`. Green on the Mac and red on GitHub: rerun the step in an
`ubuntu:24.04` container with gawk installed.

## Prevention / follow-ups
- Look at the GitHub result after a push, not only at the local `scripts/check.sh`.

## Recurrences
