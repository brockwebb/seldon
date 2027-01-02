# RESULT: SEL-401, a whole pass on a tree with uncommitted files no longer counts as proof that main is green

- **Fixed.** Such a pass no longer answers a red of main, spends a blocked branch's one re-gate, or puts off the scheduled run.
- **The condition is written once**, as `gate_plan.clean_pass`, and every reader that takes a pass as proof asks it.
- **It had done no harm.** Three such passes are on record, all in hazbrief-mcp. None answered a red, released a branch or put off a run.
- **No branch can merge on less than before.** The change can only make a branch or the schedule stop counting a pass.

Recall used: seldon:2026-12-31_SEL-396_a_dirty_pass_an_unreadable_record_or_a_red_that_cannot_be_placed_settles_RESULT, seldon:AD-034-R34, seldon:AD-034-R38, seldon:AD-034-R39, seldon:AD-034-R42, seldon:AD-034-R31, seldon:LESSON-003
**Failure class:** none | seen before: first | cause: as filed | change: removes the cause | sfv: unclassed
**Addenda to the task:** none. **Part A:** done. **Date:** 2027-01-01.

## Which readers changed

| Reader | What it decides | Before |
|---|---|---|
| `_green_reading` | main is green; main's red is answered | did not ask about uncommitted files |
| `last_full_pass`, and through it `full_gate_age` | when the scheduled run is due; the age in `seldon dispatch status` | did not ask |
| `_answers`, a red file run alone on main | that file's red is answered | did not ask |
| `_closures`, and the same reading in `gate_budget` | a passing scheduled run ends main's red | did not ask |
| `own_reds`, `passing_record`, `completion_gate._record_refusal` | a branch's own red; merge and completion evidence | asked, each in its own words |

The finding named the first two. The moved tests showed `_closures`; I found the red file run alone by reading. Neither of those can meet such a tree
today, because both runs use a fresh checkout. A red gate on such a tree still opens a red.

## The ruling

Amendments 72.3 (R38), 72.4 (R39) and 72.5 (R42), in section 7 of ADDENDUM 72, each with its register record. `seldon decision check` says
`register: clean`, and the note's receipts pass (ledger event `68d4ddf0`).

## What it alters in past readings

| Pass in hazbrief-mcp | Commit on main | Readings of main that change | Schedule's anchor |
|---|---|---|---|
| 2026-11-27 06:16 UTC | no | 0 | 27.8 h older, for 1.8 h |
| 2026-11-29 08:01 UTC | no | 0 | 4.6 h older, for 5.4 h |
| 2026-12-02 04:05 UTC | no | 0 | 5.7 h older, for 1.0 h |

- **No scheduled run was put off.** hazbrief-mcp had no schedule at the time of the first. At the other two the older anchor was still under a day old,
  which is its limit.
- **Scope:** 16 event stores under `~/GitHub`, 11 of which hold gates.
- **Limit of the count:** readings that need per-test rows were given none, because those files may be cleared.

**The number to watch** is how many readings of main such passes change. Before: none. `count_dirty_whole_passes.py`, beside the findings record, prints
it. Nobody is assigned to read it.

## Tests

- **Failing first:** the three moved tests and two more failed on the fault. A control, the same passes on a clean tree, passed before and after.
- **The acceptance check passes:** 12 tests.
- **The tests the change touches:** 1,459 tests pass, in every test file that names one of the three changed modules, the three files the task
  lists among them. I left out `test_cadence_pass.py`, which is slow. The whole suite was not run.
- **The findings record:** F-03 is `fixed`, its Issue is updated, and the record's `check` is OK. `red_tests_queued.py` stays, with SEL-402's tests.

## Left as it was

- **`red_class`** takes a *red* gate on main's commit as showing the red is main's, and does not ask about uncommitted files. A session that broke a
  test without committing could so make another branch's red read as main's. That branch would still need its own passing gate to merge. The task
  is about passes, so I did not change it, and I did not count how often it happened.
- **The test budget's history** counts a gate on such a tree as having run its files. That sets the order of tests and proves nothing.

**Outside Touches:** `seldon/core/completion_gate.py` (named in step 2), `seldon/core/gate_budget.py` (one condition), the three register records, this RESULT.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
