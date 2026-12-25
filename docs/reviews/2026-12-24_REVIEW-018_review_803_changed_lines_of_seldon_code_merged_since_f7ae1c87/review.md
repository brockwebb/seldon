# REVIEW-018: 803 changed lines of seldon's code merged since f7ae1c87

**Task:** `cc_tasks/2026-12-24_REVIEW-018_review_803_changed_lines_of_seldon_code_merged_since_f7ae1c87.md`. **Date:** 2026-12-24.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report,
`reviewer.md`, verbatim; the tests' red run on the base code, `red_before_fix.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `f7ae1c87` (exclusive) to `303e2d47`, an ancestor of `main` (exit 0): SEL-277, SEL-279, SEL-280,
  SEL-281, SEL-283, SEL-286 and REVIEW-017's own fixes.
- **Counted files:** 12 files, 803 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_dec_span3/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`, verbatim. It used 334,611 tokens and 107 tool calls, and ran neither the
  suite nor subagents. Its small probe scripts wrote only to temporary directories.
- The reviewer read this worktree at `0f209f89`, later than the range's end. The locations in `findings.yaml` are lines
  after this task's fix.

## How each finding was checked

The report's 18 findings became 16 rows: L4-1 was merged into F-04 and L4-2 into F-02.

- **F-01 (fixed here):** five test cases failed on the base code, each by launching, merging or redriving withdrawn work.
- **F-02, F-04, F-05, F-06:** the reviewer's probes were run again here with the same results. For F-05 the command itself
  was run too: exit 1 and no refusal. For F-04 the live logs were read: two of seldon's dead supervisors left a tree that
  no record names, and both trees are on disk.
- **F-03:** read here at all three launch paths and in `usage_limit.hold`, not run.
- **F-09:** the reviewer's probe was run again here: every form it lists is admitted.
- **The rest:** read here at their live lines.
- **pyflakes:** the three unused imports the reviewer saw are marked `noqa: F401`; not a finding.

## Classes and the work bar

- **F-01** is `operator_authority`, as REVIEW-017 F-01 and F-02 were. REVIEW-017 named this gap as "the instant between"
  the read and the write. It is longer than that: the write waits for the store's lock.
- **F-02** is `other`: the session ends early, but its commits and its tree are kept, so no data is lost.
- **F-05** is `other`, as REVIEW-016 F-19 and REVIEW-017 F-08 were.
- **F-06** is major here and minor in the report: REVIEW-017 F-07, which also let a scoped gate miss a test, was major.
- F-02 to F-06 go to two follow-ups, SEL-290 and SEL-291. The other rows are minors and notes that no failing test shows,
  or a duplicate.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | operator_authority | `seldon/core/artifacts.py:99` | The dispatcher read a task's state and then wrote it in two steps, and the write first waits for the event store's lock, up to 300 s while a merge round holds it. An operator's withdrawal granted that lock first was written over with in_progress, and the work was launched or merged. The check and the append are now one step under the lock, for the claim, the four re-merges and the redrive. | fixed; test `tests/test_review018_a_withdrawal_is_never_written_over.py::test_a_task_withdrawn_after_the_claims_last_read_is_not_launched` |
| F-02 | major | CONFIRMED | other | `seldon/commands/dispatch.py:4052` | An inspection callback whose own error record cannot be written (a store-lock timeout, a full disk) raises out of _run's wait, and since REVIEW-017 F-04 _run then ends the session. A healthy paid session is killed because a line about it could not be written. | fixed; test `tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py::test_a_session_outlives_an_inspection_that_cannot_be_recorded` |
| F-03 | major | CONFIRMED | other | `seldon/commands/dispatch.py:2760` | The machine's one usage-limit trial is taken, and the pass recorded as launched, before the claim, which can now refuse for a stop file or a changed state. Nothing launches and every repository is held for another interval (3,600 s). The parallel pass and the lane have the same order. | fixed; test `tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py::test_a_claim_a_stop_file_refuses_spends_no_trial_and_is_no_launch` |
| F-04 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:835` | A parallel or lane supervisor that dies never wrote dispatch_worktree_named, and _end_dead_holder writes no worktree_kept, so no sweep ever reads the tree and its scratch folder stays with it. Two such trees are on disk in seldon. The tests plant the record that path never writes. | fixed; test `tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py::test_a_dead_supervisors_tree_goes_when_its_task_ends_unless_it_holds_something` |
| F-05 | major | CONFIRMED | other | `seldon/commands/dispatch_stations.py:773` | tool-gate exits 1 on any exception in the session guard or the network gate, and the CLI lets a call through on any non-zero exit but 2. A Workflow call with scriptPath ~nosuchuser/x.js raises RuntimeError there and is neither refused nor recorded. | fixed; test `tests/test_sel291_a_gate_that_fails_refuses.py::test_a_workflow_script_in_an_unknown_users_home_is_refused_by_the_command_itself` |
| F-06 | major | CONFIRMED | other | `seldon/core/gate_reach_hook/sitecustomize.py:324` | In a process without coverage.py the hook checks a child's environment but not its flags. A Python child started with -E or -I ignores PYTHONPATH and runs unseen, and the reach row the old rule refused is accepted, so a scoped merge gate can leave out a test that reaches the code. | fixed; test `tests/test_sel291_a_gate_that_fails_refuses.py::test_a_child_that_ignores_the_recorder_refuses_the_row` |
| F-07 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:881` | The stop files are read at the start of a pass and at each claim, not between the merges and gates a pass runs in between, so one placed during the first merge does not stop the next. | wont_fix: recorded below the work bar (DN-016): no test shows a ruling broken. The stop file holds launches (AD-034 ADDENDUM 36, line 24), and a supervisor's own merge has never read it. |
| F-08 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:4188` | _claim's re-read of the graph sits outside the try that turns a failed claim into a record, so a brief database fault there raises out of the pass. | wont_fix: recorded below the work bar (DN-016): read, not shown by a test. Nothing is written or launched, and the next pass tries again. |
| F-09 | minor | CONFIRMED | other | `seldon/core/controls.py:1017` | The Workflow script reader misses an isolation option split from its colon by a comment, written with an escaped key, or set by a method on the next line, and a workflow run by name or path from inside a script. | wont_fix: recorded below the work bar (DN-016): a limit of reading text. AD-038 ADDENDUM 31 section 4 states it for names built at run time and for a workflow run by name; the other spellings are recorded here. |
| F-10 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:4116` | When _run ends a session whose holder failed, it says so on stderr only. No event names the pid, the signal or the error, and the session log gets no EXIT line, so the store shows holder_gone. | wont_fix: recorded below the work bar (DN-016): read, not shown by a test. SEL-290 removes the ordinary way to reach this path. |
| F-11 | note | CONFIRMED | other | `docs/design/AD-034_ADDENDUM_49_an_expired_sign_in_after_a_sleep_is_an_interruption.md:11` | The addendum says ADDENDUM 48 and AD-034-R68 are on a branch that has not merged. Both are on main. | wont_fix: recorded below the work bar (DN-016): a dated note on numbering that was true when written; no ruling rests on it. |
| F-12 | minor | CONFIRMED | other | `README.md:130` | The README does not say that each launch gets a folder under ~/.seldon/tmp, when it goes, or that SELDON_SCRATCH_HOME moves it. Only the session protocol names the folder. | wont_fix: recorded below the work bar (DN-016): documentation, which no test shows. AD-034 ADDENDUM 48 and docs/conventions/dispatched_session_protocol.md describe the folder. |
| F-13 | note | CONFIRMED | other | `README.md:1` | README's Install goes from pip install to the full suite, with no first project and no expected output. | duplicate: REVIEW-016 F-58 records the same claim at the same place (docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml). |
| F-14 | minor | PLAUSIBLE | other | `seldon/core/controls.py:919` | The network gate has been short four times (SEL-136, SEL-274, SEL-279, this review) because it reads what a call says, not where its traffic goes. The known pattern is an egress proxy or sandbox with a default-deny list. | wont_fix: recorded below the work bar (DN-016): a design question no test shows. It needs its own decision note; the Issue keeps it for that. |
| F-15 | minor | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:4399` | What a launch left behind is worked out from four event types, leases, process groups and lsof; no single record owns a launch's resources and their end. | wont_fix: recorded below the work bar (DN-016): structural, not shown by a test. The one combination known to be missed is F-04, which is queued. |
| F-16 | minor | CONFIRMED | other | `seldon/core/dispatch.py:964` | The scratch home and the lsof timeout are set in code; only an environment variable moves the first, so a launchd job and a shell that set it differently refuse each other's folders. | wont_fix: recorded below the work bar (DN-016): no test shows a wrong result, and nothing on this machine sets the variable. The timeout is a named constant with its basis. |
<!-- findings-table:end -->
