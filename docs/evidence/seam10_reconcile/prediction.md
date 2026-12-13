# SEL-238 Part A: seam 10 (reconcile's `classify`) re-read before building it. REFUTED, Part B not built.

**Date:** 2026-12-12 (task dated 2026-12-13). **By:** the SEL-238 session, on the base (`7ddd1072`, plus only this
task's `Filed as` cell, `662eae1b`), before any code change. **Governing:** plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 10 and its rule that a
landed seam changes the costs of the ones after it, so this item's numbers are re-read first; AD-041-R7; SEL-227's
lesson that the plan's seconds for items 9 to 12 are the tests' whole gate time, so the bound is set on the reads the
seam moves.

## What was measured, and how

The plan's item 10 turns `seldon/core/reconcile.py:classify` into a pure function of entries, texts and the time: the
caller would read the file texts and mtimes and pass them in. The reads `classify` makes itself, and so the reads the
seam would move out of it, are:

- git: `dirty_entries` (`git status --porcelain -z`, when the caller passes no entries, which every caller does
  today), and `_head_bytes` (`git show HEAD:<path>`) inside `appended_rows` and `cadence_only`;
- file texts: `appended_rows` (a JSONL store), `cadence_only` (seldon.yaml), `filing_path` (a cc_tasks file's header),
  the hook file compared with seldon's text, and `seldon_hook_scripts` (seldon's own hook texts);
- configuration reads: `governed_paths`, `_desktop_allowlist`, `desktop_quiet_s`;
- mtimes: `_quiet_for`.

All of them are counted as "moved" here, an upper bound: `governed_paths` and the configuration reads would stay
cheap reads of the parsed config whichever side made them.

`measure_plugin.py` (a pytest plugin in this directory) wraps `classify` and each helper above at module level, and
charges a helper's time to `classify` only while `classify` is on the stack. Outside `classify` it times
`_reconcile`, `reconcile.reconcile`, `_unreconciled`, `_registered_files` and the in-flight precondition
(`_claim_in_flight`, `_claims_in_flight`), kept apart as the task asks. `run_alone.sh` runs each test in its own
pytest process. Three runs, serial, load average about 11 to 16 (other dispatched sessions running). Raw lines:
`base_three_runs.jsonl` (15 lines) and `base_three_runs_durations.txt` (pytest's call-phase seconds). The counts were
identical in all three runs.

## Seconds and calls, the mean of three runs alone

`call s` is the test's call phase (pytest `--durations`); `moved s` is the wall time of every read listed above made
inside `classify`, summed over the test; `max` the largest of the three runs; `git status s` the share of it that is
`dirty_entries`; `precondition s` is `_claim_in_flight` plus `_claims_in_flight`, outside `classify`.

| test (plan number) | call s | `classify` calls | git status | `filing_path` | `_quiet_for` | moved s | max | git status s | `classify` s | precondition s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `test_an_untracked_addendum_beside_a_registered_task_is_committed_with_it` (28) | 7.17 | 3 | 3 | 0 | 0 | 0.174 | 0.217 | 0.149 | 0.174 | 0.027 |
| `test_the_dispatcher_commits_nothing_else_that_is_lying_in_the_checkout` (30) | 2.51 | 2 | 2 | 4 | 2 | 0.103 | 0.163 | 0.070 | 0.103 | 0.031 |
| `test_a_registered_file_that_is_already_tracked_is_not_committed_again` (31) | 1.13 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.028 |
| `test_the_dispatcher_does_not_commit_into_a_checkout_a_claim_is_in_flight_in` (32) | 1.58 | 1 | 1 | 0 | 0 | 0.062 | 0.096 | 0.027 | 0.062 | 0.035 |
| `test_a_record_is_not_committed_while_a_claim_is_in_flight` (35) | 5.05 | 0 | 0 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.032 |
| **total** | **17.45** | 6 | 6 | 4 | 2 | **0.34** | 0.48 (worst run) | 0.25 | 0.34 | 0.15 |

`appended_rows`, `cadence_only` and the hook-file read were not reached in any of the five tests: in tests 28 and 30
the fixture gitignores the event store, and no test dirties seldon.yaml or a hook. `classify`'s own time (0.34 s) is
all in the reads; its logic is under a millisecond a call.

Tests 31 and 35 never call `classify`: test 31 is a `--dry-run` pass (no reconcile), and in test 35 a claim is in
flight, so `_reconcile` is skipped and the tree is clean when c7 reads it. Their class in
`docs/evidence/sel183/classification_launch.md` (R2, "`classify` (trigger is `untracked`)" for 31) is the rule the
test names, not code the test runs: neither would move under this seam. Test 32 calls `classify` once, through
`_unreconciled` (c7's naming of a tree the claim keeps dirty), not through the reconcile.

## The prediction, with bounds

- **Saving if built:** at most the reads themselves, **0.34 s** alone across the five tests (0.48 s in the worst of
  the three runs). Passing texts and mtimes in moves the reads to the caller; it does not remove them. The caller
  would still ask git status once per `classify` call it makes today (the reconcile, `_unreconciled`, and the
  re-classify after a Desktop commit), so the reachable saving is near **zero**: at most the second `git status` a
  pass makes when `_reconcile` and `_written_after` both classify (about 0.03 to 0.05 s per such test).
- **In gate terms:** SEL-172's gate ran these tests at 1.4x to 2.7x their alone seconds then
  (`classification_launch.md` rows 28 to 35: 18.5 → 29.8, 2.3 → 6.3). At 6x the bound is **under 3 s**.
- **Refuted if** the reads the seam moves account for under 10 test-seconds across those tests now. **They account for
  0.34 s alone and under 3 s at any measured gate load: refuted**, by a factor of 3 at least, and the saving the seam
  could reach is a small part of that.

## Why the plan's 61 s did not hold

The 61 s is the five tests' whole gate time in SEL-172's JUnit (29.8 + 5.6 + 6.3 + 7.5 + 11.7). Alone, they now take
17.45 s together; seams 1 to 3 removed the probe, the scaffold build and the repeated common-directory asking. Of the
17.45 s, `classify` is 0.34 s (1.9 %). `_reconcile` as a whole is about 1.0 s in each of tests 28 and 30, nearly all
of it the commits `reconcile` makes after `classify` (one per class), which the seam does not touch. The rest is the
pass around it: the scaffold project, the registration (in test 35 the self-committing `register_task_file`), the event store, the graph, and in test 28 the
claim, launch and finish of a stub child. The rule claims the plan meant to move are already in-process-testable: `classify`
takes `entries` as an argument, and its git and file reads are module functions a test can replace.

## Left for a later task (not built here)

- Nothing in `classify` is worth a task. The `_reconcile` precondition (the in-flight claim read) is 0.15 s across the
  five tests, about 15 ms a read; the task keeps it apart for a later item, and these numbers say it is not a seam.
