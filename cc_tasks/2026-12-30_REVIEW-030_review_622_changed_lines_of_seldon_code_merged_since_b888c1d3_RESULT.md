12 findings (8 minor, 4 note; no blocker, no major); 2 fixed, 3 queued (SEL-379), 7 declined (wont_fix).

# RESULT: REVIEW-030, 622 changed lines of seldon's code merged since b888c1d3

**Task:** `cc_tasks/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3.md` (no addenda). **Date:** 2026-12-30.
**Record:** `docs/reviews/2026-12-30_REVIEW-030_review_622_changed_lines_of_seldon_code_merged_since_b888c1d3/`: `review.md` (the findings
table), `findings.yaml`, `reviewer.md` (the report, verbatim), `red_tests_queued.py`, `red.txt` and `issues.jsonl`.

Recall used: seldon:2026-12-30_REVIEW-029_review_585_changed_lines_of_seldon_code_merged_since_a94027c4_RESULT, seldon:LESSON-003

**The change under review was three features (a prompt version for one model, a renamed graph's receipts, a declared list of plugins) and
REVIEW-029's own fixes. One of those fixes was incomplete: a dead supervisor's number could still get a stranger's processes killed. That is closed here.**

## Fixed here (each test was red on the merged code first)

- **F-01 (minor, data loss):** a dead supervisor's process group was still signalled by its number alone when the group had no live leader. After a
  restart that can be the operator's own shell job. A supervisor now starts with a mark its children inherit, and a group without a leader
  is signalled only when a member carries it.
  Test: `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py::test_a_strangers_group_whose_own_leader_has_ended_is_not_signalled`, with one
  beside it for an unread process table, and one assertion in `tests/test_sel127_release_pass.py` that the supervisor gets the mark.
- **F-02 (minor, operator authority):** a launch turned on a declared plugin that the operator had turned off. It is now left off, and the finish
  names it as not loaded. None of seldon's five declared plugins is off today.
  Test: `tests/test_a_session_loads_a_declared_list_of_plugins.py::test_a_named_plugin_the_operator_turned_off_stays_off`.

**One existing test changed its meaning.** `test_what_a_dead_supervisor_left_in_its_group_is_still_ended` held F-01's fault as right. Its group now carries
the mark.

## Follow-up task

**SEL-379** (`e4305b54`), after this one, test-first. In each case a reading that failed is recorded as an empty one:

- **F-03:** an orphan's finish says nothing was ended when the process table was lost partway through the stop.
- **F-04:** a session's start record without its plugin or server fields reads as a clean session.
- **F-05:** a list of processes that the supervisor could not write is taken for an empty list.

The five cases of `red_tests_queued.py` show them; all five were red. The task passed `part_criteria` (`section_found: True`) and
`touches_lint.py`. No failure class holds them.

## Declined (wont_fix, below the work bar)

- **F-06:** a release recorded on `main` while its graph was renamed on a branch is not found after a merge commit. Branches here are rebased.
- **F-07:** the call that lists the plugins gets the project's `.env` names in its environment.
- **F-08:** that call is made twice for each worktree launch.
- **F-09:** the start record is read from the log's last launch.
- **F-10:** no adopter document names the new keys.
- **F-11:** four places decide whether a process is still ours.
- **F-12:** a misspelt `dispatch` key is accepted without a word.

## Coverage

- **Range:** `b888c1d3..0b969748`, an ancestor of `main` (exit 0). 9 files and 622 lines, counted again.
- **How it ran:** one diff, read by one fresh general-purpose subagent with the three-part prompt. It imported the eight changed modules alone and
  ran their changed functions. It could not run `ps`, real graphs or a dispatcher, and read those parts.
- **Severity:** the reviewer called F-01 and its test major. I made it minor, as REVIEW-029 F-02 was; `review.md` says why.

## Orphans (`review_findings.py orphans`)

5 of 12: F-01 and F-02 until this task completes; F-03, F-04 and F-05 until SEL-379 does. `review_findings.py check`: OK.

## Tests run

148 passed, 0 failed, in the 9 test files that reach the changed code: the three named above; `test_review003_session_pgid.py`;
`test_a_sessions_own_runs_are_named_and_stopped.py`; `test_sel112_sweep_keeps_the_branch.py`; `test_sel114_supervisor_lost.py`;
`test_sel114_release_pin.py`; and `test_dispatch_parallel.py`. The first run of the last one was cut off by my own 5-minute limit while the machine was
busy. It was run again whole, in three parts, and passed. The suite was not run. No linter was run: `ruff` is not installed here.

## Departures

- **One order changed:** the follow-up was filed before Part A's `issues` run, so that each Issue carries its final disposition.
- **Two fixes in one commit.**
- **SEL-379 was registered on this branch and not on `main`,** because `seldon cc file` writes where it is run. Its file reaches `main` with this
  merge; until then only this branch has it. Its registration also added 46 lines to `state/prior_art_queries.jsonl`, committed here.
- **Its registration did not finish one check:** the prior-art verify of AD-034 passed its 600 s limit. Nothing was recorded, and the
  dispatcher's verdict work does it.

## Left outside the worktree

Nothing. `/tmp/seldon_span_r15`, which held the diff, the reviewer's work directory and this task's logs, was removed by exact path. No tree was
copied.

## Spend

408,335 tokens at `part_complete` for Part A, against the estimate of 450k for the whole task. The reviewer accounts for 218,765 of it. The final
figure is on Part B's own record.
