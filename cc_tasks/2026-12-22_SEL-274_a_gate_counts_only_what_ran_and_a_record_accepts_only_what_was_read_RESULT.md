# RESULT: SEL-274, all eleven REVIEW-016 findings (F-13 to F-23) are fixed, each with a test

**The acceptance check for both Parts passes on the committed fix (`baf63a65`): 85 passed.** The same file, run before
any fix, gave 61 failed and 24 passed (`sel274_red_run.txt`, beside the review's `findings.yaml`). The budget's seconds
and the table's age limit are unchanged.

**One related test failed once, and its cause is not proven** (see Tests).

**Not run:** the full suite. `seldon gate plan` says the merge gate will run it, because `pyproject.toml` and the
recorder force a full plan and the reach table is past its age.

**Two checks fail, on older material.** `seldon prior-art verify` on the AD-034 family exits 2. Every receipt in the new
ADDENDUM 44 passes. The ten problems are `id_not_returned` in ADDENDA 14, 19 and 22, which this task did not touch.
`seldon verify` also exits 2, with 3 issues, none naming a file this branch changed: three older files whose hash is out
of date, 1071 governed documents never cataloged, and an earlier commit (`c283fa86`) that bypassed the commit hook.

Recall used: seldon:AD-038-R44, seldon:AD-036-R62, seldon:2026-12-04_SEL-142_filing_4584424b_is_answered_finished_work_lands_first_a_replay_says_what_it_lands_and_no_write_defaults_to_human_RESULT, seldon:LESSON-004

**Failure class:** none (the lookups of seldon/core/gate_reach.py, seldon/core/gate_budget.py and seldon/core/controls.py returned only candidate groups) | seen before: first | cause: each reader takes a missing or unreadable measurement for a clean one (record: docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml F-13 to F-23) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What changed

| Finding | Before | Now |
|---|---|---|
| F-13 | A changed line inside a multi-line string that began with `#`, or was blank, counted as a comment and selected no test. | `tokenize` decides what is a comment or a blank line. |
| F-14 | A reach table made by another version of the recorder was trusted. | It is stale. The scheduled run comes due for it and re-records it even if main has not moved. |
| F-15 | A test file the recorder never observed was written down as reaching nothing. | It is run again; if it is still unobserved, no table is made and the file is named with the reason. |
| F-16 | A gate that timed out or ran no test counted as having run every file. | It counts only if it did not time out and ran tests. One departure is described below. |
| F-17 | A change was charged with a failure even when a later gate of its branch ran that file. | The charge is dropped. |
| F-18 | Tests that read source code as text were not selected when that source changed. | The recorder records the `.py` files and package directories a test opens itself, as opposed to importing. An unused import in an arbitrary module now selects the pyflakes test in `test_sel081`. |
| F-19 | `ReadMcpResourceDirTool`, and any tool the gate had no name for, went through under a held Network header. | The first is judged as an MCP call. Unknown tools are refused. |
| F-20 | Quoting a kept branch in a task wrote a `lands` edge. | Only the `**Lands:**` header does. Registration names a branch quoted without one and prints the line to add. |
| F-21 | The printed read-none line, pasted unedited, passed as an empty search. | A reader holding `<` or `>` is `malformed`, and the template leaves the row count to be written. |
| F-22 | `coverage` was not a dev extra, and only its import was checked. | `coverage>=7.10` is a dev extra, and the probe refuses an older version. |
| F-23 | Three places passed `mix_stderr` to Click's test runner. | One helper, `split_runner()`, passes it only when the signature has it. |

AD-034 ADDENDUM 44 records the rulings and amends AD-034-R30, R32, R57, R58, AD-038-R44 and AD-036-R63, through six
pending register records that are numbered at merge. `review_findings.py issues` updated 11 Issues with 0 failures.
Those Issues say fixed now, before this branch has merged.

## What the task asked to be said

- **F-14, the cost of a stale table.** Until a project's next scheduled run re-records its table, every plan that needs
  the table is full, and new launches are held as they are for an over-age table. For seldon this adds almost nothing
  today: its table is already about 583,000 s old against a limit of 172,800 s. Each consumer pays one such round after
  the release is promoted.
- **F-16, a departure from the task's text.** The task says a gate counts only with a positive `tests_run`. Where the full
  tier is the `gate_record` command, as in squiddy, `tests_run` is always null, so that rule would never count its full
  passes. A **passing** `gate_record` run therefore counts; a failed or timed-out one does not.
- **F-19, why unknown tools are refused.** The list of tools to refuse was too short twice, and each time a tool that
  reaches out went through silently. A list of tools to admit fails the other way: a new local tool is refused, which
  the session sees at once. I built the list from the tools offered to 450 dispatched sessions. `SendMessage` is
  refused, because its recipient can be a cloud session; 2 of 403 logged sessions had used it.
- **F-20, why the form without a header is gone.** SEL-142 let a named branch count as finished work to land. No test can
  tell "land X" from "do not land X" in prose. The live graph has 9 `lands` edges, 5 of them written from a named
  branch, all from ended tasks, so nothing in the queue changes.
- **F-23, confirmed without the network.** Click 8.3.1 and 8.5.0 are installed in sibling environments, and their
  `testing.py` says `mix_stderr` was removed in 8.2. This environment has 8.1.7; the suite was not run on a newer Click.

## Tests

- **Related tests.** 69 files in three shards gave 1270 passed, 6 skipped and 2 failed. No code under `seldon/` changed
  after they started.
- **Failure 1, fixed.** SEL-171's completeness test found `inspect.getsource(` inside a fixture string in my new file. The
  fixture now imports `getsource` directly. That file and the new one pass together (114 passed).
- **Failure 2, cause not proven.** `test_the_same_call_resumes_and_runs_nothing_that_landed` (SEL-175) counted 4 units run
  where 3 were expected, so one unit was retried. F-15 adds a reason to retry, so I looked for it: 0 of 60 fresh
  recordings and 0 of 401 real rows from an existing re-record needed a retry for it. The likelier cause is a unit passing
  its 60 s timeout while the machine's load was 60 to 160, but the evidence was deleted with the temp directory. The
  test then passed 4 times out of 4. Its assertion now prints which unit was retried and why.
- **Changed expectations.** `test_replay_says_what_it_lands.py` pinned the F-20 behaviour and now pins the new one, with the
  reason. The serial transcript fixture was re-recorded; only the three new control plants differ.

## What to watch

These are predictions; nothing has been measured live.

- After the first re-record, most `seldon/` changes should select some tests with reason `source_read`, the pyflakes test
  among them. If not, F-18 is not fixed.
- Selected test-seconds per change will rise. The budget still applies, so a selected test can be left to the scheduled
  run.
- A `network_refused` record naming a tool other than WebFetch, WebSearch or `mcp__*` is either a reach stopped or a local
  tool missing from `controls.LOCAL_TOOLS`.
- Another SEL-175 retry failure: read the reason the test now prints.

## Still open

1. **What the recorder cannot see (F-18):** source handed to a child that is not Python, such as `grep`, and `shutil`
   copies. `source_readers` stays in `seldon.yaml` for those.
2. **An older fault, not fixed:** the recorder's progress thread can write to its log just after it closes, which prints a
   traceback and loses nothing. I saw it once in the 20 recordings behind those 60 rows; the code that closes the log
   is unchanged from before this task.

## Files outside the task's Touches

- `seldon/core/gate_plan.py` and `seldon/commands/dispatch_gate.py` (F-14), `seldon/core/gate_reach_hook/sitecustomize.py`
  (F-18), `seldon/commands/cc.py` (F-20).
- `pyproject.toml` and `README.md` (F-22); `seldon.yaml`, one comment only.
- Fifteen existing test files and one fixture: they now build tables with the current recorder's version, use
  `split_runner()`, or pin the changed behaviour.
- `docs/design/AD-034_ADDENDUM_44_...md`, the pending register records, and the prior-art log lines the tool writes.
