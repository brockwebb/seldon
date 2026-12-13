# RESULT: SEL-239, seam 11 REFUTED, Part B not built: the reads it would move are 0.48 s alone across the five tests, under the plan's 10 s

**Seconds re-read:** each of the five tests ran alone three times on the base, at a load average of about 7 to 8.5.
Their call phases sum to **6.00 s**: test 9 0.20, test 10 0.30, test 19 2.85, test 20 0.62, test 21 2.03. The plan
said about 45 s for these tests; that was SEL-172's gate time (42.3 s), and they took 14.9 s alone then, before seams
1 to 3 landed. The five tests make 14 passes. The two suppressions run 13 times (2 `_stop_already_observed`, 11
`_lease_acquisition_already_refused`), and their event-store reads take **0.005 s** in all; their own logic is under
0.1 ms a call. Pass entry's reads before the lease (the environment's key, the stop files, the standing-condition state
files, the config-unreadable state file) take **0.47 s**, most of it `config_path`'s worktree anchor. The commit gate's
`ensure_installed` runs 11 times and takes 2.83 s (about 0.25 s a pass, eight git calls). It is counted only as an
upper bound: it is not a rule over the last events, and it writes, so the seam would not move it.
**Predicted against found:** the task's bound was "refuted if under 10 test-seconds". The moved reads take 0.005 s
(store) to 0.48 s (all pass-entry reads) alone, about 1.5 s at SEL-172's per-test gate ratios (1.3x to 4.1x). Even the
loose upper bound with the gate check is 3.30 s alone (3.44 s worst run), and the five tests' whole call phases are
6.0 s alone. So the seam is **refuted**, by a factor of 20 alone at the widest reading of "moved". Building it would
save almost nothing, because passing facts in moves the reads to the caller and does not remove them. As with seams 9
and 10, the plan's seconds were the tests' whole gate time.
**Built:** nothing. No file under `seldon/` or `tests/` changed.
**Seconds before and after:** none (`before_after.md`, one paragraph). No SEL-169 seeds were re-run, since no file
they cover changed.

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-239_seam_11_standing_conditions_and_pass_entry_become_rules_over_the_last_events.md`
(task 13ce27c5, no addenda).
**Governing:** AD-041 R7, R8; plan item 11 and its re-read rule
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).
**Evidence:** `docs/evidence/seam11_standing_conditions/`:
- `prediction.md`: the table, the bounds, the verdict, why the 45 s did not hold, and what is left for later;
- `before_after.md`: not built;
- `base_three_runs.jsonl`: 15 lines, one per test per run, with each function's calls and seconds;
- `base_three_runs_durations.txt`: pytest's call-phase seconds for the same 15 runs;
- `measure_plugin.py`: the pytest plugin (SEL-238's form; the store read is charged only while a suppression is on
  the stack);
- `run_alone.sh`: runs each test in its own process.

**Commits:**
1. `60131593`: the plan's W11 `Filed as` cell, committed alone as Part A step 1 asks.
2. `f0a8554c`: the evidence.
3. `45b46e81`: plan item 11's "Refuted, not built (SEL-239)" note, and the W11 row's line.
4. This RESULT.

`seldon dispatch part-complete` was recorded for Part A, and for Part B after this RESULT's commit. B's check reads
`before_after.md`.

Recall used: seldon:2026-12-13_SEL-238_seam_10_reconcile_s_classify_becomes_a_pure_function_of_entri_RESULT

- **SEL-238** gave the method and the form: the plugin that charges a read to a function only while it is on the
  stack, the bound set on the moved reads rather than the tests' gate time, and the refuted-seam record (a verdict in
  the first line, a short `before_after.md`, a plan note and the W row's line). Its finding that tests 31 and 35 spend
  their time outside `classify` was honoured: neither is counted here.

## Found, for a later task

- **`hooks.ensure_installed` is the largest cost at pass entry:** about 0.25 s a pass (`toplevel`, then `status`'s
  config and `rev-parse` reads), asked on every pass before the lease, and 51 % of the held-lease passes here (2.83 of
  5.51 s of `_dispatch_once`). It is a port's question asked again each pass, not a rule seam. It could be taken up
  with the release, promotion and check-in ordering the plan leaves until after item 12, or in the workspace port's
  pass scope (SEL-192).
- `_push_unless_tried` after a held lease is about 0.12 s a pass (1.30 s across 11 passes).
- `config_path`'s worktree anchor costs about 27 ms a call, and a pass asks it several times.
