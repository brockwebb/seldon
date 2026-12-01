# RESULT: SEL-082, a filing a return closes records that return, and the README test reads the lazy group's command list

**Task:** `cc_tasks/2026-12-01_sel_082_a_filing_a_return_closes_records_that_return_and_the_readme_test_reads_the_lazy_groups_command_list.md`
(`b0ce4240`). **Branch:** `worktree-rosy-dancing-hearth`, base `4ea60082`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`2026-12-01_sel_082_*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-006 F-02 and F-08. Both Issues are now disposition `fixed`, with `REMEDIATED_BY` this task and
their tests as `VERIFIED_BY`. The event store is committed with this RESULT.

| Finding | Issue |
|---|---|
| F-02 | `45fa4a11-77ea-4736-9e30-18a1e92d15a8` |
| F-08 | `aac3dee8-bf31-4eac-ae95-a136e6a2fa53` |

There is no `CHANGES` link. The closure rule (AD-036-R16, R17 and R18 as amended by AD-036-R36) is unchanged. This
task records which return closed a filing and does not reopen the rule; REVIEW-006 F-01 declined that.
**Decisions:** none.

Recall used: seldon:AD-036-R36, seldon:2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26_RESULT

(AD-036-R36 is why `answers_external` now names every filing the one return answers. SEL-074's re-run test shape and
fixtures (`pair`, `_filing`, `_answering`) are reused for the red test.)

## Part A

### F-02: the closure names its return

- `close_filing` (`seldon/core/returns.py`) now uses `rel_path`. It plans one property update on the filing and passes
  it to `walk_to_completed(after=[...])`, so the update lands in the same ledger append as the walk (SEL-007's one
  append). The update sets:
  - `closed_by_return = <consumer>:<return file>`
  - `closed_by_task = <producer>:<answering task id>`

  A filing is therefore never `completed` by a return without these two properties. `task_id` is a new required
  keyword argument; `_close_each` is the only caller. `walk_to_completed` already accepted `after`, so
  `seldon/core/artifacts.py` did not change.
- After the closures, `_close_each` calls the new `record_answers`. It appends every filing the return answers to the
  answering task's `answers_external`, keeping order and never naming a filing twice (`merge_answers`). It prints
  `task <id> now answers <qualified>` when it adds one. The task said "every filing `_close_each` closes". I recorded
  every filing the return answers, which is a superset: it includes a filing an earlier run already closed, and a
  filing in another repository's graph. The property's declared meaning is "the filings this task answers", and
  registration already records filings of both kinds. The answering task is looked up in this repository's graph; if
  it is missing, a `ReturnError` names it.
- `seldon/domain/research.yaml` declares `closed_by_return` and `closed_by_task` (category `system`) on ResearchTask.
  The `answers_external` description now says that `--answers` appends to it.
- Prior art: W3C PROV-O `prov:wasInvalidatedBy`. A state change records the activity and entity that caused it; this
  is cited at the new constants.
- `seldon/commands/cc.py` was not changed. Its line 1639 sets `answers_external` at registration, and that stays
  correct. The update happens where the return closes the filings.

### F-08: the README test reads the lazy group's list

- `tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships` now reads
  `cli.list_commands(click.Context(cli))`, Click's documented way to list a group's commands.
- `test_sel082_no_test_reads_a_lazy_groups_commands_for_its_full_list` parses every `tests/**/*.py` file with `ast`. It
  finds names imported from `seldon.cli` that are `LazyGroup` instances and fails on any `<name>.commands` read. A
  read used as the first argument of `setitem`/`delitem` is exempt: `test_prune002_go_generated.py:51` adds a probe that
  way, and that writes one entry rather than reading the list. `test_sel082_the_lint_finds_a_planted_read` shows the
  scan finds a planted `set(cli.commands)` and skips the `setitem` beside it.

### Red first

Before the fix, against `4ea60082` plus the new test file:

- The `-k sel082` run had 3 failures and 2 errors. The 2 errors were a missing `domain_config` fixture import in my
  test file, fixed before the red run below.
- Second red run: `answers_external` was `None` on the task with no Answers header, and `RT.CLOSED_BY_RETURN` did not
  exist. The lint reported `tests/test_sel073_part_b.py:244`.
- `test_part_b_every_command_the_readme_names_ships` run alone (`-p no:randomly -p no:xdist`) failed.

### Acceptance

- `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel082"`: 6 passed.
- `... pytest tests/test_sel073_part_b.py::test_part_b_every_command_the_readme_names_ships -q -p no:cacheprovider -p no:randomly -p no:xdist`: 1 passed.
- Full suite at `-n 6` on commit `bcea6e9b`: 4,301 passed, 8 skipped, 24 min 17 s, EXIT=0.

## Spend

117k tokens at `part-complete --part A` (its measured reading; wall 1,835 s), against an estimate of 300k. No model calls of its own; no network.
