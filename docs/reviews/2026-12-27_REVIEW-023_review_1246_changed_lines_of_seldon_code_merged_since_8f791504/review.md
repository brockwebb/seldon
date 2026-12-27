# REVIEW-023: 1246 changed lines of seldon's code merged since 8f791504

**Task:** `cc_tasks/2026-12-27_REVIEW-023_review_1246_changed_lines_of_seldon_code_merged_since_8f791504.md` (no addenda). **Date:** 2026-12-27.
**Governing:** factory DN-007 and F-048 (merged code is reviewed by a session that did not write it), DN-016 (the work
bar), F-010 (a finding is an Issue). **Record:** in this directory: `findings.yaml`; the reviewer's report, `reviewer.md`,
verbatim; the tests that show F-01 to F-05, `red_tests_queued.py`, and their red run, `red_queued.txt`; the Issues'
checkpoint, `issues.jsonl`.

## What was covered

- **Range:** `main` from `8f791504` (exclusive) to `63b6a147`, an ancestor of `main` (exit 0): the code of SEL-320, SEL-322 to
  SEL-329, and one recheck of the model lock.
- **Counted files:** 20 files, 1,246 added and deleted lines, counted again to match the task.
- **How the review ran:** one group, its diff at `/tmp/seldon_span_r8/change.diff`, read by one fresh general-purpose
  subagent. Its prompt was the scope paragraph (naming `CLAUDE.md`), then factory's `review_prompt_change.md` with the
  diff path, then `review_prompt_generic.md`. It used 312,914 tokens and ran neither the suite nor subagents.
- The reviewer read this worktree at `062e2b8e`, whose `seldon/` is the range's end.

## How each finding was checked

The report's 14 findings became 12 rows. L4-1 was merged into F-01 and L4-2 into F-03: each asks for the test of the
other's fault.

- **F-01 to F-05 (queued):** nine test cases in `red_tests_queued.py`, all red here, each for its own fault.
- **F-08** was measured on seldon's own store.
- **The others** were read at their live lines.

**Two severities were changed.** The reviewer called F-01 major. It is recorded as minor: the repeated event loses nothing
and starts no session, and ADDENDUM 59 section 5 says no task is held for the refusal that shows it now. The reviewer called
F-05 (L2-3) a note; a failing test shows it, so it is a minor. Both are worked.

## Class

All twelve are `other`. None loses data, spends without bound or takes the operator's authority, so nothing was fixed here.
F-05 comes nearest to data loss: after `--back` the store's new lines are in no commit. The lines from before are kept in
`refs/seldon/events` and in the file on disk, and only a person runs the command.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:3857` | The reason of a merged task held for its return is cut at 400 characters and then compared, unstripped, with the stored one, which was stripped. Where the cut falls after a space the two never match, so every pass appends another event saying the same, where Amendment 59.1 says once per change. The refusal of evidence ruled short (SEL-112's shape) is cut exactly there. Its test calls the act once. | fixed; test `tests/test_sel331_a_held_tasks_reason_and_evidence.py::test_f01_a_refusal_ruled_short_is_written_once` |
| F-02 | minor | CONFIRMED | other | `seldon/core/controls.py:1478` | The signal guard takes the word after -c, or after one -- behind it, for the script. A shell takes any options there, so bash -c -x 'pkill x', bash -c -e -- 'pkill x' and sh -c -o pipefail 'killall x' go through, and so does a pkill behind the recommended start line and a --. SEL-327 closed one spelling at each of these two places; no addendum lists the rest as gaps. | fixed; test `tests/test_sel332_the_signal_guard_reads_past_options.py::test_f02_a_signal_behind_an_option_after_c_or_the_start_line_is_read` |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:3923` | A consumer whose checkout is missing or moved overwrites a held task's true block reason with answers_unresolved, though ADDENDUM 59 section 5 says a consumer that cannot be read changes nothing. The test of that rule plants only a connection error. | fixed; test `tests/test_sel331_a_held_tasks_reason_and_evidence.py::test_f03_a_consumer_whose_checkout_is_gone_changes_nothing` |
| F-04 | minor | CONFIRMED | other | `seldon/core/completion_gate.py:361` | Amendment 59.1 admits a held merge when the record its evidence names is in the store and passed. A gate_recorded event is in the store and is never looked up, so a finish that names a missing one is accepted. The docstring excuses only a ledger's line. | fixed; test `tests/test_sel331_a_held_tasks_reason_and_evidence.py::test_f04_a_gate_recorded_event_the_store_lacks_is_not_evidence` |
| F-05 | minor | CONFIRMED | other | `seldon/core/event_ref.py:690` | cut-over --back asks whether git ignores the store after the cut-over took the file out of HEAD, so a store that was tracked and is also matched by an ignore rule comes back untracked, in no later commit. The command's help says --back commits it. | fixed; test `tests/test_sel331_a_held_tasks_reason_and_evidence.py::test_f05_a_tracked_store_that_an_ignore_rule_also_matches_comes_back_tracked` |
| F-06 | minor | CONFIRMED | other | `seldon/core/completion_gate.py:446` | Amendment 59.1 lists the filed return among what a held task needs, and the guard does not ask for it when the merge has a full gate. seldon cc complete asks for itself; seldon task close and task update do not. | wont_fix: recorded below the work bar (DN-016): the behaviour is stated, so no failing test was written. ADDENDUM 59 section 5 and the function's docstring both say a held merge on a full gate is admitted as before. The ruling's sentence and that section read differently; making them agree is a decision about R41, not a fix. |
| F-07 | minor | CONFIRMED | other | `seldon/core/event_ref.py:519` | Nothing tells the operator that git ignores a project's event store. Its history is then one unpushed copy, where the README promises a tracked log. Only the cut-over's own code asks. | wont_fix: recorded below the work bar (DN-016): a missing report, which no ruling asks for, so no test shows it. The one project known to stand so is named in SEL-323's RESULT, with the commands that end it; whether to run them waits on the operator there. |
| F-08 | note | CONFIRMED | other | `seldon/core/gate_budget.py:308` | The search for a test file's newest scoped time has no bound on the gates it reads, where the search for a whole run stops after ten. | wont_fix: recorded below the work bar (DN-016): measured, not slow. On seldon's store (249 scoped gates) the worst case, the most often chosen file made to have no time, read 119 records in 0.4 s; a file no gate chose took 0.01 s. |
| F-09 | note | CONFIRMED | other | `seldon/core/guard_defaults.yaml:10` | The default list of refused folders, which ships to every project, names one operator's private project. | wont_fix: recorded below the work bar (DN-016): Amendment 36.1 of AD-038-R44 names both folders and says why they are in seldon's own list. The entry can only refuse, so no test shows a fault. |
| F-10 | note | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:3571` | Three places carry an ignored store's lines out of a worktree, where the common_dir placement would leave none to carry; for a tree with no kept record the message names no remedy. | wont_fix: recorded below the work bar (DN-016): structural, and no test shows it. AD-040's cut-over is the cause's fix and SEL-323 made it take an ignored store; the carrying covers a project until it has cut over. |
| F-11 | note | CONFIRMED | other | `README.md:18` | The README's Install goes from pip install to the whole suite, with no first project and no expected output. | duplicate: REVIEW-021 F-12 records the same claim at the same place (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
| F-12 | note | CONFIRMED | other | `seldon/core/controls.py:1370` | The signal guard is a reader of shell text that gains a rule per spelling. The cause is that every session runs as one user. | duplicate: REVIEW-021 F-09 records the same claim about the same guard (docs/reviews/2026-12-26_REVIEW-021_review_1382_changed_lines_of_seldon_code_merged_since_524382a4/findings.yaml). |
<!-- findings-table:end -->
