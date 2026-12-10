# RESULT: SEL-209R2, a reach table that cannot be trusted makes whole only a change that has a path the table plans

**Done.** `gate_plan.plan` no longer adds the reach table's untrusted reasons before it looks at the changed paths.
They now make the plan full only when a changed path would be planned from the table: no slice names it, it is no test
file, and `conftest`, `full_paths` or the forced set has not already made the plan full for it. A plan with no such
path is made as it was before ADDENDUM 32: its slices, plus R31's changed and last-failed test files. It reads
nothing from the untrusted table, so it gets neither the not-held test files nor the budget. Its plan and `gate_run`
record carry the table's state as `reach.untrusted`, a field and not a reason.

The replay held its prediction. Of the nine gates DIAG-008 named, 5 come out scoped and 4 full under this rule: the same
five and four. The base rule makes all nine full. The tests went 7 red and 5 green on the base code, then 12 green.
AD-034 ADDENDUM 37 amends R32 (Amendment 37.1). No value in `seldon.yaml` changed.

**Date:** 2026-12-09/10. **Task:** `cc_tasks/2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans.md`
(task `cd4aacea`) and its ADDENDUM 01 (after SEL-208: the measure and the addendum number). Both were read before the
work started.
**Recall used:** none. The hits (SEL-209, SEL-171, DIAG-008, SEL-199, AD-034-R32, AD-034-R30, SEL-200, DIAG-003) were
read by title and reason. The task file states every fact the work used, and the ADDENDUM 32 and DIAG-008 evidence it
names were read directly.
**Spend:** 167,541 tokens at `part_complete` Part A (est. 0.3M), wall 1,115.5 s.
**Addendum number:** 37, as Touches names. On main at writing, AD-034 has two ADDENDUM 35s (SEL-208's and SEL-162's)
and no 36 or 37.

## Part A

1. **The replay** (`docs/evidence/sel209/tools/replay_plans.py`).
   - For each `gate_run` record that names a table reason, the tool makes the plan again from the record's own `fork`
     and `commit`, in a scratch clone, with that commit's `seldon.yaml`.
   - It also classes each changed path without calling `plan`, the way DIAG-008's `changed_paths.py` does.

   | | predicted (DIAG-008) | found |
   |---|---|---|
   | nine gates, base rule | 9 full | **9 full** (`replay_base_rule.txt`) |
   | nine gates, this rule | 5 scoped: SEL-199 `ca3f1870`, SEL-200 `1fdc95bb`, DIAG-003 `bdbef075`, DIAG-004 `398f9a95`, SEL-159 `23db13f7`. 4 full: SEL-201 `f577432d`, SEL-155 `6da00a59` and SEL-162 `9b2e3ae0` by the stale table, SEL-166 `21c38a01` by the table and `conftest` | **5 scoped and 4 full, the same tasks** (`replay_new_rule.txt`). The five select 28 or 29 of 336 to 337 test files (`scoped: documents, task_records`). Each record ran the whole suite: 5,667 to 5,690 tests, 2,137 to 3,556 s |
   | refuted if one of the five has a path that reaches the table | | none has one: not refuted |
   | refuted if ADDENDUM 32's known misses argue against it | | each miss arises only for a path the table plans (ADDENDUM 37 section 2, a table row per miss): not refuted |
   | the seven later table-reason gates of 12-09 (12:30Z to 18:02Z), not predicted | | 2 scoped (DIAG-008 `e51134eb`, SEL-207 `a49cef90`) and 5 full. The independent classifier agrees on all seven (`replay_new_rule_later_gates.txt`) |

2. **Tests, red first** (`tests/test_sel209_an_untrusted_table_makes_whole_only_a_change_it_plans.py`, run in process
   on `gate_plan.plan`, no Neo4j).
   - **On the base code: 7 failed, 5 passed** (`tests_red_on_base.txt`). The 5 that passed are the cases the rule must
     not change:
     - (b) a code path under a stale table is still full;
     - (c) a code path under a missing table, and under an off-history table, is still full;
     - a trusted table's record has no `untrusted` field;
     - the control: under a trusted table, the plan still gets the not-held files and the budget.
   - **After the change: 12 passed** (`tests_green_on_rule.txt`).
   - (a): under a stale table, a change of slice-named paths only is scoped. Predicted on the base code: full, by
     `coverage_map_stale`. Found: full, by `coverage_map_stale`.
   - (c): the same for a missing table and for a table off the branch's history.
   - (d): a changed test file beside slice-named paths is scoped, and the test file runs (R31).
   - The other tests: the table's state is recorded as a field in both the plan and `record_payload`; a plan already
     full by `conftest` does not gain the table's reason; a plan that never reads the untrusted table gets no
     not-held files and no budget.
3. **The rule** (`seldon/core/gate_plan.py`).
   - The loop collects `to_table`: each path R30 as amended sends to the table.
   - When the table is untrusted and `to_table` is not empty, the table's reasons are inserted at the place they
     always stood (after a request and the gate's configuration, before each path's reason). So `reason` names the
     table first, as SEL-171's tests expect.
   - When the table is untrusted and `to_table` is empty, the plan drops the table. R31's not-held files and R56's
     budget then do not read it.
   - `record_payload` writes `reach.untrusted` only when the field is set, so a trusted table's record is unchanged.
   - **The budget, chosen on the record** (`budget_check.txt`):
     - With a missing or unreadable table there are no unit seconds, and the base code already applied no budget.
     - With the stale table, all seven slice-only plans would have cost 1,399.2 or 1,436.8 unit seconds against the
       1,000 s budget. So the budget would have bound, and about 400 s of the documents slice's declared tests would
       have been left to R38's run.
     - **Chosen: no budget.** The costs come from a table the ruling does not trust. The plan is otherwise the plan
       before ADDENDUM 32, when declared slices were never trimmed. And the left-out files would wait on the very run
       that SEL-208 holds as overdue.
   - **One file outside Touches:**
     - What changed: one assertion in `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`
       (`test_a_table_recorded_on_a_commit_outside_the_branchs_history_plans_everything`).
     - Why: it asserted that a plan already full by `coverage_forced` (the changed table itself) also lists the
       off-history reason. That is the old R32. Under step 3 the reason moves to `reach.untrusted`, so the test now
       asserts it there and asserts `reasons == ["coverage_forced: ..."]`.
     - The dispatcher will record this file as an undeclared write. That record is an audit, not a refusal.
4. **The ruling.**
   - `docs/design/AD-034_ADDENDUM_37_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_it_plans.md` holds
     Amendment 37.1 of AD-034-R32, stated whole, in ADDENDUM 25's form (anchor `AD-034-R32-SEL-209R2`).
   - `seldon decision amend seldon:AD-034-R32 --changes <yaml> --decided-by cc:cd4aacea` wrote
     `docs/decisions/register/pending/00001_3ed6a05336a7423e_seldon-ad-034-r32_amend.yaml`. It changes the
     statement, and its consumers gain this task and its test file.
   - Prior art: this repository's own record. SEL-169's note section 7 (b) says the full set is "the changes the
     record cannot reason about". ADDENDUM 32 section 3's known misses were checked one by one in ADDENDUM 37 section 2.
     That argument held, so no new source was read, as the task's prior-art line allows.
5. **The measure** (ADDENDUM 01 section 2).
   - **(a) The regimes in which a merge gate still meets an untrusted table after SEL-208:**
     - a fork launched before the table passed `max_age_s`, which the hold does not stop, that merges after it did;
     - a scheduled run that comes back `not_recorded`, after which the hold lifts for `full_every_s` and plans stay
       full;
     - a table that is missing, unreadable, or recorded off the branch's history.

     In each of these regimes, this rule leaves full only a change that has a path the table plans.
   - **(b) The count, with its denominator.** Before this change, on 2026-12-09: **7 of 16 table-reason gates had no
     path the table plans** (`measure_2026-12-09_base.txt`; DIAG-008's 5 of 9, then 2 of the 7 after them). Under
     this rule, replayed over the same 16: **0 of 16** would have been made whole by the table. Every one of the 7 is
     scoped in the replay. That 0 is the replay's, not a live reading. The live count, from this merge on, is "k of n
     table-reason gates", read with `docs/evidence/diag008/tools/changed_paths.py` (README, last section). After
     SEL-208, n is expected to be small by itself.
   - **(c)** The replay of step 1 stands as the proof of the rule: 5 scoped and 4 full on the nine recorded plans.

## Checks

- `python -m pytest tests/test_sel209_an_untrusted_table_makes_whole_only_a_change_it_plans.py -q -p no:cacheprovider`:
  12 passed.
- `sh -c "ls docs/evidence/sel209/ | grep -q ."`: exits 0.
- The planner's neighbouring test files, at `-n 4`: 161 passed. They are SEL-209, SEL-171, SEL-208, SEL-041 gate plan,
  SEL-055, SEL-132, SEL-174 and SEL-175.
- `seldon gate plan` on this branch selected 17 files (`scoped: documents, reach`). The 15 not listed above were run
  with the slice's `test_command`: 240 passed.

## What happens next

Nothing is held on this change. Once a release that holds this merge is promoted (AD-037), a merge gate whose fork
meets an untrusted table is full only if the change has a path the table plans. Any other plan records
`reach.untrusted`. Read the live measure with the README's recipe.

## Filed

Nothing filed.
