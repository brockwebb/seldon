# SEL-188R Part A: the first pass checked, the doubts settled, and what it missed

**Date:** 2026-12-08. **Session:** the SEL-188R dispatched session (task `76140824`), on branch
`worktree-iridescent-dreaming-umbrella`. **First pass:** `~/kg-archive/inbox/sel188_preclass_2026-12-07/class_chunk_1.md`
to `class_chunk_6.md`. All six chunks are present and complete: they parse to 974 of the 976 test functions their lists
name. The two they lack were added after the pass (section 5). **Definitions:** SEL-183's
(`docs/evidence/sel183/classification_launch.md`), AD-041-R1/R2/R5, and the four rules of section 4. **Method and every
instruction given to a reader:** `data/blind_instructions.md`, `data/full_instructions.md`, `data/adj_instructions.md`.
**Tools:** `tools/` (rebuild everything with `tools/rebuild.sh`).

## 1. The sample check (step 1)

**The draw** (`tools/draw_sample.py`, seed 188). For each test file, 20 % of its collected tests rounded up, with at
least 3 (all of them when it has 3 or fewer). This came to 389 of the six chunks' 1,466 tests, 24 % to 29 % a chunk.
Six read-only subagents classed them blind, one a chunk (Sonnet). Each was told not to open the first pass, and each
reported that it had not. The first pass's own class cell is read as SEL-183 and the first pass both counted it: the
first class named, which is the cheapest claim (`tools/first_pass.py`).

**Agreement, blind against first pass** (`tools/compare.py`, `data/compare.json`). "Class" means the same cheapest
class. "Pass" means both say, or both deny, that some claim needs a whole pass or a real adapter. The pass measure is
the one that decides whether a test can leave the scaffold.

| chunk | sampled | class agree | pass agree |
|---|---:|---:|---:|
| 1 | 57 | 51 (89.5 %) | 49 (86.0 %) |
| 2 | 80 | 52 (65.0 %) | 54 (67.5 %) |
| 3 | 61 | 50 (82.0 %) | 56 (91.8 %) |
| 4 | 67 | 52 (77.6 %) | 62 (92.5 %) |
| 5 | 56 | 46 (82.1 %) | 47 (83.9 %) |
| 6 | 68 | 56 (82.4 %) | 48 (70.6 %) |
| **all** | **389** | **307 (78.9 %)** | **316 (81.2 %)** |

| first pass's class | sampled | class agree | pass agree |
|---|---:|---:|---:|
| R1 | 206 | 191 (92.7 %) | 196 (95.1 %) |
| R2 | 88 | 74 (84.1 %) | 50 (56.8 %) |
| W | 37 | 24 (64.9 %) | 35 (94.6 %) |
| W-adapter | 54 | 18 (33.3 %) | 33 (61.1 %) |
| unknown | 3 | 0 | 2 |
| no first-pass row | 1 | 0 | 0 |

**Every disagreement** (82 tests, 61 functions) is in section 7. Each one was then decided from the code (step 2):
the blind reading was right in 28 and the first pass in 16. Neither was right in 15, one differed only in wording, and
22 are the cases of `test_sel076_part_a`'s mutation test, settled by measurement (section 6).

## 2. No chunk reached 90 %, so every chunk was classed here (step 2)

The rule is mechanical: at 90 % class agreement or better a chunk's rows are adopted, and below it the chunk is
classed here. Chunk 1 came closest, at 89.5 %. So no row of the first pass is adopted. Every chunk was classed again:

1. **Blind re-class of the rest.** Eight read-only subagents classed the 654 functions that were not sampled. Those
   functions hold 739 tests. Each subagent classed blind, by function, under the same instructions plus
   `data/full_instructions.md` (`data/full_group_*.tsv`).
2. **Merge and compare.** The sampled and the full readings were merged into one reading a function
   (`tools/merge_blind.py`, `data/blind_merged.json`, 979 functions) and compared with the first pass. 640 functions
   agree on both class and pass-need (65.7 % of the 974 the first pass has). 750 agree on class (77.0 %).
3. **Adjudication.** The other 339 functions went to six adjudicator subagents (Opus), with both readings and the
   code. They decided 345 rows, since some parameters split. The first pass was right in 99, the blind reading in 166,
   neither in 79, and both in 1 (`data/adj_group_*.tsv`, each row with a one-sentence reason).

So a row of `classification_all.md` is either "classed here: blind = first pass" (two independent readings agreed) or
"classed here: adjudicated", with the verdict.

**How good the first pass was, against the final classes** (`tools/check_report.py`, `data/check_report.json`):

| scope | tests | class right | pass-need right | moves-or-stays right |
|---|---:|---:|---:|---:|
| the sample | 389 | 83.8 % | 86.1 % | 85.9 % |
| all six chunks | 1,466 | 82.0 % | 87.0 % | 86.8 % |

Chunk 2 is the weakest at 65.4 % on class. Most of that is one row: the 102 cases of `test_sel076_part_a`'s mutation
test, which the first pass classed W-adapter. The first pass's headline, "77 % movable", came out at 67.0 % on its own
rows (982 of 1,465), because a class cell with a W claim in it was counted under its cheaper class. The final share for
the same tests is 69.4 % (1,018 of 1,466). The headline was high; the two errors behind it mostly cancel.

**What the disagreements were.** Most were one of four kinds:
- **R2 marked W-adapter.** A real git repository or a real hook was used only to reach a state, and the first pass
  classed the test by that adapter. The rule of section 4.3 settles this: an adapter used for setup is not a claim.
- **The pass half missed.** A test asserted a whole command's end state, but the first pass classed it by its decision
  alone, or the other way round.
- **A pure function counted as effectful.** The function takes its effect as an argument (`run`, `connect`, `git`,
  `sleep`, `clock`); those are R1.
- **An inline git read counted as pure.** `gate_plan.plan`, `parallel_findings` and `deletion_refusal` (which queries
  Neo4j) read git or the graph inline; those are R2.

**A known soft spot.** The adjudicators did not draw one boundary the same way: whether "nothing was written" after a
refusal is a whole-pass claim. Groups 2 and 5 counted it as W. Group 6 counted it only when a helper checked several
end-state facts. Under AD-041 a rule test can assert that its decision returns no events, so the stricter reading would
move more tests. This boundary sits inside the band between the two end states of `end_state.md`. It does not move the
band's edges.

## 3. Citations checked by code (step 3)

Every row's rule function and `file:line` was checked by `ast` against this branch (`tools/cite_check.py`,
`data/cite_check.json`). A row passes when one of its named functions is defined in the cited file and the cited line
falls inside that function's span, with 15 lines of slack either side. A row may cite several `file:line`s, and any one
of them can satisfy the check.

| verdict | rows |
|---|---:|
| ok (function at the cited line) | 1,459 |
| ok, a file outside `seldon/` that exists (a script, `.gitignore`) | 8 |
| no function named (a whole pass, a pin, a constant) | 51 |
| near: function in the file, line outside its span (corrected) | 11 |
| elsewhere: function not in the cited file (corrected to where it is) | 9 |
| no line cited (filled in) | 8 |
| missing: a name cited that nothing under `seldon/` defines | 33 |

Each corrected row carries its correction in `classification_all.md`'s "cite check" column. The correction names the
function the cited line actually lies in, and where the named function is.

None of the 33 "missing" rows is a wrong citation, so nothing is struck:
- 27 are SEL-183's rows whose rule cell reads "same", "same cascade", "the whole pass" or "the pass's idempotence".
  SEL-183 wrote these as references to the row above, and its own table resolves them.
- 4 are whole-pass or prose cells ("cadence blocked evidence", "whole dispatch once pass …").
- 2 are pins, on a `seldon.yaml` comment and on README text.

`classification_all.md` marks all 33 as "no function named".

No citation was found to name a function that does not exist. The real errors are near misses, where a line was right
but the name next to it was the caller's or the callee's. For example, `resolve_all` was cited at
`returns.py:190`, which is `resolve_answers`. `load_dispatch_config` was cited at `dispatch.py:1531`, which is
`_load_parallel_config`.

## 4. The doubts, one rule each (step 4)

The readers applied these rules (`data/blind_instructions.md`, rules 1 to 6), and the adjudicators were bound by them.

1. **A two-claim test.** Every claim gets a class. `class` is the cheapest claim's class (R1 < R2 < W-adapter < W),
   for comparison with SEL-183 and the first pass. `+` holds the others. **Counting:** a test *moves* only when no
   claim needs a pass or a real adapter. A two-claim test with a W or W-adapter claim *stays*, and its rule half is
   counted separately as a new rule test ("rule halves", 340 tests). So the tests that still need a pass are not
   understated: 495 stay, and 340 of them are two-claim.
   SEL-183's own rows were classed by the claim the name states, with secondary claims in a note. Its notes were read
   by the same rule: a note naming a secondary wiring claim ("Secondary: … (W)", "the kept-worktree half is W") adds
   W, and parameters share their siblings' notes (`tools/sel183_rows.py`, `tools/build_all.py`). This moved 10 SEL-183
   rows, 339 s, from moves to stays.
2. **"Whole command" tests.** These are multi-step `seldon` commands, or one library call doing several effects end to
   end, against real git and/or Neo4j, with the test asserting the end state. The end-state claim is **W**, not a
   class of its own. A decision the command takes inside is R1 or R2 where it lives, and goes in `class`, with W in
   `+`. The first pass's label "W (whole command)" is read as W.
3. **A real hook run as a child.** The hook's decision (what it refuses or allows) is R1 or R2, by the function the
   hook calls. A claim about the process itself (exit code, stdin, settings registration, the child's environment) is
   **W-adapter**. A hook used only to reach a state is setup, not a claim. On this reading, the three Stop-hook files
   the first pass doubted come out as follows. `test_sel124_*`: 9 tests, all R1 or R2, none needing a pass.
   `test_friction002_stop_hook_gate.py`: 9 tests, all R1 or R2, of which two keep a whole pass and one a W-adapter
   half. `test_stop_gate_dirt_after_checks.py`: 6 tests, each R1 or R2 with a W-adapter half, because each asserts the
   hook's exit.
4. **Imports the scaffold, runs no pass.** Class by the function the test calls: R1 if it is pure, R2 if the rule is
   inline with an effect. There are 863 such movers; 800 of them already run in under 0.5 s.
5. **A source-text pin** reads a module's text. It is R1, with evidence starting "pin:".
6. **A parameter** is classed per id where the ids differ. Only `test_sel076_part_a`, `test_sel013r`'s refusal case and
   `test_sel038`'s `[squiddy]` cases differ.

## 5. What the first pass missed, and `test_sel176_*` (step 5)

On this branch, 103 test files name `dispatch_scaffold`. They hold 1,579 tests (`pytest --collect-only`,
`data/collect.txt`; `tools/inventory.py`, `data/tests.json`).

- **The 97 files of the first pass** hold 1,466 tests on disk, against its lists' 1,456. Its lists came from SEL-175's
  JUnit, and later commits added tests to those files.
- **The 5 files SEL-183 classed** hold 108 tests. They are adopted as SEL-183 recorded them, with the note rule of 4.1.
  They are not part of the first pass, so the 90 % rule does not apply to them.
- **Missed: `tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`** (5 tests, 97.7 s in SEL-186's
  gate). It was added by SEL-184 (`41985cea`, 2026-12-07 23:52 EST), after the first pass. It is classed here: two
  W-adapter contract tests, one R1 lookup, one R1 pin, and one R1 test with a W-adapter half.
- **Missed: `tests/test_dispatch_parallel_held.py::test_a_worktree_is_named_by_its_primary_checkout`.** It was added
  by SEL-181 Part A (`ee9427eb`, 2026-12-08 00:58 EST). It is classed here as R2: `qc.repository_name` runs git. It has
  no JUnit row yet; the newest whole-suite gate ran before it existed.
- **Why `tests/test_sel176_*` showed 0 tests.** The first pass's file lists were read from SEL-175's whole-suite gate
  JUnit, which started 2026-12-07 00:33 EST. `tests/test_sel176_an_unreadable_config_value_does_not_stop_promotion.py`
  was added by `ab64177f` at 2026-12-07 03:00 EST, after that gate ran, so SEL-175's record has no row for it. It holds
  9 tests on disk, and SEL-186's gate (2026-12-08 00:12 EST) records all 9 (45.3 s). It is classed with chunk 2.

The reach table these files are selected by (`state/reach_table.json.gz`, recorded at `38a53fb0`, 2026-12-07 01:08)
predates both `test_sel176_*` and `test_sel184_*`. Part B's selection shares therefore leave them out. They hold
143 s, 1.4 % of the suite.

## 6. One measured rule: `test_sel076_part_a`'s 102-case mutation test

The body is `if not W.evidential_check(command, templates): return`, followed by two real pytest runs, on a green tree
and on a red one (`tests/test_sel076_part_a.py:158-167`). A case the classifier refuses therefore claims only the
refusal (R1, `evidential_check`). A case it accepts also claims the real runs (W-adapter). The readers saw 22 of the
102 ids. SEL-186's JUnit splits the rest cleanly: 83 ids took 0.00 s and 19 took 3.5 s to 11.4 s. Every id above 0.5 s
is classed R1 + W-adapter and every id below it R1 (`tools/build_all.py:SEL076_ACCEPTED_S`). This split agrees with all
22 blind readings, which found 3 accepted and 19 refused. It also agrees with the adjudicator's group of 3 accepted ids.

## 7. Every sample disagreement

`first pass` is the first pass's class cell. `blind` is the blind reading (class + other claims). `final` is the row in
`classification_all.md`. `basis` names who was right: `adjudicated:A` means the first pass, `B` the blind reading,
`neither` a third answer, and `measured` the rule of section 6.

| chunk | test | first pass | blind | final | basis |
|---|---|---|---|---|---|
| 1 | `test_sel091_neo4j_tests_start_on_an_empty_graph.py::test_sel091_a_dispatcher_claim_left_by_an_earlier_test_does_not_stop_a_later_tests_pass` | W | W-adapter | W | adjudicated:A |
| 1 | `test_sel103_cut_over.py::test_refuses_a_held_pass_lease` | W-adapter | R2 | R2 + W | adjudicated:neither |
| 1 | `test_sel111_completion_reads_the_merged_launch.py::test_r30_landing_with_a_part_unrecorded_is_blocked_and_the_merge_kept` | W | R1 + W | R1 + W | adjudicated:B |
| 1 | `test_sel125_r41_reads_a_merged_finish.py::test_a_merge_gate_that_is_not_ok_or_not_full_is_refused[False-full]` | R2 | R1 | R1 + R2 | adjudicated:neither |
| 1 | `test_sel127_release_pass.py::test_a_promotion_with_no_configured_count_removes_nothing_and_says_so` | R1 (reads seldon.yaml) + W | R2 + W-adapter | R1 + W | adjudicated:A |
| 1 | `test_sel145_own_code_merged_routes.py::test_a_pass_step_that_reports_every_exception_passes_own_code_merged_through` | W | R1 | R1 | adjudicated:B |
| 2 | `test_friction001_reconcile.py::test_a_cc_line_is_committed_and_the_task_launches` | R2 + W | W | R2 + W | adjudicated:A |
| 2 | `test_sel022_standing_pre_lease_refusals.py::test_a_dead_holder_lease_rings_once_naming_lease_reap` | R1 + R2 | W | R1 + R2,W | adjudicated:neither |
| 2 | `test_sel022_standing_pre_lease_refusals.py::test_a_planted_key_rings_once_writes_nothing_more_and_clears_when_removed` | R1 + R2 + W | W | R1 + R2,W | adjudicated:A |
| 2 | `test_sel040_interrupted_session_resumed.py::test_an_interrupted_task_resumes_in_its_kept_worktree_once_the_api_answers` | W | R2 + W | R1 + W | adjudicated:neither |
| 2 | `test_sel040_interrupted_session_resumed.py::test_no_resume_without_a_redrive_or_without_the_kept_tree` | R1 (one `is_dir`) | R2 | R1 | adjudicated:A |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-de` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[/opt/anaconda3/bin/python -c 'print(1)'-se` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[bash -o pipefail -c '/opt/anaconda3/bin/py` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[env PYTHONPATH=. /opt/anaconda3/bin/python` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -e x cc_tasks/2026-11-30_x_RESULT.md-` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[grep -q pytest cc_tasks/2026-11-30_x_RESUL` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --cache-show -p no:cacheprovider-se` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest --markers -p no:cacheprovider-seldo` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest -V-seldon_declared]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ --fixtures -p no:cacheprovid` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider --overri` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -p no:cacheprovider -o addop` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/ -q --collect-only -p no:cach` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest tests/../../../green/proj/tests -q ` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[pytest {green}/tests -q -p no:cacheprovide` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate main-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate plan-seldon_declared]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon gate run-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[seldon verify-default]` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest` | W-adapter | R1 | R1 | measured |
| 2 | `test_sel076_part_a.py::test_sel076_part_a_every_accepted_check_passes_green_and_fails_on_a_planted_red_tree[sh -c '/opt/anaconda3/bin/python -m pytest` | W-adapter | R1 + W-adapter | R1 + W-adapter | measured |
| 2 | `test_sel081_store_lock_and_reconcile.py::test_sel081_the_reconciler_registers_a_desktop_task_file_as_itself_on_desktops_behalf` | W | R2 + W | W | adjudicated:A |
| 3 | `test_desk004r_tool_commits_what_it_writes.py::test_a_refused_hook_commit_raises_and_leaves_the_index_as_found` | W-adapter | W | W | adjudicated:B |
| 3 | `test_desk004r_tool_commits_what_it_writes.py::test_install_is_idempotent_and_commits_nothing_twice` | W-adapter | W | W | adjudicated:B |
| 3 | `test_sel023_filing_kind_hand_dispatch_file_and_push.py::test_a_refused_cc_file_leaves_the_tree_as_it_was` | W (whole command) | R1 + W | R1 + W | adjudicated:B |
| 3 | `test_sel034_kept_worktree_events.py::test_a_kept_tree_of_a_live_task_union_merges_its_events_into_mains_log` | R2 + W-adapter | W | R2 + W | adjudicated:neither |
| 3 | `test_sel041_gate_call_sites.py::test_a_project_without_slices_runs_its_gate_command_and_records_it` | W | R2 + W | R2 + W | adjudicated:B |
| 3 | `test_sel052_filing_answers.py::test_decision_project_in_a_worktree_with_pending_records_projects_the_numbered_ones` | W-adapter | W | R2 + W | adjudicated:neither |
| 3 | `test_sel052_filing_answers.py::test_the_mcp_verbs_are_the_cli_with_the_same_refusals` | W (whole command) | R1 + W | R1 + R2,W | adjudicated:neither |
| 3 | `test_sel062_part_a.py::test_part_a_the_fingerprint_covers_the_code_that_enforces_the_limits` | R1 (reads the enforcing files) | R2 | R1 | adjudicated:A |
| 3 | `test_sel073_part_a.py::test_part_a_the_controls_report_every_known_gap_and_still_say_ok` | W-adapter | R1 + W-adapter | R1 + W-adapter | adjudicated:B |
| 3 | `test_sel115_network_gate.py::test_an_admitted_call_and_a_planted_call_write_nothing` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 3 | `test_sel115_network_gate.py::test_the_finish_reads_the_sessions_log_against_its_header_and_records_it` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |
| 4 | `test_dispatch_disk.py::test_a_pass_launching_several_worktrees_measures_again_before_each` | R2 + W | W | R2 + W | adjudicated:A |
| 4 | `test_dispatch_model_receipt.py::test_a_task_whose_header_names_a_role_is_launched_as_that_role` | R1 (reads the task file and the model lock) + W | W | R1 + W | adjudicated:A |
| 4 | `test_dispatch_parallel_held.py::test_a_worktree_is_named_by_its_primary_checkout` |  | R1 + R2 | R2 | adjudicated:neither |
| 4 | `test_dispatch_premises.py::test_a_task_with_no_premises_block_launches_and_its_launch_lists_the_review` | R1 + W | W | R1 + W | adjudicated:A |
| 4 | `test_dispatch_premises.py::test_plant_a_held_lease_in_a_named_sibling_repository_refuses` | R1 + R2 + W-adapter | W | R1 + R2,W | adjudicated:neither |
| 4 | `test_friction001_registration_premises.py::test_a_false_premise_refuses_registration_with_its_output` | R1 (reads the task file; `run` injectable) + W | R2 + W | R1 + W | adjudicated:A |
| 4 | `test_friction001_registration_premises.py::test_an_unrunnable_premise_refuses_too` | R1 (reads the task file; runs the check as a child process by default) | R2 | R1 | adjudicated:A |
| 4 | `test_friction001_stations_tree.py::test_a_genuinely_failing_test_is_a_defect_the_gate_holds_the_session_on` | R1 (reads the task file; `run` injectable) + W | R2 + W | R1 | adjudicated:neither |
| 4 | `test_friction001_stations_tree.py::test_a_missing_file_no_branch_holds_is_named_as_missing` | R1 (touches the filesystem: `Path.exists`) | R2 | R2 | adjudicated:B |
| 4 | `test_sel013r_answers_files_its_return.py::test_a_task_with_no_answers_header_completes_as_before` | R1 (reads the task file) + W | R2 + W | R1 + W | adjudicated:A |
| 4 | `test_sel013r_answers_files_its_return.py::test_fixture_an_answering_task_is_refused_then_returned_then_completed` | W | R2 + W | R2 + W | adjudicated:B |
| 4 | `test_sel101_part_a.py::test_sel101_create_link_merges_on_from_rel_to` | unknown | R1 | R1 | adjudicated:B |
| 4 | `test_sel101_part_a.py::test_sel101_nested_captures_each_see_their_appends` | W-adapter | R2 | R2 | adjudicated:B |
| 4 | `test_sel111_return_closes_at_merge.py::test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open` | W | R2 + W | R2 + W | adjudicated:B |
| 4 | `test_sel128_evidence_env_and_task.py::test_sel128_part_a_the_gate_reading_uses_the_declared_names` | R2 | R1 | R1 | adjudicated:B |
| 5 | `test_disp001_launch.py::test_the_long_stem_is_ninety_characters` | unknown | R1 | R1 | adjudicated:B |
| 5 | `test_dispatch_stuck_and_journal.py::test_a_pass_commits_an_uncommitted_desktop_line_and_dispatches` | W | R2 + W | W | adjudicated:A |
| 5 | `test_friction002_stop_hook_gate.py::test_a_session_let_go_with_its_gate_unpassed_is_never_merged[passing]` | R2 + W | W | R2 + W | adjudicated:A |
| 5 | `test_merge_commit_refused_at_finish.py::test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round` | W-adapter | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 5 | `test_sel018_relative_dispatch_paths.py::test_a_declared_interpreter_resolves_at_the_primary` | W-adapter | R2 + W-adapter | R2 | adjudicated:neither |
| 5 | `test_sel040_addendum_files_and_launch_premises.py::test_the_dispatcher_re_checks_every_premise_at_launch_today` | W | R1 | R1 | adjudicated:B |
| 5 | `test_sel042_verify_pending_and_name_limit.py::test_registration_warns_when_the_stem_leaves_little_room_for_an_addendum` | R1 | R2 | R1 | adjudicated:A |
| 5 | `test_sel042_verify_pending_and_name_limit.py::test_verify_reports_the_pending_records_and_does_not_raise` | R1 + W-adapter | R2 + W | R1 + R2 | adjudicated:neither |
| 5 | `test_sel070_part_a.py::test_part_a_a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue` | R2 + W | R1 + W | R1 + R2,W | adjudicated:neither |
| 5 | `test_sel096_withdrawn_lines.py::test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them` | W-adapter | R2 + W | R1 + R2,W | adjudicated:neither |
| 6 | `test_friction002_worktree_only.py::test_a_write_to_the_primary_from_inside_the_session_is_refused_recorded_probe` | unknown | W-adapter | W-adapter | adjudicated:B |
| 6 | `test_gate_record_computed_limit.py::test_a_pass_that_prints_nothing_for_longer_than_the_stall_interval_is_stopped_as_stalled` | W-adapter + R2 | R2 + W-adapter | R2 + W-adapter | adjudicated:both |
| 6 | `test_loop001_register_seq.py::test_the_records_a_merge_numbers_are_projected_into_the_graph` | W-adapter | W | W | adjudicated:B |
| 6 | `test_sel034_terminal_task_stops_session.py::test_the_holders_inspection_writes_the_stop_and_reaps_a_live_session` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel034_terminal_task_stops_session.py::test_the_withdrawal_answers_the_task_terminal_stop_when_one_is_written` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel038_journals_and_held_releases.py::test_a_superseded_register_release_held_compressed_reads_its_rows[squiddy]` | W-adapter | R2 + W-adapter | R1 + W-adapter | adjudicated:neither |
| 6 | `test_sel046_merged_kept_branch_dedupes.py::test_a_branch_that_merged_another_tasks_kept_branch_drops_the_reconciled_copies` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |
| 6 | `test_sel046_merged_kept_branch_dedupes.py::test_a_pair_under_one_id_that_differs_is_not_dropped_and_is_still_named` | R2 | R1 + R2 | R1 + R2 | adjudicated:B |
| 6 | `test_sel080_part_a.py::test_sel080_the_controls_hold_every_stack_plant` | W-adapter | R1 + W-adapter | R1 + W-adapter | adjudicated:B |
| 6 | `test_sel114_supervisor_lost.py::test_planted_control_a_holder_that_is_alive_is_left_alone` | W-adapter | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 6 | `test_sel158_a_passed_estimate_is_a_look_not_a_stop.py::test_the_look_rings_the_notifier_once_per_launch_not_once_per_poll` | W | R2 + W-adapter | R2 + W-adapter | adjudicated:B |
| 6 | `test_stop_gate_dirt_after_checks.py::test_both_kinds_of_dirt_are_reported_each_as_its_own` | R2 | R1 + R2,W-adapter | R1 + R2,W-adapter | adjudicated:B |
