# SEL-113: a pass whose parallel opt-in does not count runs at one lane and says so, and every repository's opt-in is read

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** SEL-105 (seldon's rulings on seven waiting filings), ruling on filing `a16f4a24`.
**Answers:** seldon:2026-12-01_filing_from_factory_a_seldon_merge_changed_how_the_opt_in_record_is_read_and_the_factory_dispatcher_refused_every_pass_for_57_minutes
**Filing answered:** `a16f4a24`, `cc_tasks/2026-12-01_filing_from_factory_a_seldon_merge_changed_how_the_opt_in_record_is_read_and_the_factory_dispatcher_refused_every_pass_for_57_minutes.md`.
**Governing:** AD-037-R9 as amended (ADDENDUM 10; SEL-083 and SEL-086: the opt-in record states its baseline as `seldon dispatch status` prints it, read by `qc._BASELINE_RE`); AD-034 (one task at a time until a project opts in). The ruling, from SEL-105 (`docs/evidence/sel105/rulings.md`): R9 says parallel dispatch **stays at 1** until a project opts in; it does not say the dispatcher stops. `_pass` refuses every pass `parallel_not_opted_in` when `max_parallel > 1` and the opt-in does not count, which is stronger than the rule and cost factory all dispatch, its own check-ins included, for 57 minutes on 2026-12-01. A pass in that state runs as the serial pass (`max_parallel` 1, which already runs each task in its own worktree, seldon.yaml FRICTION-002 comment) and records each time that it was held to one lane and why. This is graceful degradation to the safe mode, which is fail-safe here because one lane is the state R9 itself names as safe (Saltzer and Schroeder 1975, fail-safe defaults; the failure of the check does not widen what is allowed, and does not remove the base service).
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.5M tokens. Basis: the build reference class (377 tasks, 2026-12-03) has actual median 226k and 80th percentile 351k; this has two Parts. Also measured with `stations.session_tokens` on seldon's dispatch logs: SEL-086 (R9 readings, the pass lease) 0.15M, sel_083 (the R9 cap SEL-083 changed) 0.23M, SEL-098 (opt-in at the merge) 0.29M; two Parts, the pass and a read over every registered repository, both against the serial transcript test (`tests/test_dispatch_serial_transcript.py`).
**Parts:** A 0.65, B 0.35.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/core/qc.py, tests/test_sel113_held_to_one_lane.py, docs/evidence/sel113/, docs/decisions/

The overlapping filing `cc_tasks/2026-12-02_filing_from_factory_a_pass_that_cannot_read_its_opt_in_refuses_the_check_in_and_deferrals_are_written_only_to_a_rotating_log.md`
asks this in its item 1 and three other things (stuck streaks for repeated `not_a_candidate`, deferrals as events,
a model role). This task does item 1's first half only and does not answer that filing; its other items wait for
their own ruling.

## Part A: held to one lane, not refused

1. Write the test first (`tests/test_sel113_held_to_one_lane.py`) and see it fail: a project with
   `dispatch.max_parallel: 2` whose R9 record does not count (no baseline line; another window; an undated record)
   gets a pass that evaluates and launches as the serial pass would, and one event `parallel_held_to_one` carrying
   `max_parallel`, `held_by`, `stations_not_live` and the `parallel_findings` line naming the record that does not
   count. A project with a counting record still goes to `pass_parallel`; a project at `max_parallel: 1` is unchanged
   and writes no such event (the serial transcript test still passes unmodified).
2. Change `_pass` in `seldon/commands/dispatch.py`: in place of the `dispatch_refused` return, emit
   `parallel_held_to_one`, print the same reason on stderr with "held to one lane" in place of "refused", and continue
   into the serial pass with `max_parallel` 1 for this pass only. `seldon dispatch status` prints the held state where
   it prints the opt-in today.
3. Record the rule as an amendment anchored at AD-037-R9 in the decision register.

Acceptance:
- `check: pytest tests/test_sel113_held_to_one_lane.py tests/test_dispatch_serial_transcript.py -q` passes.
- `check: grep -q parallel_held_to_one seldon/commands/dispatch.py` passes.

## Part B: every registered repository's opt-in, read now

1. Write a zero-token script that, for every repository in seldon's registry (`seldon dispatch status --portfolio`
   or the registry it reads), reads its `seldon.yaml` `dispatch.max_parallel` and its R9 readings with
   `qc.parallel_readings` and `qc.parallel_findings`, and writes `docs/evidence/sel113/opt_ins.md`: one row per
   repository with its `max_parallel`, each R9 record's id, whether it counts, and the finding if it does not. This is
   the filing's item 4 (factory checked only its own).
2. Add a test whose name carries `own_records` that runs `parallel_findings` over this repository's own `seldon.yaml` and records and fails on any
   finding, so a change to the reader that withdraws seldon's own record fails seldon's gate.
3. Name in the RESULT every repository whose record does not count, in a `For <repository>` line each; do not edit
   another repository's records.

Acceptance:
- `check: test -f docs/evidence/sel113/opt_ins.md` passes.
- `check: pytest tests/test_sel113_held_to_one_lane.py -q -k own_records` passes.

## What NOT to do

- Do not loosen `_BASELINE_RE` or what counts as an opt-in; a record that does not count still allows one lane only.
- Do not answer the overlapping filing above, or its watchdog, streak or deferral items.
- Edit no other repository's register or `seldon.yaml`.
- Write no `for_operator` item.
