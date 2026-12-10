# DIAG-006 ADDENDUM 01, items 1 and 3: the two counts and the gates after SEL-208's promotion

Source: `table_reason.txt` (`tools/table_reason.py`), `mechanism.txt`, seldon `docs/evidence/diag008/README.md`
section 5 and lines 167 to 173, SEL-168R's RESULT line 113, SEL-204's RESULT lines 38 to 45.

## Count 1: members whose gate ran the whole suite for a reach-table reason

**7 of 52**, all `coverage_map_stale`, all in seldon on 2026-12-09 (none `_missing` or `_unreadable`):

| task | block, gate_run store lines | tests | another reason that made it whole by itself |
|---|---|---|---|
| DIAG-004 | 22539, 22538 | 5,690 | none |
| SEL-155 | 22565, 22563 | 5,700 | none |
| SEL-162 | 22611, 22610 | 5,712 | none |
| SEL-166 | 22651, 22650 | 5,695 | `conftest: tests/conftest.py` (whole with or without the table) |
| DIAG-008 | 22756, 22755 | 5,690 | none |
| SEL-168R | 22809, 22808 | 5,720 | none |
| SEL-204 | 22934, 22933 | 5,728 | none |

`requested: --full` stands beside each: it is the Stop gate's deferred full plan handed to the merge round
(SEL-132), a consequence of the table reason and not a second cause. So 6 of the 7 were whole only for the table.

## Count 2: of those 7, how many failed a bound in seconds

| task | failed file | the assertion | a bound in seconds |
|---|---|---|---|
| DIAG-004 | `test_sel098_kept_hold.py` | `not settled after 120 s` (DIAG-008 section 5) | yes, on record |
| SEL-155 | `test_sel098_optimistic_launch.py` | `not settled after 90 s` (DIAG-008 section 5) | yes, on record |
| SEL-162 | `test_dispatch_parallel.py` | the session not yet terminated when the test read the finish | yes, on record |
| SEL-166 | `test_sel175_...reach_table.py` | a 0.1 s wall ceiling passed before the first unit started | yes, on record |
| DIAG-008 | `test_sel054_identity_and_controls.py` | not on disk: the redrive's gates overwrote the log | likely: the redrive merged with the branch's work unchanged |
| SEL-168R | `test_sel171_..._reach_it.py` | a test file that reads source as text was not declared | no: the branch's own (its RESULT) |
| SEL-204 | `test_sel014r`, `test_sel054`, `test_sel184` | `test_sel014r` was the branch's own; the other two passed alone 3 of 3 on the branch and on its base | partly: two of three files, in a gate that started at a load of 133 |

**4 of 7 on record with the assertion; 6 of 7 if DIAG-008's own red and SEL-204's two files are counted** (each
passed with nothing of theirs changed, but their assertions were not read). 1 of 7 was not a bound in seconds at
all. 2 of the 7 gates held a red that was the branch's own, and both are classed `unshared` by `red_class`.

## Item 3: table-reason gates after SEL-208's promotion

SEL-208 (`eb7cccf2`) was promoted at 2026-12-09T16:29:32Z (seldon store line 22908). After it:

| store line | ended (UTC) | task | tests | outcome |
|---|---|---|---|---|
| 22933 | 17:45:22 | SEL-204 (`0c6c975e`) | 5,728 | red; blocked `regate_red` at line 22934 |
| 22941 | 18:02:31 | `44fbc98e` | 5,754 | pass |

Both forked from `8203eaa2c8` and read the table recorded on `38a53fb045`, 222,918 s old against a `max_age_s` of
172,800. The table was first re-recorded at 22:10:56Z (line 22959, on `899a5d73`; the run is line 22957, call site
`scheduled`), 5 h 41 min after the promotion. Since then: 17 seldon gates, all scoped, none with a table reason,
none red (`gates_since_the_table_was_re_recorded.txt`).

So one red re-gate in this class had a table reason after the promotion: SEL-204, store line 22934. SEL-208's
monitor predicts 0 per week and "at most the number of lanes in one episode". seldon has two lanes and this
episode held two such gates, so the reading is at the prediction's bound and not past it. It is evidence that the
bound is reached in practice, not evidence against the prediction.
