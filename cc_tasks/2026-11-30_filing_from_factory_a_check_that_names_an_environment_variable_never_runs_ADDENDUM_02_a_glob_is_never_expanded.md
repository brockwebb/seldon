# Filing from factory, ADDENDUM 02: a glob in a check is never expanded, and a check that names a file only another branch brings is reported as unrunnable

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-01
**Reporter:** factory OODA-130 (the coordinator's check-in), from the lesson signal `check_unrunnable:missing_file`
(4 episodes in 30 days: critical-thinking-ai 2, factory 1, seldon 1; the last 2026-11-30T09:32:40Z; DN-006 decision 2).
**Amends:** the base filing's "What factory asks", by widening it again (ADDENDUM 01 added list operators). Nothing
else changes.

## What was experienced

factory FAC-78 (`745eab84`) had the check

`ls /Users/brock/kg-archive/factory-kg/built/exports/factory_kg_graph_20261129_fac76_*.json`

At 2026-11-28T23:26:31Z the Stop gate recorded it `unrunnable` with reason `check_unrunnable_missing_file` and
`missing: [".../factory_kg_graph_20261129_fac76_*.json"]` (factory `seldon_events.jsonl` line 5075). `check_argv`
splits with `shlex.split` and runs without a shell, so `*` reaches `ls` as a literal character and no file of that
name exists, whatever the work wrote. FAC-78 merged only on a later launch.

This is the base filing's cause a third time: shell syntax in a `check:` line, accepted at registration, that can
never mean what its author wrote.

The other three episodes of the kind are not this defect and are recorded here so seldon does not have to re-read
them: critical-thinking-ai CTAI-033R and CTAI-033R2 named `docs/evidence/ctai033/step4e_release.txt` and
`step4f_validate.txt`, files that exist only once the predecessor's kept branch lands, and both replays stopped on a
rebase conflict first (a true absence, reported correctly); seldon SEL-045R (2026-11-24) ran
`sh -c "python -m dotenv -f .env run -- ..."` in a worktree with no `.env`, and none has recurred since.

## What factory asks, widened

The refusal the base filing asks for should also cover a check whose `shlex.split` argv holds an unquoted glob
character (`*`, `?`, `[...]`) outside a `sh -c` string. The refusal names the check, says checks run without a shell
and globs are not expanded, and names the forms that do run: an exact path, or `sh -c "ls .../prefix_*.json"`.
A glob inside quotes given to a program that reads patterns itself (`grep -q "a*b"`, `find . -name "*.json"`) is one
argv word for that program and is not refused; the refusal is only for a bare word that contains a glob character and
is not the argument of a pattern-taking option. If that line is too fine to draw at registration, a warning naming
the word is enough; seldon rules which.
