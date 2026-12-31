# SEL-390: when each block on main's red falls due, before and after Amendment 71.1

**What was run.** `tools/replay.py`, over the event stores of seldon, factory, squiddy, arnold and critical-thinking-ai up to
2026-12-31T02:20Z. It reads events, the gates' per-test rows and git ancestry, and writes nothing. It calls this branch's own
`gate_plan.r42_due`, once as it is and once with the new condition taken out, so it tests the code that will run.

## What it shows

1. **The three blocks that wait today fall due.** SEL-374 at 21:28Z (0.6 h after its block), SEL-384 and REVIEW-031 at 01:51Z (0.8 h and
   0.1 h). Under the rule as it stood, none of them was due at 02:20Z.
2. **No other `main` block changes much.** Of the 15 from before bounded gates, 11 fall due at the same event, three gain
   seconds, and one (OODA-467) gains 23 minutes.
3. **No `flake` or `unshared` block moves:** 0 of 19.
4. **No re-gate would have come at a worse moment, as far as the record shows.** The four factory blocks were re-gated later by code on
   the same repair and merged. The three seldon blocks have no re-gate to compare. No red on main was on record at any of the seven moments:
   the rule asks that. SEL-374's re-gate at 21:28Z would have come before main went red on `test_moving.py`, which SEL-386 brought at 23:21Z.
5. **The two `main` blocks that were red again after their re-gate** (SEL-259 and one of arnold's) were due by a whole pass, and still are.
   The change neither helps nor harms them.

**What would have refuted the rule:** one of the three waiting blocks not falling due, a `flake` or `unshared` block moving, or a block that
falls due sooner on a main with another red on record.

## Limits

- **Three blocks are all there is under bounded gates**, and none of the three has been re-gated yet. The re-gate's outcome is a forecast.
- **A red recorded late hides a repair for a while.** Main's whole run on `e047d892` began at 20:53Z and was recorded at 22:21Z, red on the
  file SEL-385 had repaired at 21:28Z. The rule reads a red from the time it was recorded, so from 22:21Z to the next whole run's
  record at 23:31Z SEL-374 would have waited, had no pass come in the 53 minutes before. It errs on the side of waiting.
- **"On main" is read against main as it stands now**, as the replays of ADDENDA 38 and 63 read it. A task's one re-gate is left out of the
  two "due" columns, so a second block of one task is still read.
- **The rule was built first and replayed after.** OODA-681's table, made before, named the seven seldon blocks and the same moments
  for SEL-374, SEL-384 and REVIEW-031.

## The blocks

"Due before" and "due now" are hours from the block. "By" says what makes it due now: `green` is a whole pass on main, `repairs` is Amendment
63.1, `answered` is the new condition.

### seldon: 11 blocks

| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | re-gated by code, h | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|---|
| 12-14T03:43Z `51c60853` | SEL-251 | main | `test_dispatch_serial_transcript.py`, `test_sel171_a_code_change_plans_the_tests_that_reach_it.py` | 0.8 | 0.8 | green |  | 0.8 |  | merged |
| 12-15T13:04Z `355cdb9a` | SEL-259 | main | `test_dispatch_serial_transcript.py` | 2.8 | 2.8 | green |  | 3.0 |  | merge_blocked |
| 12-23T11:55Z `f9056a77` | SEL-279 | flake | `test_sel025_dispatcher_cannot_dirty_its_own_tree.py` | 1.0 | 1.0 | green |  | 1.1 |  | merged |
| 12-23T19:59Z `921ceee9` | SEL-283 | flake | `test_sel086_part_a.py` | 2.3 | 2.3 | green |  | 3.6 |  | merge_blocked |
| 12-24T00:19Z `21b0deaf` | SEL-283 | flake | `test_sel086_part_a.py` | 1.2 | 1.2 | green |  |  | 0.9 | merged |
| 12-24T15:53Z `31829892` | REVIEW-018 | main | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | 5.5 | 5.5 | green |  | 5.6 |  | merged |
| 12-24T17:37Z `fd3edc04` | SEL-292 | flake | `test_sel098_optimistic_launch.py` | 0.0 | 0.0 | repairs |  |  | 1.5 | merged |
| 12-24T20:05Z `f52f03c8` | SEL-293 | main | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | 1.3 | 1.3 | green |  |  |  | none |
| 12-30T20:53Z `ffc3b731` | SEL-374 | main | `test_sel063_part_a.py` | never | 0.6 | answered | not due before |  |  | none |
| 12-31T01:05Z `cf6af3d1` | SEL-384 | main | `test_moving.py` | never | 0.8 | answered | not due before |  |  | none |
| 12-31T01:43Z `f5f71034` | REVIEW-031 | main | `test_moving.py` | never | 0.1 | answered | not due before |  |  | none |

### factory: 13 blocks

| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | re-gated by code, h | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|---|
| 12-14T04:07Z `01753201` | OODA-422 | main | `test_factory_code_selection_coverage_map.py` | 0.7 | 0.7 | answered | 0.1 | 0.8 |  | merged |
| 12-14T04:16Z `dbbd72ea` | DIAG-028 | main | `test_factory_code_selection_coverage_map.py` | 0.6 | 0.6 | answered | 0.1 | 0.6 |  | merged |
| 12-14T04:40Z `97897446` | OODA-423 | main | `test_factory_code_selection_coverage_map.py` | 0.2 | 0.2 | answered | 0.1 | 0.2 |  | merged |
| 12-16T02:05Z `ff064e9c` | OODA-467 | main | `test_fac179_tool_written_files.py` | 0.5 | 0.1 | answered | 23.4 | 0.6 |  | merged |
| 12-22T02:55Z `048eb8a2` | FAC-527 | unshared | `test_cost_manager.py` | 2.4 | 2.4 | green |  | 2.5 |  | merged |
| 12-22T14:02Z `ad9e9b78` | FAC-536 | main | `test_fac484_opening_brief_size.py` | 1.5 | 1.5 | green |  | 1.6 |  | merged |
| 12-22T14:47Z `7eba0039` | FAC-538 | main | `test_fac484_opening_brief_size.py` | 0.7 | 0.7 | green |  | 1.1 |  | merged |
| 12-22T18:10Z `b393b477` | FAC-543 | unshared | `test_fac179_tool_written_files.py` | 1.2 | 1.2 | green |  | 1.3 |  | merged |
| 12-22T19:00Z `2ac06e96` | FAC-541 | main | `test_fac179_tool_written_files.py` | 0.4 | 0.4 | green |  | 0.7 |  | merged |
| 12-23T23:18Z `c91f53f1` | FAC-575 | unshared | `test_fac72.py` | 1.2 | 1.2 | green |  | 1.3 |  | merge_blocked |
| 12-24T00:59Z `93fe7248` | FAC-575 | unshared | `test_fac72.py` | 0.6 | 0.6 | green |  |  | 1.6 | merged |
| 12-24T07:46Z `11a8431e` | FAC-581 | unshared | `test_factory_code_selection_coverage_map.py` | 1.1 | 1.1 | green |  | 1.2 |  | merge_blocked |
| 12-24T09:23Z `be7593e5` | FAC-581 | unshared | `test_factory_code_selection_coverage_map.py` | 0.7 | 0.7 | green |  |  | 1.0 | merged |

### squiddy: 1 blocks

| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | re-gated by code, h | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|---|
| 12-26T12:17Z `d54abab0` | REVIEW-019 | unshared | `test_a_served_work_carries_its_notices.py`, `test_a_silent_agency_takes_no_doi_off_an_entry.py` and 3 more | 5.6 | 5.6 | green |  | 5.6 |  | merged |

### arnold: 5 blocks

| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | re-gated by code, h | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|---|
| 12-24T19:56Z `c57a9206` | apple-health-clinical-labs-load | unshared | `test_exercise_identity_invariants.py` | 0.6 | 0.6 | green |  | 0.7 |  | merged |
| 12-24T20:11Z `b49d90eb` | apple-health-clinical-immunizations-load | main | `test_exercise_identity_invariants.py` | 0.4 | 0.4 | green |  | 0.6 |  | merge_blocked |
| 12-24T21:29Z `4eee12c0` | apple-health-clinical-immunizations-load | unshared | `test_no_theater_fields.py` | 1.0 | 1.0 | green |  |  | 4.7 | merged |
| 12-24T22:00Z `9e1ff2bf` | ARN-009 | main | `test_no_theater_fields.py` | 0.5 | 0.5 | green |  | 0.6 |  | merged |
| 12-25T04:24Z `c2d17280` | apple-health-clinical-conditions-load | unshared | `test_alias_first_resolution.py`, `test_alias_removal_and_delete.py` and 11 more | 1.3 | 1.3 | green |  |  |  | merged |

### critical-thinking-ai: 7 blocks

| block | task | class | failed in its gate | due before, h | due now, h | by | sooner by, min | re-gated by code, h | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|---|
| 12-10T11:38Z `c515d21c` | CTAI-102 | main | `test_ctai080.py` | 41.4 | 41.4 | green |  | 41.4 |  | merged |
| 12-18T21:12Z `636e6ad8` | CTAI-118 | unshared | `test_ctai082.py` | 1.9 | 1.9 | green |  | 2.0 |  | merged |
| 12-22T16:43Z `8fc92c8f` | CTAI-131 | unshared | `test_ctai059.py` | never | never |  |  |  | 1.1 | merged |
| 12-22T17:18Z `b41f3077` | CTAI-132 | unshared | `test_ctai009.py`, `test_ctai014.py` and 14 more | 1.0 | 1.0 | green |  | 1.1 |  | merged |
| 12-23T05:47Z `2daa29bc` | CTAI-139 | unshared | `test_review004f1_ctai011.py`, `test_review007f1_verdicts_and_checks.py` | never | never |  |  |  | 0.9 | merged |
| 12-23T22:25Z `72633cee` | CTAI-144 | unshared | `test_ctai009.py` | 3.1 | 3.1 | green |  | 3.2 |  | merged |
| 12-23T23:31Z `a3564ed0` | CTAI-146 | main | `test_ctai009.py` | 2.0 | 2.0 | green |  | 2.8 |  | merged |

### What answered each file, for the blocks that fall due sooner

- seldon SEL-374 (`ffc3b731`), due 12-30T21:28Z: `test_sel063_part_a.py` by `c38236c3`
- seldon SEL-384 (`cf6af3d1`), due 12-31T01:51Z: `test_moving.py` by `7e3fbbb5`
- seldon REVIEW-031 (`f5f71034`), due 12-31T01:51Z: `test_moving.py` by `7e3fbbb5`
- factory OODA-422 (`01753201`), due 12-14T04:52Z: `test_factory_code_selection_coverage_map.py` by `146cacaf`
- factory DIAG-028 (`dbbd72ea`), due 12-14T04:52Z: `test_factory_code_selection_coverage_map.py` by `146cacaf`
- factory OODA-423 (`97897446`), due 12-14T04:52Z: `test_factory_code_selection_coverage_map.py` by `146cacaf`
- factory OODA-467 (`ff064e9c`), due 12-16T02:11Z: `test_fac179_tool_written_files.py` by `0aa05fe2`

### Counts

- whole gates, class main: 15 blocks; re-gated by code 14, median 0.8 h; due before 15, median 0.7 h; due now 15, median 0.7 h; red again after a re-gate by code 2
- bounded gates, class main: 3 blocks; re-gated by code 0, median none h; due before 0, median none h; due now 3, median 0.6 h; red again after a re-gate by code 0
- flake and unshared: 19 blocks; moved by the change 0

"Whole gates" are blocks before SEL-293 landed (2026-12-24T22:30Z); "bounded gates" are those since.
