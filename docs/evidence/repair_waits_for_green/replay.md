# SEL-339: every block R42 re-gates since 2026-12-10, and which of them held the repair of main's red

**What was run.** `tools/replay.py`, on 2026-12-27, over the event stores of seldon, factory, squiddy and critical-thinking-ai up to
17:00Z that day. It reads events, the gates' per-test rows and git ancestry, and writes nothing. It calls this branch's
own `gate_plan.main_reds`, `files_passed` and `repairs`, so it tests the code that will run.

## What it shows

1. **The circle happened once in 29 blocks: SEL-292 (`fd3edc04`).** The new rule re-gates that block with no green main, and no other.
   Its own gate has rows for 7,090 tests, and they show the file main was red on passing.
2. **No false re-gate.** Of the other 28 blocks, 19 met a main with no red on record that the rule reads, eight failed the very file
   main was red on, and one (squiddy's) met a red run that named no file.
3. **"The gate ran the file" can be shown, a bounded gate included.** The event's `failed_files` cannot show it, and `tests` says
   only what was chosen. The runner's order file has one row per test with its outcome, and the event holds its sha256. It is missing
   where the gate is not a pytest call (squiddy's whole gate, a declared record) and where `logs/` was cleared; the rule then waits.
4. **Before bounded gates, 21 of 28 blocks were re-gated by code, after a median 1.3 h.** A hand redrove six first, and one was
   landed by hand. Since then there has been one block, and it waited 5.6 h.
5. **The one block since does not argue for a sooner green.** squiddy's main was itself red from 12:06Z until its whole run passed
   at 17:52Z; three runs were red. A re-gate before that would have met the same red.

**Predicted for SEL-292, had the rule been running:** due at the first pass after 17:37:55Z. It was redriven by hand at 19:08:12Z and
merged at 21:24:07Z. Its re-gate would have run the red file and the flake, since both had failed within the window.

**What would have refuted the rule:** a block it re-gates whose branch did not hold the repair, or SEL-292 not among them.

**When this was read.** The rule was built first and replayed after, so this is a check on the record and not a forecast.

**Limits.** "On main" is read against main as it stands now. `main_reds` reads a `red_alone` base run and the closure only. A red that
only another task's gate met (`red_class`'s `other_task`) is not proof that main was red, so those `main` blocks of factory and
critical-thinking-ai show "nothing".

## The blocks

### seldon

| block | task | class | failed in its gate | main was red on (record) | its gate ran and passed | 63.1 re-gates it | re-gate by code, h (green) | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|
| 12-14T03:43Z `51c60853` | `bf91b948` | main | `test_dispatch_serial_transcript.py`, `test_sel171_a_code_change_plans_the_tests_that_reach_it.py` | `test_sel171_a_code_change_plans_the_tests_that_reach_it.py` (9a13b115); `test_dispatch_serial_transcript.py` (9a13b115) | none of them | no | 0.8 (landing) |  | merged |
| 12-15T13:04Z `355cdb9a` | `f50700e2` | main | `test_dispatch_serial_transcript.py` | `test_dispatch_serial_transcript.py` (8fc4c984) | none of them | no | 3.0 (merge_gate) |  | merge_blocked |
| 12-23T11:55Z `f9056a77` | `568b53a7` | flake | `test_sel025_dispatcher_cannot_dirty_its_own_tree.py` | nothing |  | no | 1.1 (merge_gate) |  | merged |
| 12-23T19:59Z `921ceee9` | `04d62af2` | flake | `test_sel086_part_a.py` | nothing |  | no | 3.6 (scheduled) |  | merge_blocked |
| 12-24T00:19Z `21b0deaf` | `04d62af2` | flake | `test_sel086_part_a.py` | nothing |  | no |   | 0.9 | merged |
| 12-24T15:53Z `31829892` | `3cab11f2` | main | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` (50e968c5) | none of them | no | 5.6 (merge_gate) |  | merged |
| 12-24T17:37Z `fd3edc04` | `d78e86a2` | flake | `test_sel098_optimistic_launch.py` | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` (50e968c5) | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | **yes** |   | 1.5 | merged |
| 12-24T20:05Z `f52f03c8` | `efb39cbe` | main | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | `test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` (dc0d8e61) | none of them | no |   |  | none |

### factory

| block | task | class | failed in its gate | main was red on (record) | its gate ran and passed | 63.1 re-gates it | re-gate by code, h (green) | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|
| 12-14T04:07Z `01753201` | `f8b6a600` | main | `test_factory_code_selection_coverage_map.py` | `test_factory_code_selection_coverage_map.py` (3b839129) | none of them | no | 0.8 (merge_gate) |  | merged |
| 12-14T04:16Z `dbbd72ea` | `3603175b` | main | `test_factory_code_selection_coverage_map.py` | `test_factory_code_selection_coverage_map.py` (3b839129) | none of them | no | 0.6 (merge_gate) |  | merged |
| 12-14T04:40Z `97897446` | `f26ca9c7` | main | `test_factory_code_selection_coverage_map.py` | `test_factory_code_selection_coverage_map.py` (3b839129) | none of them | no | 0.2 (merge_gate) |  | merged |
| 12-16T02:05Z `ff064e9c` | `cfac7b37` | main | `test_fac179_tool_written_files.py` | `test_fac179_tool_written_files.py` (05bfa88f) | none of them | no | 0.6 (scheduled) |  | merged |
| 12-22T02:55Z `048eb8a2` | `eefa5fde` | unshared | `test_cost_manager.py` | nothing |  | no | 2.5 (merge_gate) |  | merged |
| 12-22T14:02Z `ad9e9b78` | `fcff401a` | main | `test_fac484_opening_brief_size.py` | nothing |  | no | 1.6 (landing) |  | merged |
| 12-22T14:47Z `7eba0039` | `badc2993` | main | `test_fac484_opening_brief_size.py` | nothing |  | no | 1.1 (landing) |  | merged |
| 12-22T18:10Z `b393b477` | `4ac4eea8` | unshared | `test_fac179_tool_written_files.py` | nothing |  | no | 1.3 (merge_gate) |  | merged |
| 12-22T19:00Z `2ac06e96` | `f030305c` | main | `test_fac179_tool_written_files.py` | nothing |  | no | 0.7 (merge_gate) |  | merged |
| 12-23T23:18Z `c91f53f1` | `6769aaf7` | unshared | `test_fac72.py` | nothing |  | no | 1.3 (merge_gate) |  | merge_blocked |
| 12-24T00:59Z `93fe7248` | `6769aaf7` | unshared | `test_fac72.py` | nothing |  | no |   | 1.6 | merged |
| 12-24T07:46Z `11a8431e` | `8cae1124` | unshared | `test_factory_code_selection_coverage_map.py` | nothing |  | no | 1.2 (merge_gate) |  | merge_blocked |
| 12-24T09:23Z `be7593e5` | `8cae1124` | unshared | `test_factory_code_selection_coverage_map.py` | nothing |  | no |   | 1.0 | merged |

### squiddy

| block | task | class | failed in its gate | main was red on (record) | its gate ran and passed | 63.1 re-gates it | re-gate by code, h (green) | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|
| 12-26T12:17Z `d54abab0` | `c7488419` | unshared | `test_a_served_work_carries_its_notices.py`, `test_a_silent_agency_takes_no_doi_off_an_entry.py` and 3 more | `(no file named)` (4a0bc12b) | none of them | no | 5.6 (scheduled) |  | merged |

### critical-thinking-ai

| block | task | class | failed in its gate | main was red on (record) | its gate ran and passed | 63.1 re-gates it | re-gate by code, h (green) | hand redrive, h | next finish |
|---|---|---|---|---|---|---|---|---|---|
| 12-10T11:38Z `c515d21c` | `5a5145c8` | main | `test_ctai080.py` | nothing |  | no | 41.4 (landing) |  | merged |
| 12-18T21:12Z `636e6ad8` | `b26e0c98` | unshared | `test_ctai082.py` | nothing |  | no | 2.0 (landing) |  | merged |
| 12-22T16:43Z `8fc92c8f` | `4ec4b797` | unshared | `test_ctai059.py` | nothing |  | no |   | 1.1 | merged |
| 12-22T17:18Z `b41f3077` | `3675cac4` | unshared | `test_ctai009.py`, `test_ctai014.py` and 14 more | nothing |  | no | 1.1 (landing) |  | merged |
| 12-23T05:47Z `2daa29bc` | `51de3890` | unshared | `test_review004f1_ctai011.py`, `test_review007f1_verdicts_and_checks.py` | nothing |  | no |   | 0.9 | merged |
| 12-23T22:25Z `72633cee` | `0f23d5a0` | unshared | `test_ctai009.py` | nothing |  | no | 3.2 (landing) |  | merged |
| 12-23T23:31Z `a3564ed0` | `18747132` | main | `test_ctai009.py` | nothing |  | no | 2.8 (landing) |  | merged |

### Counts

- whole gates: 28 blocks {'main': 13, 'flake': 4, 'unshared': 11}; re-gated by code 21, median wait 1.3 h; hand redrives before any re-gate 6
- bounded gates: 1 blocks {'unshared': 1}; re-gated by code 1, median wait 5.6 h; hand redrives before any re-gate 0
- `main` blocks re-gated by code, by next finish: {'merged': 11, 'merge_blocked': 1}
- `unshared` blocks re-gated by code, by next finish: {'merged': 6, 'merge_blocked': 2}
- `flake` blocks re-gated by code, by next finish: {'merged': 1, 'merge_blocked': 1}
- blocks Amendment 63.1 re-gates with no green main: 1

"Whole gates" are blocks before SEL-293 landed (2026-12-24T22:30Z); "bounded gates" are those since.

## A squiddy merge that turned seldon's main red

Twice in the 14 days to 2026-12-27, read from RESULTs and the scheduled runs:

| squiddy change | landed | found | by | repaired by |
|---|---|---|---|---|
| SQ-247 (`ae7cfa78`) | 2026-12-21T21:04Z | 2026-12-22T11:59Z (`4e2e0c35`) | seldon's whole run on main | SEL-272 |
| SQ-260 | 2026-12-24, about 15:03Z (the filing) | 15:53Z (`31829892`) | an unrelated task's whole gate | SEL-292 |
