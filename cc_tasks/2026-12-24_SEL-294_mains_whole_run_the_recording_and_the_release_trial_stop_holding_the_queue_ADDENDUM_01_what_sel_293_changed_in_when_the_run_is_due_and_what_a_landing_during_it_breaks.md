# ADDENDUM 01 to 2026-12-24_SEL-294_mains_whole_run_the_recording_and_the_release_trial_stop_holding_the_queue: what SEL-293 changed in when the run is due, and what a landing during it breaks

**Author:** OODA knowledge source on efb39cbe (AD-038-R16)
**Date:** 2026-12-24. Read from SEL-293's RESULT, AD-034 ADDENDUM 51 and the code at `d538c208`. No test was run. It changes no check, header or Part. The premise still holds.

SEL-293 has landed. Main's whole run now comes due for one more reason, and one of its old holds is gone. Three pieces of code that read the run's record assume that nothing lands while it is on, which this task ends.

## 1. The ruling to amend (Part A steps 1, 2 and 4)

- Read **AD-034 ADDENDUM 51** with ADDENDA 13, 33 and 35. Its Amendment 51.3 is the newest text of AD-034-R38, and 51.4 of R39. ADDENDUM 53 amends R38 as 51.3 left it.
- The hold on launches for a stale table (Amendment 35.1, `scheduled_run_held`) has ended. Do not bring it back or build around it.
- The run is now also due when a change landed on a gate whose record has `owed` and no scheduled run has started since: on the first pass with nothing eligible, or on any pass with no session in flight once the oldest such landing is older than `full_every_s`.
- "Nothing eligible" and "no session in flight" are conditions of a run that holds the queue. Say in ADDENDUM 53 which of them remain once it does not, and what then stops an owed landing from starting a run each time. One run still covers every change that landed before it started.
- Under a red main, a landing makes the run due at once. The merge gates under it are now bounded (51.4), so main's own run is nearly the only way the closure ends.
- A release trial stays whole (ADDENDUM 51, section 5). Only where it runs is open here.

## 2. The prediction (Part A step 3)

The 33.9 hours were measured before SEL-293. Runs on main will now come more often, and repositories that declared no gate block (critical-thinking-ai, aacps-ai-policy) can get them too. Keep 33.9 as the baseline before SEL-293, and predict separately how many whole runs a week each repository will have. With one run at a time on the whole machine, also state whether they fit in the week and how long a due run may wait.

## 3. A landing during the run (Part B step 2, "a merge lands during the run")

Check each reading below, and write a red test for each that holds.

1. `gate_plan.owed_landings` counts a landing as covered when its time is before the run's `started_at`. The checkout of main's head is made before the gate starts, so a change that lands between the two is counted as covered and was not tested. The run's `commit` says what it tested.
2. `gate_budget.escapes` goes by the order of records in the store, and the run's record is written when it ends. A change that landed during a red run is charged with a failure in a commit that did not hold it. A change that landed during a green run falls before that run's record, so a later red run never charges it.
3. `gate_plan.merged_after` looks only at landings recorded after the red run's record. One that landed during that run does not make the next run due at once, unless its gate had `owed`.

The run is also on record only when it ends, so `scheduled_due` and `table_age_due` keep answering "due" while it is on. Something else must say that a run is in flight.

The recording and the pass-record ledger are committed on the primary from the pass (`record_reach`, `_commit_ledger_on_main`). The ledger is not committed when it moved during the run (`ledger_moved`). With merges going on beside the run, say what happens to each commit.

## 4. Files

- The run has two callers. The premise names the one in `seldon/commands/dispatch.py`; the other is in `pass_parallel`, `seldon/commands/dispatch_worktree.py`, which Touches does not list. Section 3 item 2 is in `seldon/core/gate_budget.py`, not listed either. Change them where the work needs it and say so in the RESULT.
- `tests/test_no_merge_gate_falls_back_to_the_whole_suite.py` now pins the owed run and the ended hold. Keep its tests passing, or quote the sentence of ADDENDUM 53 that changes one.
- SEL-293 already rewrote the tests of the hold in `tests/test_sel208_the_scheduled_run_comes_due_by_the_tables_age.py`, and re-recorded `tests/fixtures/dispatch_serial_transcript.txt`. Read both as they are now.
