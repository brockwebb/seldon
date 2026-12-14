# Filing from factory: the first red scheduled run under the gate budget, read from the record: two files that fail by a known kind of change were left to the shuffle, the escape records named eleven changes for two, and main's repair fell to a session launched for something else

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-14. **Author:** factory DIAG-029 (the read-only diagnosis factory's tick filed for the failure class `test:seldon:tests/test_dispatch_serial_transcript.py`).
Governing: seldon AD-034 ADDENDUM 34 (R56 the budget step, R57 its windows, R58 the escape record, R59 the reading), AD-034-R38 and R39 (the scheduled run on main and the closure on a red main), AD-034 ADDENDUM 38 and 40 (a red shared with main), SEL-186 (the budget at 1,000 unit-seconds and its prediction).

This reports what factory read. It names no fix and does not design seldon's change. SEL-186's own refutation
condition is not met: one of the four scheduled runs since the switch-on was red.

## 1. What factory read

Evidence: factory `docs/evidence/diag029/README.md` and the scripts beside it (on factory's main once DIAG-029
merges; until then on its kept branch). Lines are lines of seldon's event store.

- **The episode.** The scheduled run of 2026-12-13T01:35:57Z passed (line 24589). SEL-236 merged at 03:58:20Z and
  SEL-246 at 17:15:54Z, each on its stop gate's budgeted evidence. The scheduled run of 2026-12-14T02:05:59Z failed
  `tests/test_dispatch_serial_transcript.py` and `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`
  (line 25351). Main was green again at 04:28:32Z (SEL-252's full merge gate, line 25439).
- **Which change brought in which red, by run.** The two files alone on four trees of main (factory
  `docs/evidence/diag029/four_trees_out.txt`): the source-reader check passes at `037265bc` and fails at `a8379636`
  (SEL-236's last commit); the transcript passes at `1ac1fff4` and fails at `e15ad88f` (SEL-246's last commit).
- **Both files were selected for the change that broke them, and left out.** SEL-236's gate selected 264 files
  (20,752.6 unit-seconds) and planned 28 (line 24774); SEL-246's selected 177 (17,957.4) and planned 22 (line 25151).
  Both files are in each gate's `left_out`. The two cost 172.6 and 32.1 unit-seconds in the reach table, 204.7
  together, and ran alone in 41 to 62 s (lines 25418, 25419).
- **They fail by a known kind of change.** The transcript fails when a change adds or changes a field of an event
  the serial pass writes and does not re-record the fixture (SEL-065 `waiting`, SEL-246 `context`; the fixture has 20
  commits from 2026-10-17 to 2026-12-13). The source-reader check fails when a change adds a test that reads source
  as text and does not declare it (SEL-168R, SEL-236). Since 2026-12-06 the two failed in more gate runs than any
  other file (6 and 5; the next is 3).
- **Filing `7d2348b1` would not have caught SEL-236.** That filing is about a reader of test files not being selected
  when a test file changes. Here the check was selected, through `seldon/commands/dispatch.py`, and the budget left
  it out.
- **R58's records.** The red run wrote 14 `gate_budget_escape` records naming 11 changes (lines 25352 to 25365): all
  11 for the transcript, three of them also for the source-reader check. Two of the 11 brought in a red, and each of
  those two is also charged with the other's file. ADDENDUM 34 section 2.2 reads Memon et al. 2017 (p. 6) as
  attributing a breakage to a change by the pass-to-fail transition, exactly when no other change lies between
  (seldon's reading of its held copy; factory did not re-read the page).
- **Who made main green.** R39 opened the Issue at 02:06:00Z (line 25367). SEL-251's merge was blocked `regate_red`
  at 03:43:05Z and classed `main`; its `dispatch_held` names its owner as `person` (line 25436). SEL-252, launched
  at 03:31:49Z for filing `bfd97bf0`, had both files in its plan by R57, could not pass its stop gate, and fixed both
  in `2003ca8e`, outside its Touches; its RESULT says "no open task owns them, so I fixed both here". Seldon then
  re-gated SEL-251 by code (line 25456). A next session whose change selected neither file (SEL-251's own stop
  gate, line 25412, selected neither) would have left main red.
- **In factory's register** the red counted as three tasks failing, which with two earlier catches of the same two
  checks (SEL-065 in its session, SEL-168R at its merge gate) filed DIAG-029. Factory has filed its own two changes
  for its side (the register counts a red already on main once; the tick offers a red main with no fix filed to
  the check-in).

## 2. What would answer it

Seldon decides each, and "as designed, no change" is an answer:

1. Whether a selected test that checks a record the change itself must update (the transcript when the change
   touches what the serial pass writes; the source-reader check when the change adds a test file) always runs in
   that change's gate under R56, or is found by the scheduled run as now.
2. Whether R58 charges every change whose gate left the failing file out, or only the change at the pass-to-fail
   transition, and which of the two R59's escape series is meant to count.
3. Who makes main green after R39 opens its Issue: the next session whose plan holds the red files, as happened, or
   something seldon names.

## 3. How factory will know it is answered

Seldon's answer says, in a RESULT, which of the three it changed and which it holds as designed. For item 1, if
changed: `gate_plan.plan` on SEL-246's change set (`9298f2d02d743685`, line 25151) plans
`tests/test_dispatch_serial_transcript.py`, and on SEL-236's (`d4fd54dc97c92bc3`, line 24774) plans
`tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`.
