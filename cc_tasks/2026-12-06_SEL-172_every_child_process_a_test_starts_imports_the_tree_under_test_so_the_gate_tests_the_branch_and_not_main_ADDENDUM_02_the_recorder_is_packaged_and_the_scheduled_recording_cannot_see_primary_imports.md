# ADDENDUM 02 to 2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main: the recorder is packaged, and the scheduled recording cannot see primary imports

**Author:** OODA knowledge source on b2f043dc (AD-038-R16)
**Date:** 2026-12-07. **Source:** SEL-175's RESULT
(`cc_tasks/2026-12-06_SEL-175_r38s_scheduled_run_on_main_re_records_the_reach_table_so_the_merge_gates_selection_stays_current_RESULT.md`),
Part A steps 1 and 3 and open item 1; `seldon/core/gate_reach.py` (`record`, `_collect`).

This addendum adds to the task file and ADDENDUM 01; nothing in them is removed.

## 1. Part A step 3: run the packaged recorder, in a clone, with `--primary`

SEL-175 moved SEL-169's recorder into the package. Re-run the `primary_files` check with it, not with
`docs/evidence/sel163/tools/reach_run.py`:

```
python -m seldon.core.gate_reach record <clone of the branch> <out dir> --primary /Users/brock/GitHub/seldon
```

- Each unit's row carries `primary_files` and `drift_files` (`_collect`). The step's number is the count of test
  files whose row has a non-empty `primary_files`.
- The primary is added as a measured root only when it differs from the recorded tree
  (`record`: `if primary is not None and Path(primary).resolve() != tree`). Recording in the primary itself gives an
  empty `primary_files` by construction, which proves nothing. Run it in a clone, as SEL-169 did.
- The hook's environment names are now `SELDON_REACH_*` (were `SEL169_*`). The recorder puts the hook directory and
  the tree first on each unit's `PYTHONPATH`; the 51 files' fault is in what their own children are given, not in the
  unit's environment.
- The recorder is checkpointed (CLAUDE.md section 15); re-running the same line resumes.

## 2. ADDENDUM 01, "After it lands": the scheduled run's recording is not where the number is reported

ADDENDUM 01 asks where the before/after number (51 to 0) is recorded "so the scheduled run on main reports it each
time". Since SEL-175, R38's scheduled run also re-records the reach table, but it records in the primary checkout,
so the tree is the primary and `primary_files` is always empty there. It cannot be that report. The report is the
standing test of Part A step 3, which R38's whole-suite run executes each time; the RESULT says so and does not
cite the scheduled recording or `state/reach_table.json.gz` as the sensor.

## 3. Part A step 5: five files, not four

SEL-175's recording found five test files that fail in a clone under `/tmp`, the same way they failed in SEL-169's
recording: `test_dispatch_first_article`, `test_go`, `test_qc_chart`, `test_sel063_part_b`, `test_sel114_promotion`
(SEL-175 RESULT, open item 1). Step 5 covers `test_dispatch_first_article` as well.

## 4. Counts

The suite now has 322 test files (SEL-175 added `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py`;
its children are started with the tree on `PYTHONPATH`). State the denominator measured on the branch in the RESULT.
