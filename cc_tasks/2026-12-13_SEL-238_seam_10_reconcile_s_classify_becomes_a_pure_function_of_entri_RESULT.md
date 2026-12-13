# RESULT: SEL-238, seam 10 REFUTED, Part B not built: classify's own reads are 0.34 s alone across the five tests, under the plan's 10 s

**Seconds re-read:** each of the five tests ran alone three times on the base, at a load average of about 11 to 16.
Their call phases sum to **17.45 s**: test 28 7.17, test 30 2.51, test 31 1.13, test 32 1.58, test 35 5.05. The plan
said about 61 s for these tests; that was SEL-172's gate time, before seams 1 to 3 landed. Inside the five tests,
`classify` runs **6 times**: 3 in test 28, 2 in test 30 and 1 in test 32. Tests 31 and 35 never call it. Test 31 is
a `--dry-run` pass. In test 35 a claim is in flight, so the reconcile is skipped. The reads the seam would move out of
`classify` are 6 git status calls, 4 filing-header reads, 2 mtimes and the configuration reads. Together they take
**0.34 s**, or 0.48 s in the worst run, and that is all of `classify`'s time. Its own logic takes under 1 ms a call.
`appended_rows`, `cadence_only` and the hook-file read were not reached. The `_reconcile` precondition (the in-flight
claim read) was counted separately: 0.15 s across the five tests.
**Predicted against found:** the task's bound was "refuted if under 10 test-seconds". The reads take 0.34 s alone and
stay under 3 s even at 6x load; SEL-172's gate ran these tests at 1.4x to 2.7x their alone time. So the seam is
**refuted** with a margin of at least 3x. Building it would save almost nothing, because passing texts and mtimes in
moves the reads to the caller and does not remove them. The 61 s was the tests' whole gate time, as SEL-227 found for
seam 9.
**Built:** nothing. No file under `seldon/` or `tests/` changed.
**Seconds before and after:** none (`before_after.md`, one paragraph). No SEL-169 seeds were re-run, since no file
they cover changed.

**Date:** 2026-12-12. **Task:** `cc_tasks/2026-12-13_SEL-238_seam_10_reconcile_s_classify_becomes_a_pure_function_of_entri.md`
(task 2b8d9a55, no addenda).
**Governing:** AD-041 R7, R8; plan item 10 and its re-read rule
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).
**Evidence:** `docs/evidence/seam10_reconcile/`:
- `prediction.md`: the table, the bounds, the verdict, and why the 61 s did not hold;
- `before_after.md`: not built;
- `base_three_runs.jsonl`: 15 lines, one per test per run, with each helper's calls and seconds;
- `base_three_runs_durations.txt`: pytest's call-phase seconds for the same 15 runs;
- `measure_plugin.py`: the pytest plugin, which charges a helper to `classify` only while `classify` is on the stack;
- `run_alone.sh`: runs each test in its own process.

**Commits:**
1. `662eae1b`: the plan's W10 `Filed as` cell, committed alone as Part A step 1 asks.
2. `f1329a92`: the evidence.
3. `cf79d7c5`: plan item 10's "Refuted, not built (SEL-238)" note, and the W10 row's line.

`seldon dispatch part-complete` was recorded for Part A and Part B. B's check reads `before_after.md`.

Recall used: seldon:2026-12-10_SEL-227_seam_9_eligibility_takes_its_git_reads_as_facts_from_the_pass_its_seco_RESULT

- **SEL-227** gave the method and the form. Its plugin counts reads only while the function is on the stack. Its
  bound is set on the moved reads, not the tests' gate time. It also gave the refuted-seam record: a verdict in the
  first line, a short `before_after.md`, a plan note and the W row's line.

## Found, for a later task

- `classification_launch.md` classes tests 31 and 35 as R2 on `classify` and on the `_reconcile` precondition. Neither
  test calls `classify`. Test 31 is a dry run, and test 35's claim in flight skips the reconcile. Their 1.1 s and 5.1 s
  go to the pass around them. A later reading of item 11 (standing conditions and pass entry) should not count them
  as reconcile seconds.
- Nearly all of `_reconcile`'s time (about 1.0 s in each of tests 28 and 30) is the per-class commits that `reconcile`
  makes after `classify`. That is git work a rule seam does not move.
