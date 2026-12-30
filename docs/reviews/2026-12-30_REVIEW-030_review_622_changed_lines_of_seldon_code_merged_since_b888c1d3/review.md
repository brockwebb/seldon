# REVIEW-030: 622 changed lines of seldon's code merged since b888c1d3

**Task:** `cc_tasks/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3.md` (no addenda). **Date:** 2026-12-30.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work bar), F-010 (a
finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`, verbatim; the tests that show
F-03 to F-05, `red_tests_queued.py` (since SEL-379 in `tests/test_a_reading_that_failed_is_not_an_empty_one.py`); the red runs, `red.txt`; the Issues' checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `b888c1d3` (exclusive) to `0b969748`, an ancestor of `main` (exit 0): SEL-365 (a prompt version for one model),
  SEL-366 (a renamed graph keeps its receipts), SEL-367 (a session loads the plugins its project declares), and the fixes of REVIEW-029.
- **Counted files:** 9 files, 622 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r15/change.diff`, read by one fresh general-purpose subagent. Its prompt was the
  scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md`. It
  used 218,765 tokens and ran neither the suite nor subagents.
- **What it ran:** the eight changed modules imported alone, and their changed functions on made-up cases, all through `review_run.py`.
- **What it could not run:** anything that needs `ps`, a real graph, squiddy's kit or a dispatcher. It read those parts. The tests written here use
  real processes.

## How each finding was checked

The report's 14 findings became 12 rows: L4-1 is in F-01, and L4-2 is in F-04. Line numbers are those of `0b969748`.

- **F-01 and F-02** were red on the merged code first and are fixed. F-01's tests use real processes.
- **F-03 to F-05** are shown by the five cases of `red_tests_queued.py`.
- **F-06 to F-12** were read at their lines. For F-06, the merge history of seldon and squiddy was read as well.

**Severity changed:** F-01, major to minor, as REVIEW-029 F-02 was: it needs a dead supervisor, its number given again, and a stranger's group whose
own leader has ended. L4-1, major, is the test that held F-01 as right, and goes with it.

**F-01 is not a duplicate of REVIEW-029 F-02.** That row was closed as fixed. Its `review.md` named this case under "What still holds" as an accepted
remainder; no Issue held it.

**What F-01's fix departs from:** the reviewer also asked for the boot time in the lease. The mark already tells a group from before a
restart from one after it, so it was left out.

## Class

- **F-01, `data_loss`:** the signal could end the operator's own job or another task's, as in REVIEW-029 F-02 and REVIEW-003 F-05.
- **F-02, `operator_authority`:** a launch undid a switch the operator had set.
- **The rest, `other`:** a record that says too little, or a remark.

## What still holds after the fixes

- On macOS a program of the system's own hides its environment. When only such programs (`/usr/bin/git`) are left in a dead supervisor's group, the
  group is named on stderr and left to end by itself.
- A supervisor started before this release has no mark. If it dies and its group has no leader, that group is named and left alone.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | data_loss | `seldon/commands/dispatch_worktree.py:1177` | A dead supervisor's process group was still signalled by its number alone when the group had no live leader. After a restart, or once the supervisor's own group had emptied, that can be a stranger's group whose leader ended first, as in a shell pipeline whose first command is done. REVIEW-029 F-02 closed only the case of a live leader, and its control test held this one as right. A supervisor now starts with a mark that its children inherit, and a group without a leader is signalled only when a member carries that mark. | fixed; test `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py::test_a_strangers_group_whose_own_leader_has_ended_is_not_signalled` |
| F-02 | minor | CONFIRMED | operator_authority | `seldon/core/session_loads.py:70` | A launch wrote `true` for a declared plugin that the operator had turned off, so his switch did not reach unattended sessions. AD-034-R82 lets a launch turn plugins off and says what a session may load; it does not let one be turned on. Such a plugin is now left as he set it, and the finish names it as declared and not loaded. None of the five declared today is off. | fixed; test `tests/test_a_session_loads_a_declared_list_of_plugins.py::test_a_named_plugin_the_operator_turned_off_stays_off` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1255` | When the process table is lost after an orphan's stop has sent its signals, the function returns False, so the finish records that no orphaned session was ended although one was. | fixed; test `tests/test_a_reading_that_failed_is_not_an_empty_one.py::test_a_stop_whose_process_table_is_lost_midway_still_says_it_signalled` |
| F-04 | minor | CONFIRMED | other | `seldon/core/session_loads.py:106` | A start record that lacks `plugins`, `mcp_servers` or a server's `source` reads as a session that loaded only what was declared. AD-034-R82 asks the finish to say when it could not be read. The suite's start records are written by hand and always carry the fields; the real records of CLI 2.1.358 carry them too. | fixed; test `tests/test_a_reading_that_failed_is_not_an_empty_one.py::test_a_start_record_without_the_fields_it_is_read_by_is_not_a_clean_session` |
| F-05 | minor | CONFIRMED | other | `seldon/core/own_processes.py:261` | A list of a session's processes that its supervisor could not write is said only on the supervisor's own stderr. If the supervisor then dies, the pass that ends the orphan finds no list, takes it for an empty one, and its finish can say that nothing was left running with no error beside it. | fixed; test `tests/test_a_reading_that_failed_is_not_an_empty_one.py::test_a_list_the_supervisor_could_not_write_is_said_on_the_orphans_finish` |
| F-06 | minor | CONFIRMED | other | `seldon/core/prior_art.py:1689` | `git log --follow` leaves a register's old path at the commit that renamed its folder. It misses a release recorded on main while the rename waited on a branch that was then merged, and takes the rename for the recording commit when the rename also rewrote most of the register. | wont_fix: recorded below the work bar (DN-016): the reviewer showed it in scratch histories that do not arise here, so no test was added. A task branch is rebased onto main and fast-forwarded; the last merge commit in squiddy, the only repository with a declared former name, is of 2026-10-16. A register gains rows and is not rewritten. The command before this span missed the first case too. |
| F-07 | minor | CONFIRMED | other | `seldon/core/session_loads.py:52` | `claude plugin list` runs with the pass's whole environment, the project's `.env` names included, which SEL-254 withholds from a session. | wont_fix: recorded below the work bar (DN-016): the withholding keeps those names from a model's shell. This call runs the pinned CLI with fixed arguments and no model, as the model lock's npm calls do with the same environment (seldon/models.py:1268). No test shows a name leaving. |
| F-08 | minor | CONFIRMED | other | `seldon/commands/dispatch.py:4333` | The CLI is asked for its plugins twice for each worktree launch: by the pass, for the command it records, and by the supervisor, for the command it runs. The two can differ, and a list that could not be read is said in the log and not on the launch record. | wont_fix: recorded below the work bar (DN-016): the finish records what the session did load, from the session's own start record, and that is what AD-034-R82 is judged by. The second question costs 0.7 s. No case of a difference was seen or written as a test. |
| F-09 | note | CONFIRMED | other | `seldon/core/session_loads.py:82` | The start record is taken from the last launch in the log and not from the launch the finish names. | wont_fix: recorded below the work bar (DN-016): no path was found that writes an older launch's finish after a newer launch has begun, so no test on the real path can show it. |
| F-10 | note | CONFIRMED | other | `README.md` | No document for adopters names `session_plugins`, `session_account_servers`, `former_names` or `seldon models prompt`. | wont_fix: recorded below the work bar (DN-016): a documentation gap no test shows. Without the keys nothing changes, and each is explained where it is set, in seldon.yaml, and in its design addendum. |
| F-11 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1177` | Four places decide whether a process is still the dispatcher's own, each with its own mix of pid, start time and environment. | wont_fix: recorded below the work bar (DN-016): a structural remark with no failing case of its own. The case it led to is F-01, fixed here. |
| F-12 | note | CONFIRMED | other | `seldon/core/dispatch.py:1259` | A misspelt key in the `dispatch` block, such as `session_plugin`, is accepted without a word, and the limit it meant to set is off. | wont_fix: recorded below the work bar (DN-016): it is so for every key of the block and older than this span. An older release has to load a file that holds newer keys, so a refusal would be wrong, and a missing `session_loads` field on the finish shows it. |
<!-- findings-table:end -->
