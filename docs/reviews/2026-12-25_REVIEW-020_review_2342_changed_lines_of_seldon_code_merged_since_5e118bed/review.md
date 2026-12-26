# REVIEW-020: 2342 changed lines of seldon's code merged since 5e118bed

**Task:** `cc_tasks/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed.md`, with ADDENDA 01 and 02. **Date:** 2026-12-25.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the red run of this task's tests on the reviewed code, `red_before_fix.txt`; the test that shows
F-05, `red_tests_queued.py`, and its red run, `red_queued.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `5e118bed` (exclusive) to `524382a4`, an ancestor of `main` (exit 0): SEL-290, SEL-291, SEL-294
  to SEL-298, and REVIEW-019's own fix.
- **Counted files:** 23 files, 2,342 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_m7/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 303,823 tokens and 32 tool calls, and ran neither the suite nor
  subagents.
- The reviewer read this worktree at `560a1eac`, later than the range's end.

## How each finding was checked

The report's 17 findings became 14 rows. L4-1 was merged into F-04, and L4-2 into F-02 and F-05.

- **F-01 to F-03 (fixed here):** nine test cases failed on the reviewed code and pass now.
- **F-05:** shown by a test in `red_tests_queued.py`, red here: the live run's gate was ended with SIGTERM.
- **F-04:** read at its live lines, not run. The closure is read once at the head of the round, and the block that holds
  the lease before the fast-forward reads only the task's own state again.
- **The others** were read at their live lines. F-11 is PLAUSIBLE: no false author line was looked for or seen.

## Class

- **F-01** is `operator_authority`: the calls it let through are those of a session the operator withdrew or stopped.
  REVIEW-018 F-05, the same fault in the two checks before it, was `other`.
- **F-02 and F-03** are `data_loss`: the line is the pass record of a whole run. The reach table, which the same file
  can name, is drawn again by the next run and is not data in this sense.
- **F-04 and F-05** are `other`: they let a change in under a red main, or close merges for a false one. Neither loses
  data nor acts in the operator's place.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/commands/dispatch_stations.py:764` | The tool gate wrote andon_halted before it printed the refusal, and read the event store outside any guard. When the write or the read failed (a store lock held past its wait, a full disk) the hook exited 1, which the CLI takes as leave to go on, so a session whose task the operator withdrew or stopped with --hard made the call. SEL-291 closed this for the session guard and the network gate and named these steps as left. | fixed; test `tests/test_review020_a_stop_stands_and_mains_record_is_not_lost.py::test_a_withdrawn_tasks_call_is_refused_when_the_halt_cannot_be_recorded` |
| F-02 | major | CONFIRMED | data_loss | `seldon/commands/dispatch_main_run.py:129` | A pass that could not commit what main's child left (a refused commit, a held index, a full disk) deleted the file all the same. Where the project's pass record is its whole suite (gate_record.at scheduled) that file held the only copy of the run's ledger line. A pass that died between the commit and the delete appended the line twice. | fixed; test `tests/test_review020_a_stop_stands_and_mains_record_is_not_lost.py::test_a_ledger_line_a_pass_could_not_commit_is_committed_by_the_next` |
| F-03 | major | CONFIRMED | data_loss | `seldon/commands/dispatch_main_run.py:266` | The ledger line of a whole run was in the child's memory until the reach recording after the gate ended, though the gate_run already said a pass would commit it. A child killed during the recording lost the line. AD-034-R72 says only the recording is lost. | fixed; test `tests/test_review020_a_stop_stands_and_mains_record_is_not_lost.py::test_a_child_killed_while_it_records_the_table_leaves_the_ledgers_line` |
| F-04 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2678` | The merge round reads the closure a red main holds once, before its gate, on the stated ground that no run on main is made while a session is in flight. AD-034-R72 ended that. A red recorded while the round gates does not stop its merge, though ADDENDUM 53 section 3 says a red run closes merges from the moment it is recorded. No test records a red during a round, and the suite runs main's child inside the pass by default. | fixed; test `tests/test_sel315_a_red_main_stops_the_merge_under_way.py::test_a_red_main_recorded_while_the_round_gates_stops_its_merge` |
| F-05 | major | CONFIRMED | other | `seldon/commands/dispatch_main_run.py:162` | When main's child is found dead, every process group of this user that works in the scratch checkout is ended, whatever the child was doing and whoever holds the checkout's lock. A run started by hand since (seldon gate main) is ended too, and its gate is then recorded as a red main, which closes merges and opens an Issue. | fixed; test `tests/test_sel315_a_red_main_stops_the_merge_under_way.py::test_a_dead_childs_cleanup_leaves_a_run_by_hand_alone` |
| F-06 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:4146` | An inspection that fails on every tick is said on stderr only: no event, no count and no notification. The holder then never reaps the session. | wont_fix: recorded below the work bar (DN-016): SEL-290 chose to go on after a failed inspection, and no inspection that fails on every tick is on record. The tool gate still delivers a stop to the session, and since F-01 it does so when the store cannot be written. |
| F-07 | minor | CONFIRMED | other | `seldon/core/gate_reach.py:842` | A change to the recorder's refusal rules keeps every row made under the older rules, and nothing asks its author whether it should void them. SEL-291 made such a change and the row format stayed 3. | wont_fix: recorded below the work bar (DN-016): ruled. AD-034 ADDENDUM 54 keeps a row until its test file is next recorded, and the whole map is drawn again within five days of passing runs. SEL-291 scanned seldon's tests for the newly refused form and found one call, of the kind that is still accepted. |
| F-08 | minor | CONFIRMED | other | `seldon/core/gate_defaults.yaml:28` | If main stays red for more than two days the reach table passes the seven days its cadence was measured for, and no plan or notice says so. | wont_fix: recorded below the work bar (DN-016): a known trade that ADDENDUM 54 makes and dispatch status shows the table's age. A main that stays red rings on its own. |
| F-09 | minor | CONFIRMED | other | `seldon/core/gate_reach.py:1551` | The trial of a changed recorder before its merge records only the test files the branch adds or changes, so an unchanged test file the new recorder would refuse is not seen until main's next recording. | wont_fix: recorded below the work bar (DN-016): the scope is SEL-297's own. A refused row makes its test file run in every gate it fits, so the cost is time, not a missed test. |
| F-10 | minor | CONFIRMED | other | `README.md:61` | The README lists reproducibility (same input slice, same output, deterministic) among the properties Seldon enforces. The agents are model sessions, and the README itself says they receive no graph slices yet. | wont_fix: recorded below the work bar (DN-016): documentation, which no test shows, and not in the reviewed diff. |
| F-11 | note | PLAUSIBLE | other | `seldon/core/asked_first.py:65` | Any agent that opens its author line with Desktop thread puts its task ahead of ordinary work: nothing checks the line against who filed the task. | wont_fix: recorded below the work bar (DN-016): ruled in AD-034-R70, which reads the author line. It moves a task in the order and gives it no authority. No false line is on record. |
| F-12 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:2678` | Reviews keep finding a value read, a long step run, and the value acted on without a second reading (REVIEW-017 to 019 F-01, SEL-271, SEL-295, F-04 here). The known pattern is one validation of every input under the lock (Kung and Robinson 1981). | wont_fix: recorded below the work bar (DN-016): structural. REVIEW-019 F-09 records the same cause for task states. SEL-315 is told to put the closure's second reading beside SEL-271's, in one place. |
| F-13 | minor | CONFIRMED | other | `README.md:132` | The README's Install goes from pip install to the whole suite, with no first project and no expected output. | duplicate: REVIEW-016 F-58 records the same claim at the same place (docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml). |
| F-14 | minor | CONFIRMED | other | `seldon.yaml:493` | coverage_map.max_age_s is validated and read by nothing since SEL-297. | duplicate: REVIEW-019 F-10 records the same claim at the same place (docs/reviews/2026-12-24_REVIEW-019_review_1714_changed_lines_of_seldon_code_merged_since_303e2d47/findings.yaml). |
<!-- findings-table:end -->
