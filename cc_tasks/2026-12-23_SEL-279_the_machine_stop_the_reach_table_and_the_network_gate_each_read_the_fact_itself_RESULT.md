All three REVIEW-017 findings (F-06, F-07, F-08) are fixed, each with a test that failed first.

# RESULT: SEL-279, the machine stop, the reach table and the network gate each read the fact itself

**Task:** `cc_tasks/2026-12-23_SEL-279_the_machine_stop_the_reach_table_and_the_network_gate_each_read_the_fact_itself.md` (no addenda). **Date:** 2026-12-23.

Recall used: seldon:AD-038-R57, seldon:AD-037-R32, seldon:AD-038-R44, seldon:LESSON-004

## What changed

| Finding | Before | Now |
|---|---|---|
| F-06, stop path | A registry value only newer code accepts made the running release refuse every pass, including the one that would promote the newer code | The stop path reads `refresh.holds_dir` alone (`models.registry_holds_dir`), so that pass reaches its release step. A stop file there is obeyed. When `holds_dir` itself cannot be read, everything still refuses, the release step too |
| F-07, new directory | A code file added in a directory the reach table never saw selected no test that lists the tree above it | It selects the tests that list the nearest directory above it that existed at the table's commit. The root is never asked |
| F-08, network gate | Under `Network: none`, a `Monitor` WebSocket and a remote `Agent` went through, and `Monitor` commands were not in the egress record | The WebSocket's host is held to the allowlist, an `Agent` or `Task` isolated anywhere but in a worktree is refused under any header, and `Monitor` commands are read. The egress record now names the tool |

The usage-limit record's path comes from the same key, so it also no longer depends on the rest of the registry.

**`Workflow` is held too.** Its reference documents only `isolation: 'worktree'`, but the pinned CLI (2.1.357) contains
the remote path, with the message "not available in this build". The gate reads the script and refuses any `isolation`
that is not the literal `worktree`. It also refuses a script it cannot read, which includes every workflow called by a
saved name: a session under a Network header has to pass the script inline or by a readable `scriptPath`.

**The rulings:** AD-038 ADDENDUM 31 amends R44 and R45, with two pending register records that are numbered at merge.
Ten planted controls were added, six to refuse and four to admit. Each is one more hook run when the limits are tried.

## The count for F-07

It does not decide between the two rules. Over the last 20 commits on main that added or deleted a code file, the parent
alone, the nearest existing directory and every ancestor each select 1 test, because the committed table lists almost no
code directories. I chose the nearest existing directory because the task requires a file in a directory the table holds
to select what it does today, and asking every ancestor would change that. The count and its script are in
`docs/evidence/new_directory_listing/`.

## Tests

- **Red first:** 24 of the 36 cases failed on the base code; the other 12 are planted controls and admitted forms
  (`docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/red_before_fix_sel279.txt`). One case was added later, for a git failure, so there are 37.
- **Acceptance check:** 37 passed.
- **Test files that use the changed code:** all 222 passed in the files run first, then 720 of 722 in 36 more. The two failures, in
  `tests/test_dispatch_serial_transcript.py`, came from the ten new controls, which lengthen the recorded
  transcript. I re-recorded it: it equals the old one once exactly those ten rows are removed
  (`docs/evidence/network_gate_local_tools/transcript_check.py`), and both cases pass now.
- **The whole suite was not run.** The merge gate plans a full run for this branch: the reach table is stale, and
  `gate_reach.py` is a forced path.
- **Changed plant:** `tests/test_review016_the_operators_word_and_a_lost_holders_session.py` broke the registry with a bad
  `cache_boundary_utc`, which no longer hides the stop path. It now removes `holds_dir`.

## What the gate still does not see

- A Workflow script that builds the option's name at run time, or runs another saved workflow from inside itself.
- An agent type whose own definition file sets an isolation: the call names only the type.
- It can refuse wrongly: prose such as `isolation: high` inside a Workflow script is read as the option. The refusal
  quotes the text.

## Review record

F-06, F-07 and F-08 are `fixed` with their tests in `findings.yaml`. `review_findings.py issues` updated 3 Issues with 0
failures, and `check` is OK. The findings table in `review.md` was re-rendered, which the task did not ask for.
