# ADDENDUM 01 to 2026-12-07_SEL-179_seldon_opts_into_two_tasks_at_once_one_fix_lane_and_one_read_only_lane_by_the_opt_in_record_ad037_r9_requires: SEL-172 named the tests that go red under load; use them for step 5 (b) and step 6

**Author:** OODA knowledge source on 547a01c3 (AD-038-R16)
**Date:** 2026-12-07. **Source:** `cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main_RESULT.md` (step 3 "Units that did not pass", step 4, step 5).

This amends Part A step 5 (b) and step 6. Nothing else changes, and no stop, alert or check-in is added.

## What SEL-172 measured that bears on a second lane

A read-only lane's likely first tasks (SEL-177R, SEL-178R Part A) record or measure, and a recording runs the whole
suite in a clone. SEL-172 ran the same kind of work beside other load and recorded what went red only because of the
load:

- `tests/test_dispatch_first_article.py::test_plant_a_first_article_pass_continues_the_loop` failed 3 of 3 in a
  worktree at a load average around 6, and at the base commit. The cause is a one-shot inspection after
  `time.sleep(0.3)` (Luo et al. 2014, "async wait"). It is not yet fixed or filed (SEL-172 open item 2).
- At a load average around 23, four files failed their first attempt and passed the retry:
  `test_sel040_interrupted_session_resumed`, `test_sel041_gate_call_sites` and both `test_sel054_*`.
- In a loaded `-n 6` run, four files went red that did not reproduce alone: `test_dispatch_notify`,
  `test_sel013r_answers_files_its_return`, `test_sel042_stopped_session_never_merges`,
  `test_sel066_part_a_filing_governed_commits_and_protected_paths`.
- SEL-172's whole gate at `-n 6` took 2,416 s (40 min), against the task's "about 34 minutes".

## What the task does instead

1. **Step 5 (b):** the sensor for "a gate that went red only under the load of a second running task" names these
   tests as the known load-sensitive class, with SEL-172's RESULT as the record. A red gate whose failures are only in
   this list, while the other lane ran, counts in (b). Record the load average at the gate where the store has it.
2. **Step 6:** in `prediction.md`, state the last 7 days' red-gate rate both with and without failures confined to
   these tests. State the refutation condition "a red gate attributable to load" against that list, so the count can
   be made after the fact without judgment.
3. In the RESULT, list `test_dispatch_first_article`'s race as the most likely first sign under two lanes. Do not fix
   it here: this task changes no code (stop condition 3).
