# Did a merged task ever drop or skip a test in silence? (SEL-362 Part A, filing c04cc96e)

**Yes, but no check on living code was lost. Of 2,501 merges since 2026-11-01, 72 removed a test. In 65 the task file or the RESULT says so. In 7 neither does: 13 tests.**
**No skip or xfail was added in silence to a test that was there before.**
**The gate says nothing in any of these cases.** It cannot tell a merge that says so from one that does not.

## The silent ones

| Merge | Task | Tests gone | What became of them |
|---|---|---|---|
| seldon `aa1e85b36b` | SEL-328 | `test_a_merge_on_stop_gate_evidence_is_not_a_full_gate_and_is_refused` | replaced by a test of the changed rule |
| factory `10bcca164c` | FAC-60 | `test_a_request_reaches_the_start_context_of_the_owning_projects_next_sessions_once_each_and_capped` | replaced |
| factory `750cc17519` | FAC-611 | `test_grant_spent_shares_the_same_entry` | replaced |
| arnold `eef09617f0` | ARN-018 | `test_nutrition_fiber_reference_follows_calories_and_age` | replaced |
| hazbrief-mcp `9cc76cee72` | HB-133 | `test_the_hours_not_driven_by_the_forecast_are_scrantons_alone`, `test_scranton_now_draws_from_kavp`, `test_the_scranton_pair_differs_in_the_puff_alone` | replaced; the RESULT lists the files as changed and no more |
| critical-thinking-ai `ead3cc8bd3` | CTAI-033R3 | three `test_f13_*` | gone with the switch they tested; a comment in the test file and a commit message say so |
| critical-thinking-ai `ed502699ce` | CTAI-043R4 | `test_selects_the_named_held_copies_only`, `test_refuses_a_named_entry_that_would_ask_a_route`, `test_refuses_a_named_entry_m09_does_not_select` | gone with the script they tested; the RESULT says the script went |

I read each of the 72 merges with a removed test. "Replaced" means another test of the same merge checks the same thing under the new rule.

## The counts

| What | Rows | Note |
|---|---|---|
| Merges | 2,501 | 1,285 touch a Python test file |
| Test function removed | 438, in 72 merges | 241 are one task, CTAI-157, whose purpose was to thin the book's tests. 202 of those were moved out of the suite into its evidence folder, 39 were copies replaced by one test. Its RESULT says so. |
| Renamed or rewritten under a near name | 142 | not a removal |
| Moved to another test file | 35 | not a removal |
| Expected-failure mark (`xfail`) added | 14 | 3 on tests that were there before; all 14 said in a RESULT |
| Skip under a condition added | 243 | 224 on new tests, 19 on tests or modules there before. All 19 are said in a RESULT. |
| `conftest.py` edited, added, deleted | 49, 6, 1 | 14 edits are named nowhere: markers, fixtures, environment names. None stops a test from running. |

A task's branch can land in another task's merge. SEL-292's 5 tests are explained in SEL-293's RESULT, SQ-172R's in SQ-172's, HB-204's skip in HB-203's. I count those as said.

**The rule the filing asks for would refuse far too much.** It refuses a removed test that the task file does not name. Only 5 of the 72 merges had a task file that names every test it lost; 28 more had one that names their files. A task rarely knows beforehand which test its change replaces. The RESULT is where it is said.

## What the gate did

- **A test function gone from a file that stays:** the changed file is always run (`gate_plan.py`, `always.changed_tests`), so its remaining tests ran. Nothing says that one is gone.
- **A whole test file gone:** since SEL-264 (2026-12-18) the gate runs what reads or imports the file. It does not say that the file is gone.
- **A new skip mark:** the file runs, the test is skipped, and the merge is green.

## What this cannot show

- A test that stays and checks less: a weaker assertion, a dropped `parametrize` case, a wider tolerance.
- Tests left out by configuration (`addopts`, `testpaths`), and tests that are not Python (57 merges touch such files).
- Work that reached main by hand and not by the dispatcher.
- 38 of the 224 conditional skips on new tests are named in neither text. I read 6; each is a missing database, browser or data file.

## Checked by hand

- **Five counted**, drawn at random: three were right. Two, both CTAI-157's, were moves out of the suite that the script calls removed. So the 438 is too high by about 202, all in that one merge.
- **Five not counted** (squiddy `d13703a557`, factory `4a3a45ae48`, `ffe09d41b1`, `9465dd4f83`, seldon `555de5c9fb`): no test removed and no skip added in any.
- **Another way to count** (`crosscheck.py`, plain diff lines and not parsed code): the same 557 names both ways, none only in one.
- **What a merge brought:** main's own log where it still reaches (2,345 merges), else the commits between two merges (156). On 2,339 of them both ways agree but for one arnold commit.

## Run it again

`PYTHONPATH=. python docs/evidence/deleted_tests/count.py <GitHub folder>` writes `rows.csv`, one row each (output kept in `count.txt`; 25 to 65 s). Its columns `in_task` and `in_result` find names by word only; who said what was then read. `crosscheck.py` takes 10 s.

## The rule built from it (SEL-363)

`seldon/core/removed_tests.py` makes this comparison at every finish (`tests_removed_unsaid`) and at the Stop gate, and refuses
nothing. A test is said by its function's name; its file's name is enough only when the whole file went. So the field means
"not said by name", not "said nowhere".

| Replay (`replay.py`, `replay.txt`, `replay.csv`) | Expected | Got |
|---|---|---|
| Merges named, of the 78 that removed a test or newly skipped an old one | 59 | 59 |
| Of the 7 silent ones, with their tests | 7, 13 | 7, 13 |
| Tests named | 409 | 411 |

- **The 2 more tests** are HB-175's: it put an `xfail` on the whole of `tests/test_hb151_nearby_recorded.py`. This count lists
  that as one module row; the rule names each old test the mark reaches.
- **Of the 1,238 other merges that touch a test file, 4 are named.** ICSP-057 is the same kind of mark (4 tests). CTAI-211,
  FAC-721 and SQ-315 removed tests and merged after this count was taken, so `rows.csv` does not have them.
- `red_finish.txt` holds the tests before the code; `transcript_check.py` compares the re-recorded serial transcript.

## One added test for one removed test (SEL-373)

REVIEW-028 F-01 and F-04: one added test excused every removed test it was like, and any of the same name; a test that was moved or
renamed and switched off in one branch was named in no way. Now each added test stands for at most one removed one (equal
bodies first, then the most alike, 0.7 as before; a same name alone is not enough), and the skips of such a pair are compared.
`replay.txt` and `replay.csv` hold the replay after the change; the table above is SEL-363's.

| Replay | Before | After |
|---|---|---|
| Merges named, of the 78 | 59, with 411 tests | 59, with 412 |
| The 7 silent ones | 7, with 13 tests | 7, with 13 |
| Other merges named, of 1,238 | 4, with 40 tests | 5, with 42 |
| Longest comparison | 6.0 s | 9.3 s, beside test runs |

- **The longest comparison is no longer than before.** Old and new code run by turns on the merges with the most test files,
  on a loaded machine: 10.4 s and 10.1 s at most (critical-thinking-ai `d0f49f476e`).
- **Three tests are newly named, and I read each: all three are right.** Comparing every one of 1,381 merges by both rules, no
  other test differs.
  - hazbrief-mcp `55b23c79b1` (HB-252): `test_check_without_the_graph_is_asked_for_and_says_so` and
    `test_check_against_the_committed_snapshots_passes` went with the switches `--no-graph` and `--snapshot`. Both had been
    excused by new tests that check something else.
  - hazbrief-mcp `96ec9c31c7` (HB-193): `test_the_two_parts_are_told_apart_without_colour`. A test of that name in another
    file checks the reverse of the old rule; the old file's own notes list it as retired and replaced.
- **A same name alone hid one test in the whole record**, that last one, so asking for alike bodies as well costs no wrong name.
- `red_one_for_one.txt` holds the new tests' failures on the code before.
