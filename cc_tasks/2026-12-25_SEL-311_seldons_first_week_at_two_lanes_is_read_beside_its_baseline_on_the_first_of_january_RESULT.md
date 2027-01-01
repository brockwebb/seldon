# RESULT: SEL-311, seldon's first week at two lanes passed its bar, but two code tasks did run at once

- **Passed:** 5 of 118 finishes were blocked at the merge (4.2%). The bar was 9 of 47 (19.1%). No repair task was owed or filed.
- **One of the five blocks came from the second lane.** Two tasks changed the same test file, and one had not declared it.
- **The rule that two code tasks never run at once did not hold.** 11 of 35 overlapping pairs broke it. None of those pairings caused a block.
- **Why:** the dispatcher trusts the files a task declares. A review declares only its own folder, then fixes urgent faults in the code.
- **Waits got longer:** the median went from 2.3 to 4.2 hours. This reading does not say why.
- **Needs him:** nothing. The count stays at two. The gap is recorded as Issue f7e2462d; no task is filed for it.
- **Where to look:** `docs/evidence/second_lane/week_one.md`

---

**Date:** 2027-01-01. **Task:** 67532fb3. Part A is done. No addendum exists.

Recall used: seldon:AD-037-R9, seldon:2026-12-18_SEL-263_seldon_rules_on_factory_filings_6dc2072b_and_b612fe82_RESULT

**Failure class:** none (a dated reading)

## The reading

last 7 days: 115 launch(es), wait median 4.2 h, p80 15.6 h, 15 over 24 h; 113 merged, 5 merge-blocked (4% of finishes)

- 152.5 of its 168 hours ran at two lanes. Over those alone: 104 merged, 5 blocked (4.6%). Two tasks were running for 16.6 hours.
- The lower share does not show that two lanes block less. The gates behind all 9 baseline blocks had ended before this week.
- Causes: three blocks came from two reds on main, one from a test's clean-up under heavy load, one from the other lane (SEL-387, by SEL-383).

## What was made

- **Record:** `seldon:SEL-311-WEEK-ONE`, accepted, anchored at AD-037-R9, pending its number at the merge. `seldon:SEL-309-OPT-IN` is not superseded.
- **Evidence:** the status output, both tools' outputs, and `code_pairs.py`, which reads from git what each merge changed. SEL-179's tool counts
  any path outside two document folders as code, so it says 26 pairs.
- **Issue f7e2462d**, open, low urgency. The task did not ask for it. The open-Issue search found a related one for returns (22f7d6e1), none for reviews.
  Declaring `seldon/` in every review would close the gap, but reviews are much of what the second lane runs, so that choice is not made here.

## Checked

- The acceptance check passes. `seldon decision check`: clean. Seldon's reader accepts the new record and still says opted in.
- `test_a_second_lane_is_open.py` 4 passed; `test_dispatch_parallel_held.py` 10 passed. The whole suite was not run, as the task says.
- `seldon.yaml` and every other repository are unchanged.

**AI use:** a Claude session did this work and wrote this file. No person has reviewed it.
