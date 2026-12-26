# RESULT: SEL-314, a pass and a finish record how long each of their steps took

**Done: Part A.** Every step of a pass and of a finish now writes one row, with its name and its seconds, to the repository's lock journal,
`.seldon/lock_journal.jsonl`. The rows of one hold add up to the time the lock was held. Nothing reads them to decide anything.

**It is not known yet which step takes the time.** The first reading is from a scratch project, and it shows no step above half. Factory's own passes have to answer.

**It is not running yet.** It starts with the first seldon release that holds this change. Factory will get it later than that: its last four release trials failed.

**Date:** 2026-12-26. **Task:** `cc_tasks/2026-12-25_SEL-314_a_pass_and_a_finish_record_how_long_each_of_their_steps_took.md`, with ADDENDUM 01 (the finished work lands from its kept branch).

**Failure class:** factory:queue | seen before: 6 (seldon:SEL-217, seldon:SEL-218, factory:FAC-373, factory:FAC-397, seldon:SEL-237, factory:FAC-407) | cause: no single step found yet: in the first reading, two launching passes over a scratch project, the largest step held 36 % and 40 % of the time between the lease and the claim; the cause on factory is read from its first 20 launching passes on a release with this change, about one day after factory moves to it, and that day is not set because its last four release trials failed (record: docs/evidence/pass_step_times/first_reading.md; factory event store `release_trial` 2026-12-25T22:54:46Z, 2026-12-26T01:08:24Z, 2026-12-26T07:46:49Z and 2026-12-26T12:50:32Z) | change: catches its effects | sfv: none (no state of the pipeline was lost, invented or superseded; a duration that no record kept)
Recall used: seldon:LESSON-004

## The number to read afterwards

The largest step's share of the time from the lease to the first claim, per launching pass, over factory's first 20 such passes:

    python docs/evidence/pass_step_times/read_steps.py /Users/brock/GitHub/factory/.seldon/lock_journal.jsonl --first 20

- **Above 50 % at the median:** the hypothesis holds, and the named step gets its own task.
- **No step above 30 %:** it is refuted. The machine's load is then the whole account, and no change to a pass would shorten it.
- Factory launched in 27 to 41 passes a day from 2026-12-20 to 12-25, so 20 passes are about a day's worth.
- **No task is filed to read it.** DIAG-014's RESULT names this reading as the one that would settle its question.

## Which lines of the prediction held

| Prediction | Reading |
|---|---|
| The steps add up to the hold within 5 % or 1 s | Held in every test. In the first reading, 7 holds, 0.007 s apart at most |
| One or two steps hold more than half of the lease-to-claim time on a loaded day | Not read yet. The scratch project gave 36 % and 40 %, between the two limits |

## What changed

- **`seldon/core/step_times.py`** times a named step. A step counts only its own time, so a push inside a launch is counted once, as `push`.
- **A killed pass keeps its finished steps**, because each row is written when its step ends. A step that raises is timed too and says what it raised.
- **Time that no step names shows as `pass` or `supervisor`.** A test fails if a command or a graph query of the tested passes runs there.
- **A finish's rows** are under its worktree's lease: session, gate, rebase, completion, return, record, push and the rest. Its removals come after the release.
- **The session is one row.** What its holder does at each five-minute inspection, a lane launch included, is inside it.
- No step was moved, shortened or skipped, and there is no setting. The steps and their names are in `docs/evidence/pass_step_times/read.md`.

## What it costs

A pass writes 28 to 49 short rows and a finish 26 to 28. On a day like factory's 2026-12-25 that is about 1 MB, where the journal has grown about 0.25 MB a day. Nothing
trims that file, before or after this.

## Tests

- **Red first:** the four scenarios failed with no step on record (`red.txt`).
- **Acceptance file:** 8 passed. `tests/test_sel094_lock_times.py`: 6 passed.
- **Neighbouring files:** 24 files, 414 passed: parallel and serial passes, launches, finishes, locks, gates and the serial transcript, whose output is unchanged.
- **The first stop gate failed one test,** `test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge`: both of its tasks had merged and
  completed, and one supervisor was still pushing when the test's 90 s wait ran out, at a load near 150 on 10 cores. This change did not slow it: beside the code
  before SEL-314, three pairs took 240, 189 and 219 s before and 239, 190 and 224 s after (`docs/evidence/pass_step_times/settle.txt`). The 300 s limit I had put
  there is gone. SEL-321 replaced the fixed wait with one that ends on stillness, and main's version of that file stands.
- **The whole suite was not run.** The merge gate selects its own.

**Files outside Touches:** `seldon/core/events.py` (the wait for the store's lock), `seldon/core/worktree.py` (the rebase), `seldon/commands/dispatch_main_run.py` (its two
steps in a pass), `tests/test_sel094_lock_times.py`, which read every row of the journal and now reads the locks' own.

## Still open

- `seldon dispatch regate`, and the pass that can only promote a release, take the lease and record no steps.
- **Two brief commands have no step name,** and both are older than this task. Their time shows as `pass` or `supervisor`: `disk_recheck`'s `git ls-tree` before a
  pass's next launch, and a supervisor's one `git rev-parse` as it starts. The addendum asked for names only on what SEL-315, SEL-316 and SEL-318 added, so I left them.
- **Factory's trials:** three failed in its own test gate, each time on one or two files (`test_factory_code_selection_coverage_map.py` twice, `test_evaluations_register.py`
  and `test_a_repository_that_enters_needs_no_row.py` once each); the one of 07:46Z failed at its smoke step. I did not look into why.

## Landed (ADDENDUM 01)

The four commits of `worktree-enumerated-greeting-rabbit` are on this branch, on top of main `f326a79d`. None had landed before.

**Conflicts: five, two of them not named in the addendum.** Both sides are kept in the four below. The fifth,
`tests/test_sel098_optimistic_launch.py`, was foretold, and main's version was taken whole.

| Where | Resolution |
|---|---|
| `dispatch_worktree.py`, above `_merge` | As the addendum says |
| `dispatch_worktree.py`, the round's wait and its read of main | As the addendum says |
| `dispatch_worktree.py`, the fast-forward (not named) | SEL-315's check of main's red comes first; the `git merge` after it stays inside `STEPS.step("fast_forward")` |
| `seldon/core/worktree.py`, `rebase` (not named) | SEL-319's `keep_onto` stays; `@STEPS.timed()` goes directly above the function, so its second rebase is timed too |

**No step was added.** Nothing SEL-315, SEL-316, SEL-318 or SEL-319 added runs without a name:

- The merge round's new reads run in `merge`, its second rebase in `rebase`, and the kept registrations in `finish_unmerged` or `finish_session`.
- The cleanup of a dead run, and putting back a file whose commit failed, run in `main_run_take_in`, `finish_unmerged` or `finish_session`.
- SEL-316's test of an idle connection is part of the query that needed it.
- **How it was checked:** the callers were read, and a temporary probe, not committed, logged each command and graph query of 95 tests in the test files of those four
  tasks and SEL-307's. Of 3,823 logged, 25 had no step name, all from the two older commands under "Still open". The dead run's cleanup and the put-back were not reached under
  a recording there, so for those two the reading of the callers is the only check.

**Tests on the merged code:**

| Files | Result |
|---|---|
| `test_a_pass_records_how_long_each_step_took.py`, `test_sel094_lock_times.py` | 14 passed |
| `test_sel098_optimistic_launch.py` | 18 passed |
| `test_sel315_a_red_main_stops_the_merge_under_way.py` | 20 passed |
| `test_a_finish_survives_a_neo4j_restart.py` (SEL-316), `test_sel318_a_failed_commit_leaves_the_primary_clean.py` | 32 passed |
| Not asked for: `test_two_lanes_on_a_scheduled_record.py` (SEL-319's, which met this work in a conflict), `test_dispatch_serial_transcript.py` | 19 passed |
