# RESULT: DIAG-006, why the failure class `red re-gates redriven` recurs with no cause stated

**What keeps producing this kind.** The key `kind:merge_blocked:regate_red` names what the merge gate said (red),
not why. Every reason a test can be red when finished work reaches main lands in it. The 52 blocks on record hold
five different mechanisms, and each of the class's six fixes answered a different one. The class "recurs" each
time any of them happens, and it has "no cause stated" because there is no one cause to state.

What the 52 have in common is where they happened, not why. All 52 were the merge round's own gate on a first
attempt. All 47 that left a gate record ran the whole suite. Nearly all were for a branch that had not touched
what failed. No block was ever cleared by the dispatcher: a hand acted on 49, and 3 have had no act.

The five mechanisms (`docs/evidence/diag006/mechanism.txt`):

1. **A test that fails a bound in seconds or a race: 23 blocks**, 15 of them in seldon. The test starts real
   processes and asserts they finish inside a ceiling a person set once. It passes alone and fails on a slow hour.
   Eight tasks have each fixed one such test after its own red. The ceilings of the rest are as they were set.
2. **A red every branch met: 15 blocks.** Main, or what main runs against, was red on that file whatever the
   branch changed. Seven are one afternoon: a seldon merge reached factory with no run of factory's tests on it.
3. **A gate that gave no test verdict: 8 blocks.** It timed out, was killed, could not start pytest, lost its
   temp directory, or imported main's code in place of the branch's.
4. **The branch's own change: 5 blocks.** The gate did its job. Four of the five are classed `unshared` by the
   new rule, because the red was in a test file the branch did not change.
5. **Not read: 1 block.**

**The trigger that filed this task was a matter of line form.** It counted three fixes "whose line says its cause
is not established or that it only catches its effects". FAC-303 is a redrive, with its cause stated and a record.
SEL-160 and SEL-161 are one fix counted twice: SEL-160 is a file that was never registered, and both carry the
same line, with the cause stated in words and no `(record: ...)` beside it. All three are about the one afternoon
in item 2, and SEL-161, which removes that cause, merged on 2026-12-09 (`docs/evidence/diag006/trigger.txt`).

**Sure of:** the 52 blocks, their gates and what was recorded next; that all were whole-suite gates at the merge
round; that no block was re-gated by code; the trigger's three lines; that SEL-163's class rule calls a branch's
own red `unshared` when the failed file is not one the branch changed (SEL-168R and SEL-204, each by its own
RESULT); that 7 members were whole for the stale reach table and 4 of those failed a bound in seconds on record.

**Not sure of:** 17 of the 52 mechanisms were read from the failing test's name and the gate record, with no task
or log that states the cause. The gate logs of redriven tasks were overwritten. For seven of the 15 "red every
branch met" blocks I did not find the commit that made main red. Whether machine load is what makes the time-bound
tests fail: SEL-154 showed it for one test (8 of 50 red at a load near 24, 0 of 100 at 7), but the two load
readings a gate record keeps do not separate red gates from green ones (`load.txt`). Whether SEL-163's re-gate
works in production: it was promoted at 2026-12-10T01:58Z and no block has happened since.

**The one observation that would settle the rest:** SEL-214's replay. For each seldon block since 2026-12-01 that
git can still build, run the failed test files alone on the blocked tip and on its base, twice. This diagnosis
predicts at least three in four of the reds that were not the branch's class as main's or as a test that does not
repeat, each in under 10 minutes, and that SEL-168R's and SEL-204's reds class as the branch's. If the same red
gives different classes on two tries more than half the time, the mechanisms above cannot be told apart by a run,
and this reading is wrong.

**SFV class:** kind:merge_blocked:regate_red | sfv: none (the key is the gate's outcome and gathers five mechanisms: a deterministic gate reading a tree that is red, a test that fails a bound in seconds, a gate that could not run, and a branch's own red; no carried state was lost, drifted or superseded, the paper's INC-006 boundary)

**Failure class:** kind:merge_blocked:regate_red | seen before: 53 (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73) | cause: the key names the merge gate's outcome and not a cause, so it gathers five mechanisms and has no one cause; of its 52 blocks 23 are a test that fails a bound in seconds or a race, 15 a red every branch met, 8 a gate that gave no test verdict, 5 the branch's own change and 1 not read, and what they share is that each was a whole-suite gate at the merge round that no code answered (record: seldon docs/evidence/diag006/mechanism.txt; seldon docs/evidence/diag006/gates.txt; seldon docs/evidence/diag006/trigger.txt) | change: catches its effects | sfv: none (the gate's outcome read as a class; deterministic causes and tests that fail a bound in seconds, the paper's INC-006 boundary)

Recall used: seldon:2026-12-03_DIAG-002_why_queue_not_moving_keeps_waiting_diagnosed_read_only_RESULT

How it changed the approach: DIAG-002 found that factory's count rows are not waits until checked. The count's two
rows "ended by the dispatcher (by itself)" were therefore laid beside the store: both are OODA-250, and the store
has a `dispatch_redrive` by actor `cc` at 2026-12-04T14:56Z. No block in this class was ended by the dispatcher.
The other seven hits were read as context and changed nothing.

The failure-class line above is in the form the register reads. Its `change` field is the form's: this diagnosis
changed nothing. Its count is the lookup's before this task filed anything (`lookup_before_filing.txt`).

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-08_DIAG-006_…_diagnosed_read_only.md` and its ADDENDUM 01, both
read before starting. **Evidence:** `docs/evidence/diag006/` (`README.md` first; each tool's output beside it).
This was the task's first launch.

## What was read

- FAC-146's page and the held `systematic-debugging` text (`factory/corpus/inbox/`); phases 1 to 3 were followed.
- factory's two earlier diagnoses of this kind (DIAG-001 and DIAG-005 there), seldon DIAG-008's evidence, SEL-163's
  RESULT and replay (`docs/evidence/red_shared_with_main/`), SEL-208's, SEL-154's, SEL-168R's and SEL-204's RESULTs,
  the filing from factory on SEL-175's two recorder tests, and `seldon/core/gate_plan.py` lines 460 to 610.
- factory `state/failure_classes.json` and `scripts/failure_classes.py lookup`; nine event stores for every
  `dispatch_finished` with `merge.reason` `regate_red` (52, the register's count) and every `gate_run` since
  2026-11-21 (638); the gate logs still on disk.
- `scripts/silent_intervals.py count --days 14` in factory, re-run with its outputs aimed at `/tmp`: 2,029 rows, 81
  naming `regate_red` (40 kept work not landed, 41 task blocked). factory's tree was unchanged by it.
- The held abstract of Berndt, Baltes and Bach 2024 (`berndt2024timeoutflakiness`), and AD-034 ADDENDUM 23, which
  already uses that study for check limits.

Not run: any test. Not read: the commit that made main red for seven blocks (see `README.md`).

## The blocks, and the "is / is not" table

Every block is a row of `mechanism.txt`, with its store line, mechanism, basis, who acted next and how the next
round ended. In sum:

| mechanism | blocks | where | from a record / from a name | `red_class` gives | next round |
|---|---|---|---|---|---|
| a bound in seconds or a race | 23 | seldon 15, factory 5, hazbrief-mcp 3 | 16 / 7 | unshared 15, main 8 | merged 17, red again 4, none yet 2 |
| a red every branch met | 15 | factory 9, critical-thinking-ai 3, hazbrief-mcp 3 | 8 / 7 | main 8, unshared 4, no record 3 | merged 14, none yet 1 |
| the gate gave no test verdict | 8 | seldon 6, factory 2 | 8 / 0 | unclassed 4, no record 2, unshared 1, branch 1 | merged 4, red again 2, none yet 2 |
| the branch's own change | 5 | critical-thinking-ai 3, seldon 2 | 3 / 2 | unshared 4, branch 1 | merged 3, none yet 2 |
| not read | 1 | critical-thinking-ai | 0 / 1 | unshared | merged |

| | Is | Is not |
|---|---|---|
| Which gate | the merge round's own evidence gate, first attempt: 52 of 52 | a re-gate after a rebase over main's change to a file the branch changed: 0 of 52. The class's name says "re-gates"; none was one |
| Which tier | the whole suite: 47 of 47 with a record. 402 whole-suite merge gates in the window, 47 red (11.7%) | a scoped gate at the merge round: 6 in seldon, 0 red. Since the reach table was re-recorded on 2026-12-09T22:10Z seldon has run 17 gates, all scoped, 0 red, 0 blocks |
| What made the gate whole | no slices declared (factory 16, critical-thinking-ai 7); a changed path no slice matched, or a configuration or conftest change (15); the stale reach table (7); the cadence (2) | the branch asking for it |
| Where | seldon 23 (31% of its whole-suite merge gates), factory 16 (6%), critical-thinking-ai 7 (12%), hazbrief-mcp 6 | squiddy, ai-readiness-kg, icsp_notebook, arnold, aacps-ai-policy: no block on record |
| Clears by itself | never: 0 of 52 re-gated by code; no `dispatch_main_red_regated` record in any store | |
| Who ended it | a dispatched session 34 (nearly all check-ins), a Desktop thread 11, the operator or a session recorded as him 4; median 1.3 h, longest 78.4 h, 309 h in sum | the dispatcher. factory's count says so for OODA-250; the store shows a redrive by `cc` |
| The red the branch caused | found by the gate: 5 blocks | classed as the branch's by `red_class`: 1 of the 5 |
| Still blocked | SEL-166 (seldon, since 2026-12-09T11:58Z, nothing registered to land it) and CTAI-092 (critical-thinking-ai; CTAI-095 was launched for it) | re-gated by AD-034-R42 as amended: neither block carries `merge.red_class`, which the rule reads, because both predate SEL-163 |

## The conditions

**Condition 1: the key is the gate's outcome, read as a class.** Record: `mechanism.txt` (five mechanisms);
`register.txt` (six fixes: SEL-147 for a wrong import path, FAC-303 a redrive, FAC-308 a check-in's hand-over,
SEL-160 and SEL-161 for release timing, SEL-163 for classing and re-gating; the seeded "cause" is AD-034-R42, a
rule for what to do after a red, not what made one). Three things on record follow from it:

- The register counts "43 instances since the cause" against a cause that is a redrive rule.
- The trigger fired on three lines that are one redrive and one fix counted twice (`trigger.txt`). SEL-160 has no
  `artifact_created` in seldon's store; SEL-161 has (line 20749). Both lines state their cause in words. The
  register reads a cause as stated only when the line carries `(record: ...)`.
- Each mechanism's own fix leaves the class's count running, because the other four still feed it.

It could have been caught when the class was seeded (factory `docs/evidence/fac195/classes.md`, "6 of 19 retries
before SEL-065"), which named one mechanism's remedy as the class's cause. SEL-163 now records `merge.red_class` on
each block, and factory FAC-366 (proposed) says the watch and the register may key episodes by it. Nothing new is
filed for the key. SEL-214 makes the class a block carries come from a run, so that key will mean what it says.

**Condition 2: every merge ran the whole suite.** Record: `gates.txt`. A whole suite takes 13 to 69 minutes
beside other sessions and other suites, and it meets every red on main and every test near its ceiling, for a
branch that touched none of them. 179 of 353 whole-suite gates since 2026-12-01 ran with a load over twice the
cores (`load.txt`). Where it could have been caught: at each consumer's first slow merge (hazbrief-mcp, November).
Already answered in seldon by SEL-169, SEL-171, SEL-174R, SEL-186, SEL-208 and SEL-209R2; for the other
repositories factory FAC-363 is proposed. The reading after them is in the table: 17 gates, all scoped, 0 red.

**Condition 3: main, or what main runs against, goes red from outside the branch.** Record: `mechanism.txt` rows
M; factory FAC-296 ADDENDUM 01 and FAC-303's line for the seven of 2026-12-05 (a seldon merge, SEL-146, changed a
function factory's tests call, and factory imported seldon's main directly). SEL-161 removes that one: a release
reaches a consumer at stated times, after that consumer's own gate passed on it. For the other eight I found no
record of what made main red. SEL-163's rule now re-gates such a block once main is green.

**Condition 4: a test's ceiling in seconds is a constant, and the machine's speed is not.** Record:
`mechanism.txt` rows T; seldon `docs/evidence/diag008/README.md` section 5 (`not settled after 120 s`, `not settled
after 90 s`, a 0.1 s wall ceiling; each test passed 3 of 3 alone; a first run alone took 4 to 7 times a later
one); SEL-154's RESULT (the rate follows machine load, not the tree); `gates.txt`
(`tests/test_dispatch_parallel.py` red in nine tasks' gates). Eight tasks each fixed one test after its red:
SEL-078, SEL-079, SEL-154, SEL-159, SEL-207 and factory FAC-194, FAC-224 and FAC-255. A ninth is asked for in the
filing from factory on SEL-175's tests. That is the pattern FAC-146's page names: each fix complete, the next test
exposed. Where it could have been caught: SEL-079, whose section A3 read every timed wait in one file and left
them. Prior art held: Berndt and others 2024 found timeouts behind 70% of flaky failures in system tests, and that
timeouts computed from recorded runs cut those failures by 80%; AD-034 ADDENDUM 23 already applies that study to
check limits, and not to the tests' own ceilings. Fix: SEL-215, filed here. It measures and decides first.

One hypothesis tested here and not supported: that a red whole-suite gate is one that ran under a higher recorded
load. In seldon, gates red on a named test were 2 of 10 at or under 1.0 per core, 7 of 34 from 1.0 to 2.0, and 2
of 16 over 2.0. So nothing is filed to hold launches by load.

**Condition 5: a red is classed without running anything.** Record: `gate_plan.py` lines 497 to 548 (`branch` only
when a failed file is one the branch changed; `main` only when another task's gate named the file inside 24 hours
or a run on the base is on record); SEL-163's RESULT, "Stop condition" (no store holds a run on any block's base);
`mechanism.txt` (4 of 5 own reds classed `unshared`); `gate_plan.py` lines 551 to 610 (a re-gate waits for a
passing full gate on main, which in seldon is now only the scheduled run, due every 86,400 s). factory DIAG-001
asked for the run on 2026-12-02 as its one decisive observation. SEL-204's session did it by hand on 2026-12-09:
two red files alone on the branch and on a detached base worktree, 12 of 12 green, which settled whose red it was.
Fix: SEL-214, filed here.

**Condition 6: a gate that gave no verdict is counted as a red.** Record: `mechanism.txt` rows G. Each of the
eight has its own cause on record: two timeouts (the gate's exit -9), a gate command that could not start pytest
(three blocks; factory DIAG-001), a kill (exit -15), a temp directory that vanished mid-run (factory FAC-230), and
main's code imported in place of the branch's (SEL-147). SEL-166, which gives each seldon test session a private
temp directory, is itself blocked. `red_class` classes a red with no failed file `unclassed` and leaves it for a
person. Nothing new is filed.

## ADDENDUM 01, answered

`docs/evidence/diag006/addendum_counts.md` holds both counts and the table for item 3.

1. **7 of the 52 members** ran the whole suite for a reach-table reason, all `coverage_map_stale` on 2026-12-09;
   6 of the 7 for that reason alone (SEL-166 also changed `tests/conftest.py`). **Of the 7, 4 failed a bound in
   seconds with the assertion on record**; 6 if DIAG-008's own red and two of SEL-204's three files are counted,
   whose assertions I did not read. One (SEL-168R) was the branch's own and not a bound in seconds at all.
2. **(i) What made the gate whole** is listed under "Fixes already filed by others": SEL-208 (merged) and SEL-209R2
   (merged at 2026-12-10T01:03Z, no longer proposed). Nothing is filed for it. SEL-208's line, quoted from its
   RESULT as data: "kind:gate_full:coverage_map_stale | seen before: 9 whole-suite merge gates of 9 seldon tasks in
   9 hours on 2026-12-09, 4 of them red and blocked ... | cause: the reach table is re-recorded only by the
   scheduled run on main, whose clock is reset by any task's passing whole-suite gate while the table's own age is
   not ... (record: seldon docs/evidence/diag008/README.md, sections 1 and 4) | change: removes the cause".
   **(ii) Tests whose bound in seconds fails under load** is condition 4. SEL-154 covers one test. Nothing covered
   the ceilings as a set, so SEL-215 is filed.
3. **One red re-gate had a table reason after SEL-208's promotion** (2026-12-09T16:29:32Z, store line 22908):
   SEL-204, gate at store line 22933, block at line 22934. A second such gate passed (line 22941). The table was
   first re-recorded at 22:10:56Z. Two gates in one episode on a two-lane repository is at the bound SEL-208's
   monitor gives ("at most the number of lanes in one episode"), not past it. None since.

## Hypotheses, one at a time

| Hypothesis | Decisive observation | Reading |
|---|---|---|
| H1: the class has one cause | class each of the 52 blocks by what failed | refuted: five mechanisms |
| H2: the fixes named by the trigger have no established cause | read the three lines and the store | refuted: one redrive with a record, one fix counted twice with its cause in words |
| H3: the blocks are re-gates after main changed a file | `merge.evidence_gate` and `attempt` on each block | refuted: 52 of 52 are the round's own first gate |
| H4: a whole-suite gate is a condition of every block | the tier of each block's gate; reds among scoped merge gates | holds: 47 of 47; 0 of 6 scoped, 0 blocks in 17 gates since scoping returned. The numbers after it are small |
| H5: a higher recorded load makes a whole-suite gate red | red share by load band | not supported by the gate records; shown for one test by SEL-154 |
| H6: the new class rule finds a branch's own red | `red_class` for the five blocks that were the branch's | refuted for 4 of 5 |
| H7: a run of the failed files alone, on the tip and on the base, tells the mechanisms apart | SEL-214's replay | predicted, not yet run; SEL-204 did it once by hand and it did |
| H8: ceilings computed from recorded durations would have kept most time-bound reds green | SEL-215's replay over the gate records | predicted, not yet run |

## The fix recommended for each condition

- Condition 1: nothing new. FAC-366 carries the keying; SEL-214 makes the class it keys on come from a run.
- Condition 2: nothing new. SEL-208 and SEL-209R2 are on main; FAC-363 is proposed for the other repositories.
- Condition 3: nothing new. SEL-161 and SEL-163 are on main.
- Condition 4: SEL-215, in seldon: measure every ceiling against the recorded durations and decide a rule from the
  held study. It edits no test.
- Condition 5: SEL-214, in seldon: run the failed files alone on the tip and on the base before blocking.
- Condition 6: nothing new.

One thing for the next check-in, which no rule will do: SEL-166 has been blocked since 2026-12-09T11:58Z on a test
that fails a 0.1 s ceiling (the filing from factory names it), and AD-034-R42 as amended cannot re-gate it. The
line, run in seldon's primary checkout:

```
cd /Users/brock/GitHub/seldon && seldon dispatch redrive 2026-12-06_SEL-166_filing_cdeb2ec7_is_answered_a_seldon_test_session_takes_a_private_basetemp_and_removes_only_that
```

## Fixes already filed by others

- seldon: cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight.md
- seldon: cc_tasks/2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans.md
- seldon: cc_tasks/2026-12-06_SEL-163_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in.md
- seldon: cc_tasks/2026-12-06_SEL-161_a_seldon_release_reaches_the_other_repositories_at_stated_times_after_each_ones_own_gate_has_passed_on_it.md
- seldon: cc_tasks/2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145.md
- seldon: cc_tasks/2026-12-04_SEL-147_the_merge_gate_imports_the_branchs_own_seldon_in_every_subprocess.md
- factory: cc_tasks/2026-12-10_FAC-366_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in.md
- factory: cc_tasks/2026-12-09_FAC-363_a_change_tests_what_it_reaches_in_every_product_researched_and_pytest_testmon_evaluated_against_seldons_reach_table.md
- factory: cc_tasks/2026-12-05_FAC-303_the_five_factory_tasks_refused_regate_red_behind_sel146s_red_are_redriven_once_fac300_has_made_main_green.md
- factory: cc_tasks/2026-12-03_FAC-230_a_pytest_temp_root_that_vanishes_mid_run_is_traced_and_factorys_suite_gets_a_temp_root_no_other_run_can_remove.md

## Filed

- seldon: cc_tasks/2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md
- seldon: cc_tasks/2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe.md
- seldon: cc_tasks/2026-12-10_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md

## About the three filed

Two fixes were filed; the third line is this session's own mistake. The first `seldon cc file` of SEL-214's text
had no `SEL-NNN:` at the head of its title, so its file took no task number (task `f0065072`). factory's register
reads a fix line in a file without a code as `uncoded`, so that copy would never have counted as a fix of its
class. The same text was filed again as SEL-214 (task `fa7e3217`), and the unnumbered copy was superseded by it
before any pass could launch it (`docs/evidence/diag006/tools/supersede_unnumbered.py`). It is listed because the
check counts every task this session registered. The session's allowance of three is used.

Each draft was linted in memory with factory's `touches_lint.findings` and `failure_classes.parse_line` before
filing (no findings; each line parses with a record). SEL-214 is estimated at 0.6M tokens and SEL-215 (task
`80cb67e5`) at 0.6M; both are under the per-task ceiling. Each carries its observation, cause, prior art, its
hypothesis with what would refute it, and the number to read afterwards. SEL-215's `change` field says "removes
the cause" because the form allows two values; the task itself measures and decides, and files the build only if
its hypothesis holds. Two of SEL-214's prior-art leads are named from memory and marked "requires verification":
this task's `Network: none` allowed no search, and the Library door writes a request row, which a read-only task
does not do in factory.

## Checks

Run on 2026-12-10 at 02:58Z from the worktree, with the evidence and this file committed (`7af95f56`):

- `sh -c "ls cc_tasks/*DIAG-006_*_RESULT.md"`: exit 0.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag006/` (28 files) and this file.
- `coordinator_tick.py verify-diag … --home seldon --root /Users/brock/GitHub/factory`: exit 0, "3 new task(s): OK"
  (SEL-214 and SEL-215 at 600k each; the unnumbered copy "superseded by ... SEL-214: its header is read on the
  replacement"; the ten under "Fixes already filed by others" each "filed by another session: not counted"), and
  "1 cc_tasks/ file(s) changed: OK" (this file).

No test suite was run: the branch holds no code. Neither fix has been built, so neither hypothesis has been tested;
each task's replay is its first test.

## Spend

Estimate 450k tokens. The figure at Part A's `part_complete` record is added below once that record is written.
