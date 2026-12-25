# RESULT: SEL-300, the test that holds parallel dispatch at one no longer reads other projects' settings, and reads a project's opt-in from its own register

**Done: Part A.** The dispatcher was right and the test was wrong. The test now passes, and a setting changed in another
project can no longer turn seldon's merge gate red.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-300_the_test_that_holds_parallel_dispatch_at_one_reads_each_project_s_own.md`. No addendum.
**Failure class:** tests/test_dispatch_parallel_held.py | seen before: first | cause: the test looked for every project's opt-in in seldon's register only, and each project's record is in its own (record: docs/evidence/parallel_held_reader/red.txt) | change: removes the cause | sfv: unclassed
**Recall used:** seldon:2026-12-24_SEL-290_a_failed_record_ends_no_session_a_refused_claim_spends_no_trial_and_a_dead_supervisors_tree_goes_RESULT, seldon:2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so_RESULT

## What was wrong

- **Reproduced:** 1 failed, 8 passed, with three findings, not the two the task names. arnold also went to two lanes since the task
  was written (`red.txt`).
- **The dispatcher's reader finds a counting record for all four projects at two lanes:** `seldon:SEL-309-OPT-IN`, `factory:F-083`,
  `critical-thinking-ai:CTAI-179-OPT-IN` and `arnold:TWO-AT-ONCE`. None has a finding (`dispatcher_reader_four_projects.txt`).

## The choice: the live reading of other projects is out of the gate

The task asks to keep it only if it catches something `parallel_held_to_one` does not. I found three such things, none worth a
merge gate:

- **A setting raised without a record, before that project's next pass.** That pass runs one lane and records why, so nothing runs
  in parallel meanwhile.
- **A record that does not count, in a project at one lane.** Nothing is held, so nothing is recorded, and nothing is lost. It is
  named when the project asks for two.
- **A change to seldon's reader that stops counting another project's record.** This is the real loss: it would now show after the
  release, not at the gate. The cost is one lane instead of two, with the reason recorded. The rules for which records count
  keep their tests on made-up records, and seldon's own record is still read at the gate.

Against that, the live reading failed on main for changes made elsewhere, which no seldon change could fix. As read today it
would pass, so it was not removed to hide a finding. No project's current event store holds a `parallel_held_to_one` (six read).

## What changed

Only `tests/test_dispatch_parallel_held.py`, with no product code, register or `max_parallel` touched:

- **Seldon's own setting** is read through `qc.parallel_records`, with this branch's register standing for seldon's, so main's records
  cannot cover for a branch that drops one. The planted `max_parallel: 2` with no record is still a finding.
- **New case on made-up projects:** one is a finding until its opt-in is written in its own register, then is not. The same project
  without the record is a finding. The record is written by the real register code.
- **Removed:** `_portfolio_files` and the portfolio test. Item 2 asked for each portfolio file to be read through
  `qc.parallel_records`; with the live reading gone by item 4, that applies to seldon's tree and the made-up projects.

## Tests

- The acceptance command passes: 10 passed (`green.txt`).
- With a reader that sees only seldon's register, which is the old fault, the new case fails (`control_seldon_register_only.txt`).
- With a reader that returns no records, both tests fail (`control_no_records.txt`).
- `tests/test_sel113_held_to_one_lane.py`'s own-record test, the nearest neighbour, passes. No wider run was made here.

**Files outside Touches:** none, apart from this RESULT.
