# RESULT: SEL-215, the ceilings in seconds inside seldon's tests, replayed against the tests' recorded durations: a computed ceiling is refuted for the reds it is about, and the decision is drafted against it

**Done, hypothesis refuted.** Of the nine time-bound reds in seldon's gate records since 2026-12-01, only three
were a ceiling in `tests/` on a wait for a real process, which is the kind a computed ceiling could replace. One of
those three ran inside the study's ceiling (`2 x` the longest earlier green): 33 %, under the half the task set as
refutation. The literal count over all nine is 6 of 9 (67 %), at the predicted bar. It reaches the bar only by
counting reds whose bound a computed test ceiling cannot touch:
- a subject's own 0.1 s ceiling (SEL-175's test, 2 reds);
- a 0.8 s timer race (SEL-149's test, 2 reds, fixed by SEL-154 with an event);
- the probe's 30 s per hook call inside `seldon/core/controls.py` (SEL-054's test, 2 reds).

The reds that fell outside ran 2.4, 2.7 and 14.5 times their longest earlier green, in gates that recorded no sleep.
No history-based ceiling reaches that tail. The record also holds whole-test seconds, not each wait's.

`decision_draft.md` drafts an AD-034 addendum against computing test ceilings and sorts each bound by its kind. It
also shows that SEL-183's migration removes 34 of the 221 tests that carry a ceiling, but none of the tests that gave
this window's wait reds: all are wiring tests AD-041-R5 keeps. No build task was filed.

**Date:** 2026-12-10 (UTC, `date -u` 03:28 when the counts were read). **Task:**
`cc_tasks/2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe.md`. No addenda
(globbed).
**Recall used:** seldon:2026-12-01_SEL-095_c14_judges_a_governing_addendum_by_its_familys_verdict_base_note_and_sibling_addenda_together_RESULT,
seldon:2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read_RESULT,
seldon:2026-12-06_SEL-154_sel_149_s_bounded_lock_test_is_reproduced_alone_on_main_and_on_sel_145_RESULT,
seldon:2026-12-08_DIAG-006_why_the_failure_class_red_re_gates_redriven_recurs_diagnosed_read_only,
seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT.
SEL-095's addendum gave the replayed rule and sample rule. SEL-079's A3 named the 90/60/20 s waits and the
cause-at-source fix (D7). SEL-154 classed the SEL-149 reds as a timer race (kind C). DIAG-006's mechanism rows and
DIAG-008's section 5 gave the hand-classed reds. SEL-183/SEL-188R gave the classes and the migration split. SEL-212,
SEL-041 and SEL-045 were read by title only.
**Spend:** 234,604 tokens at `part_complete` Part A (est. 0.6M), wall 823.0 s.

## Part A

### 1. Read (`docs/evidence/test_ceilings/read.md`)

Both held papers were read in full from `factory/corpus/inbox/` (text by `pdftotext`), along with AD-034 ADDENDUM 23,
SEL-079's A3 and AD-041. In short:
- **Berndt 2024** computes a per-test timeout in `[mean, 2 x max]` of recorded runs, which removed 80 % of flaky
  timeouts. Its own team shipped a static 2-hour bound instead, which removed 99.5 %, because of the cold start after
  a change. About half its remaining timeouts "lasted more than twice the configured timeout value", on one machine
  at once.
- **Luo 2014:** async waits are the largest cause (45 %). A sleep fix only lowers the rate, and a waitFor on the
  condition removes it in 23 of 42 cases.
- **AD-034-R50** is the computed limit for checks (look RFC 6298, stop `2 x max` at 20 or more samples), and leaves
  test waits to "their own tasks".
- **AD-041** puts rules in tests with no wait, and keeps waits only in wiring tests.

### 2. Every ceiling (`ceilings.md`, by `ast`, zero tokens)

There are 238 sites in 76 files of `tests/`. **221 test functions carry one**, in their own body, through a
same-file helper or through a `dispatch_scaffold` helper. By SEL-188R class:

| class | tests |
|---|---|
| R1 | 58 |
| R2 | 20 |
| W | 22 |
| W-adapter | 22 |
| not in a scaffold file | 99 |

The scanner's limits are in the directory's `README.md`. It counts a subject's own configured bound as a site, and it
does not see bounds inside `seldon/`.

### 3. Replay (`replay.md`, zero tokens)

The extract covers 158 `gate_run` records since 2026-12-01, 137 with their JUnit on disk, and 360,761 test cases.
One gate (f3515640, 2026-12-04T19:43) failed 154 tests and was excluded as a broken tree. Nine other reds name no
bound and no record classes them, so they were not replayed. Nine time-bound reds remain. Each has a green of the
same test file in another gate, and none has a green on the very same `tree`.

| kind | reds | inside `2 x max` of earlier greens |
|---|---|---|
| A. a ceiling in `tests/` on a real-process wait | 3 | **1** |
| B. the ceiling is the subject (SEL-175, 0.1 s) | 2 | 2, vacuously |
| C. a timer race (SEL-149, 0.8 s) | 2 | 2, vacuously |
| D. a bound in the code under test (`controls.HOOK_TIMEOUT_S` 30 s) | 2 | 1 |

| | predicted | found |
|---|---|---|
| reds inside the computed ceiling | at least 2 in 3 | 6 of 9 as worded; **1 of 3 for kind A** (2 of 5 with D) |
| tests whose computed ceiling is more than 5 x the carried one (refuted above 1/4) | | 15 of 200 (8 %): ten are a subject's own bound, five are 60 to 120 s dispatcher waits at 5.3 to 13.7 x |
| verdict | | **refuted** for the class the hypothesis is about (under half) |

The reds outside the ceiling:

| test | red (s) | longest earlier green (s) | ratio | gate's `asleep_s` | gate's load1 at start |
|---|---|---|---|---|---|
| `test_sel098_kept_hold` | 669.0 | 273.4 | 2.4 x | 0 | 5.3 |
| `test_dispatch_parallel` orphan | 919.5 | 63.6 | 14.5 x | 0 | 14.2 |
| `test_sel054` | 463.8 | 169.6 | 2.7 x | 0 | 133 |

Load at gate start and end comes from `red_gates.md`. The two load readings do not explain the reds, as DIAG-006
found.

### 4. Alone runs: none run

The step applies where the record is too thin (fewer than 20 green runs of a test). Every replayed test has 36 to 71
green runs on record:

| test | green runs |
|---|---|
| `test_sel149` | 36 |
| `test_sel175` | 48 |
| `test_sel098_kept_hold` | 57 |
| `test_sel098_optimistic_launch` | 56 |
| `test_dispatch_parallel` orphan | 62 |
| `test_sel054` | 71 |

Only SEL-149's reds had a thin history at the time: 1 and 4 earlier greens. That test has since been changed by
SEL-154, so running today's version alone would measure a different test. No run was made, and
`docs/evidence/test_ceilings/alone.jsonl` was not created.

### 5. Decision (`decision_draft.md`, a draft AD-034 addendum, not registered)

- **D1.** A test's ceiling is not computed from the gate record.
- **D2.** No statistic is adopted and no value moves. A revisit must first record each wait's own elapsed seconds;
  R50's statistic, per wait, would then apply, with the values in one configuration the shared wait helpers read.
- **D3.** A subject's own ceiling (kind B) is never computed. The subject takes an injected clock (AD-041-R1); the
  fix is per test, as factory's 2026-12-09 filing on SEL-175 asks.
- **D4.** A timer race (kind C) is fixed with an event, as SEL-154 did and as Luo recommends.
- **D5.** A bound in the code under test (kind D) is the code's. The probe stand-in (AD-041 plan item 1) removes the
  probe's cost from tests that do not claim it.
- **D6.** The migration moves 34 carriers (R1 23, R2 11). It keeps 44 two-claim rule tests and 44 wiring tests, and
  99 more are outside it. It removes none of this window's kind-A or kind-D red tests.
- **D7.** A wiring test's red is answered by removing its cause inside the wait, as SEL-079 did (20 runs at load1 38
  to 131, no red, waits unchanged). SEL-214's alone runs separate a slow hour from a fault.

**No task filed**, because the hypothesis did not hold. The build it would have been is sized in the draft (about
1.0M tokens). A progress-bounded wait (DN-013's gap stop applied to `_wait`) is recorded there as a candidate with no
measurement yet, and is not filed.

### 6. The number to watch

Red gates per week whose failed tests all passed alone on the same tree, read from SEL-214's alone-run records once
they exist. Until then the proxy is "every failed test passed again later on an unchanged test file"
(`baseline.md`):

| ISO week | red gates where that held |
|---|---|
| 2026-W49 | 4 of 5 |
| 2026-W50 (2026-12-07 to 12-09 only) | 9 of 10 |

**Failure class:** kind:merge_blocked:regate_red | seen before: 53 (hazbrief-mcp:HB-217, seldon:SEL-041, hazbrief-mcp:HB-221, hazbrief-mcp:HB-223, seldon:SEL-045, seldon:SEL-043, seldon:SEL-051, factory:FAC-73) | cause: of seldon's 9 time-bound reds on record since 2026-12-01, 3 are a ceiling in a test on a wait for a real process, and those ran up to 14.5 times their longest earlier green, beyond any ceiling computed from the test's history; the other 6 are a subject's own ceiling, a timer race and a bound inside the code under test (record: seldon docs/evidence/test_ceilings/replay.md, section "Predicted beside found") | change: none (a read and a draft decision; the hypothesis was refuted and no build was filed) | sfv: none (a bound in seconds in a test of child processes; no pipeline state was lost, invented or superseded)

## Checks

- `test -s docs/evidence/test_ceilings/replay.md`: exit 0 (run before commit).
- `test -s docs/evidence/test_ceilings/decision_draft.md`: exit 0 (run before commit).

No test, ceiling or code was edited. No hold, stop or limit was added. No suite was run.

## What happens next

- For the coordinator: register or decline `decision_draft.md` as an AD-034 addendum (next free number 39).
- SEL-214 (registered) gives the number to watch its exact reading.
- The SEL-175 filing from factory (2026-12-09) is the per-test fix D3 describes.
