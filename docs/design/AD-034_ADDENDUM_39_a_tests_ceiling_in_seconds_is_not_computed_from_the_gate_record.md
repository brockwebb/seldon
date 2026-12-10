# AD-034 ADDENDUM 39: a test's ceiling in seconds is not computed from the gate record; each bound is treated by its kind

**Date:** 2026-12-10. **Status:** Accepted. Registered by SEL-220
(`cc_tasks/2026-12-10_SEL-220_the_test_ceilings_draft_is_registered_as_ad_034_addendum_39_a_test_s_c.md`, task
`fedb9995`, filed by factory OODA-370) from the draft SEL-215 wrote in its Part A step 5
(`docs/evidence/test_ceilings/decision_draft.md`); the evidence is SEL-215
(`cc_tasks/2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe_RESULT.md`). The
operator may override it afterwards. It extends AD-034 ADDENDUM 23 section 4 ("Gate timeouts, test waits, lock
timeouts and session limits are unchanged. They wait for SEL-094's records and their own tasks"), as the answer for
**test waits**. "The task" in sections 1 and 4 is SEL-215. Rulings D1 to D7 are registered as AD-034-R60 to R66.
**Evidence:** `docs/evidence/test_ceilings/` (`read.md`, `ceilings.md`, `replay.md`, `red_gates.md`, `baseline.md`).
**Reads, does not amend:** AD-034-R50 to R53 (SEL-095), AD-034-R55 (SEL-144), AD-041 (SEL-183) R1, R5 and R7.

## 1. Why

DIAG-006 classed 23 of 52 `regate_red` blocks as a bound in seconds, a race or another process, and eight tasks had
each fixed one such test after its red. The task asked whether one rule could replace the hand-set ceilings: a
ceiling computed for each test from its own recorded green runs, as Berndt 2024 computes a timeout and as AD-034-R50
computes a check's limit. It predicted at least two in three of seldon's time-bound reds since 2026-12-01 ran inside
that ceiling.

## 2. What the record showed (`replay.md`)

- The record holds nine time-bound reds outside a broken-tree gate, in 137 gates with a JUnit. They are four kinds,
  and only one kind is a ceiling a computed value could replace:
  - **A. a ceiling in `tests/` on a wait for a real process:** 3 reds (`test_sel098_kept_hold` 120 s,
    `test_sel098_optimistic_launch` 90 s, `test_dispatch_parallel`'s orphan wait 20 s). **1 of 3 ran inside
    `2 x max` of its earlier greens.**
  - **B. the ceiling is the subject:** 2 reds (`test_sel175`, `wall_ceiling_s=0.1`).
  - **C. a sub-second timer race:** 2 reds (`test_sel149`, SEL-154 fixed it with an event).
  - **D. a bound in the code under test:** 2 reds (`test_sel054`, `controls.HOOK_TIMEOUT_S = 30`).
- The kind-A and kind-D reds outside ran 2.4, 2.7 and 14.5 times their longest earlier green, in gates that recorded
  no sleep. That is the tail Berndt found survived even tenfold timeouts ("their execution lasted more than twice the
  configured timeout value ... multiple tests at once ... on the same machine"), and a per-test history does not
  reach it.
- The record keeps each test's whole seconds, not each wait's. A per-wait ceiling computed as R50 computes a check's
  would need samples the record does not hold.
- Every test that gave a kind-A or kind-D red is a wiring test SEL-188R says **stays** after AD-041's migration
  (`W` or `W-adapter`, `moves: false`).

## 3. Rulings

- **AD-034-R60 (D1). A test's ceiling in seconds is not computed from the gate record.**
  The prediction failed for the class it is about: 1 of 3, under the half the task set as refutation. The literal 6
  of 9 counted reds whose bound is not a wait a computed ceiling could replace. The held study's own adopters did not
  ship the computed values: "For all tests, we now set the timeout value to a static value of two hours" (Berndt
  2024, section 6), because of the cold start after a change and because the static bound removed 99.5 % of flaky
  timeouts against the computed values' 80 %.
- **AD-034-R61 (D2). No statistic is adopted, and no value moves.** If a later task revisits this, it must first record each
  wait's own elapsed seconds (the shared wait helpers `_wait` / `_wait_settled` returning and recording it), since
  `2 x max` over whole-test seconds is not a wait's statistic. The statistic would then be R50's (`2 x` the longest
  of at least 20 passing samples, per wait, doubled per stop). Its values would live in one configuration the shared
  wait helpers read, never as a literal in a test. Until then the named constants stay as they are (SEL-079 named
  them, `ceilings.md` lists them).
- **AD-034-R62 (D3). A ceiling that is its own subject (kind B) is never computed or widened.** It is the input under test. Such a
  test must not let the wall clock race the subject. By AD-041-R1 ("takes the time as an argument") the subject reads
  an injected clock, or the test asserts the behaviour from the subject's own record instead of from wall time. That
  is a fix per test: SEL-175's two recorder tests, which the 2026-12-09 filing from factory asks for.
- **AD-034-R63 (D4). A sub-second race decided by a timer (kind C) is fixed with an event the code sees, never with a larger
  timer.** Luo 2014: a sleep fix only "decreas[es] the chance of a flaky failure", while a waitFor on the condition
  removes it. SEL-154 is the precedent (`_Planted(until_failed="rm")`).
- **AD-034-R64 (D5). A bound in the code under test (kind D) is the code's, not the test's.** `controls.HOOK_TIMEOUT_S` (30 s)
  bounds each planted hook call of the real probe. When a test drives the real probe under load and gets an
  "untried" plant, it has met the probe's cost. AD-041's plan item 1 (the probe answered by a stand-in through the
  sessions port, everywhere but the probe's own contract test) removes that cost from the tests that do not claim
  the probe. Whether the code's 30 s should itself be computed is AD-034 ADDENDUM 23 section 4's "other limits"
  question, and it is not answered here.
- **AD-034-R65 (D6). Which tests SEL-183's migration removes before any of this applies.** Of the 221 tests that carry a ceiling
  (`ceilings.md`, `baseline.md`), the migration moves 34, which become rule tests with no wait (SEL-188R `moves`:
  R1 23, R2 11). It keeps 44 rule-class tests that carry a second claim (R1 35, R2 9) and 44 wiring tests (W 22,
  W-adapter 22). 99 more are outside the scaffold files and outside the migration. **The migration removes none of
  the tests that gave this window's kind-A or kind-D reds.** It shortens the suite and narrows how many waits exist.
  It does not answer the reds of the wiring tests R5 keeps.
- **AD-034-R66 (D7). What does answer a wiring test's red, on the record so far:** the cause inside the wait, removed at its
  source, as SEL-079 did. The hooked commits under the pass lease were taken out of the 90 s wait, and the file then
  ran 20 times at load1 38 to 131 with no red and the waits unchanged. SEL-214, which runs a red gate's failed files
  alone on the tip and the base, gives each such red the evidence to tell a slow hour from a fault.

## 4. The task that would build it

**None is filed**, because the hypothesis did not hold (the task: "file it with `seldon cc file` only if the
hypothesis held"). Had it held, the build would have been: record each shared wait helper's elapsed seconds in the
gate's per-test record; compute R50's stop per wait from those samples into a configuration the helpers read; and
switch tests over seam by seam. Size: about 1.0M tokens and one full gate.

A different candidate, recorded here and **not filed** because it is not this task's hypothesis and has no
measurement yet: bound a wiring test's poll by **progress** (no change in the polled state for a gap) rather than by
a wall ceiling. That is DN-013's gap stop as AD-034-R53 and R55 use it for a check and for the gate_record pass. Its
hypothesis would be tested first by recording, inside `_wait`, when the polled state last changed. A slow pass keeps
changing state, and a hang does not. The failure messages on record show changing states at the moment of the red
(`{'k': 'blocked', 'm': 'in_progress', 'n': 'completed'}`), but not when each changed.

## 5. The number to watch

Red gates per ISO week whose failed tests all passed alone on the same tree, read from the gate records once
SEL-214's alone runs are recorded. Until then the closest reading is "every failed test passed again in a later gate
on an unchanged test file" (`baseline.md`): 2026-W49 4 of 5 red gates; 2026-W50 (2026-12-07 to 12-09 only) 9 of 10.
If that count does not fall as SEL-183's seams and per-red fixes such as SEL-079's land, this decision is wrong in
direction and the per-wait recording of D2 is the next step.

## 6. Prior art

- Berndt, Baltes and Bach 2024 (`berndt2024timeoutflakiness`, held in `factory/corpus/inbox/`): Eq. 4 is the rule
  replayed. Its section 6 is **followed**: a static bound, chosen over the computed values. **Departed from**: no
  static global bound is set here either. seldon's waits sit inside tests and are polls on conditions, not
  framework timeouts on whole suites.
- Luo, Hariri, Eloussi and Marinov 2014 (`luo2014flakytests`, held): **adopted** for D4 (wait on the condition, not on
  time) and as the reading of the shared `_wait` helpers as waitFor with a bound.
- AD-034 ADDENDUM 23 (R50 to R53) and ADDENDUM 31 (R55): R50's statistic is the one D2 would use. R53's gap stop is
  the unfiled candidate in section 4.
- AD-041 (SEL-183) and SEL-188R's classing: D6.
- SEL-079's RESULT section A3 and SEL-154's RESULT: D7 and D4.
