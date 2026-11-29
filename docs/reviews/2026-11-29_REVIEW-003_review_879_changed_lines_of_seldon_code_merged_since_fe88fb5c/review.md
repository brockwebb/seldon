# REVIEW-003: seldon's code merged from fe88fb5c to 3b2d2be1, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c.md`. **Record:** `findings.yaml` beside this file. **Reviewer's report, verbatim:** `reviewer_part1.md`.

## What was covered

- `git merge-base --is-ancestor 3b2d2be1 main` held.
- `git diff --no-renames fe88fb5c 3b2d2be1` over the task's counted globs and exclusions: **879 changed lines in 11 files**, the task's own count. The files: `seldon.yaml`, `seldon/domain/research.yaml`, and `seldon/commands/{dispatch,dispatch_gate,dispatch_worktree}.py`, `seldon/core/{completion_gate,controls,desktop_commit,dispatch,reconcile,stations}.py`. The commits are SEL-068 (the parallel supervisor inspects its session), SEL-069 (AD-038-R50) and SEL-070 (REVIEW-002 F-01 to F-11).
- 879 is under the 3,000-line group limit, so one group: `/tmp/kv_delta_c/part1.diff` (1,441 lines with context).
- One fresh general-purpose subagent got the task's prompt: the scope paragraph (this worktree only, plus `~/GitHub/CLAUDE.md` and the diff; no suite; no subagents; `path:line` citations; no `cc_tasks/`, `handoffs/` or `docs/evidence/`; governing note `CLAUDE.md`), then factory's `review_prompt_change.md` with the diff path, then `review_prompt_generic.md` verbatim. It finished all eight lenses and the removed-guard table (163k tokens, 50 tool calls, 8 min 2 s) and returned 24 lens findings plus a lint reading.
- The worktree was at main `46a4727`, past `3b2d2be1` by SEL-071's merge, which also changed `seldon/core/desktop_commit.py`, `seldon/core/dispatch.py` and `seldon/domain/research.yaml`. Every location in the record is that snapshot's line, re-read there (and, in `dispatch_worktree.py` after line 745, after this task's own four-line fix).

## Verification

Each finding's live line was read. These were also run (`/tmp/kv_delta_c/probe.py`, `probe2.py`, with this branch's code):
- **F-01:** `evidential_check` with `seldon.yaml`'s declared patterns returns True for `true && pytest tests/`, `echo ok && seldon verify`, `grep -q pytest cc_tasks/x_RESULT.md` and `seldon gate plan`. `stations.check_argv('true && pytest tests/no_such_dir')` is `['true', '&&', 'pytest', 'tests/no_such_dir']`, and running it exits 0.
- **F-03, F-04:** `controls.refusal` with a guarded `<tmp>/parent/secrets` refuses `cat parent/secrets/f`, but not `cat parent/{secrets,x}/f`, `cd -P parent && cat secrets/f` or `sh -c 'cd parent && cat secrets/f'`.
- **F-06:** `desktop_quiet_s` returns `nan` for NaN, and 600 (the default) for `{desktop_quiet_seconds: 5}`.
- **F-05:** the red test `tests/test_review003_session_pgid.py` failed on this code with the lease still holding `'session_pgid': 987654` when the finish ran.

The 24 lens findings and the lint reading merged into 21:
- L1-1, L2-1, L4-1 and L7-2 became F-01 (one defect: the classifier, its free-text patterns, and the tests that check it only against itself);
- L3-1 and L7-1 became F-03;
- L2-2 and L8-1 became F-06;
- L1-3 and L6-1 became F-17;
- the lint's duplicate `_parse_ts` became F-21.

Declined from the lint reading without a row: the two "unused imports" at `seldon/commands/dispatch.py:2958` and `:2960` are imports for their side effect (registering commands), marked `# noqa: E402,F401` on their face. Shown wrong, so not a finding.

14 rows are CONFIRMED and 7 PLAUSIBLE (F-09, F-10, F-12, F-15, F-16, F-19, F-21: each rests on the reviewer's reading, which the read line did not contradict).

## Findings

| id | sev | verdict | location | class | disposition |
|---|---|---|---|---|---|
| F-01 | major | CONFIRMED | `seldon/commands/dispatch_worktree.py:1029` | other | queued SEL-072 |
| F-02 | major | CONFIRMED | `seldon/commands/dispatch.py:1936` | other | queued SEL-072 |
| F-03 | major | CONFIRMED | `seldon/core/controls.py:95` | other | queued SEL-073 |
| F-04 | minor | CONFIRMED | `seldon/core/controls.py:213` | other | queued SEL-073 |
| F-05 | minor | CONFIRMED | `seldon/commands/dispatch_worktree.py:741` | data_loss | **fixed** here |
| F-06 | minor | CONFIRMED | `seldon/core/reconcile.py:96` | other | queued SEL-073 |
| F-07 | minor | CONFIRMED | `seldon/core/reconcile.py:299` | other | queued SEL-073 |
| F-08 | minor | CONFIRMED | `seldon/commands/dispatch.py:421` | other | queued SEL-073 |
| F-09 | note | PLAUSIBLE | `seldon/commands/dispatch_worktree.py:1920` | other | queued SEL-072 |
| F-10 | minor | PLAUSIBLE | `seldon/core/controls.py:307` | other | queued SEL-073 |
| F-11 | minor | CONFIRMED | `seldon/commands/dispatch_worktree.py:1001` | other | queued SEL-072 |
| F-12 | note | PLAUSIBLE | `seldon/core/completion_gate.py:178` | other | queued SEL-072 |
| F-13 | minor | CONFIRMED | `tests/` | other | duplicate |
| F-14 | minor | CONFIRMED | `seldon/core/stations.py:1910` | other | queued SEL-072 |
| F-15 | minor | PLAUSIBLE | `seldon/core/completion_gate.py:182` | other | queued SEL-072 |
| F-16 | minor | PLAUSIBLE | `seldon/core/reconcile.py:484` | other | queued SEL-073 |
| F-17 | note | CONFIRMED | `README.md:113` | other | queued SEL-073 |
| F-18 | note | CONFIRMED | `seldon.yaml:468` | other | queued SEL-073 |
| F-19 | minor | PLAUSIBLE | `seldon/core/dispatch.py:686` | other | wont_fix |
| F-20 | minor | CONFIRMED | `seldon/core/stations.py:1597` | other | queued SEL-072 |
| F-21 | minor | PLAUSIBLE | `seldon/core/stations.py:1571` | other | queued SEL-072 |

Each row's summary, sources and evidence are in `findings.yaml`.

## Class: why one finding is fixed here and the rest are not

- **F-05 is `data_loss`.** After `_run` has waited for the session, its pid is free for reuse, yet the lease kept it as `session_pgid` through the finish and merge (up to a full gate). A pass that found the supervisor dead in that window `killpg`s whatever group now has that pid: another dispatched session (each runs in a group led by its own pid) or an operator's shell job, losing that process's in-flight work. Prior art: a bare pid names a process only until its parent reaps it, which is why Linux added pidfd (`pidfd_open(2)`, 2019). Fix: drop the field as soon as `_run` returns (`seldon/commands/dispatch_worktree.py:752-755`); before that line the pid is the live or unreaped child and cannot have been reused. Red, then green: `tests/test_review003_session_pgid.py::test_the_lease_stops_naming_the_session_group_once_the_session_has_exited`. The supervisor's own `pgid` keeps the narrower, pre-existing window of one pass after its death; it is not this diff's and is left.
- **F-01 and F-02 (merge evidence) are `other`**, as REVIEW-001 F-08 and REVIEW-002 F-10 were: code merging on weak evidence loses nothing (git keeps both trees), spends nothing and takes no authority; the operator still holds `--ungated` and the gate.
- **F-03, F-04, F-10 (the guard's spellings) are `other`**, as REVIEW-001 F-06 and REVIEW-002 F-04 were: AD-038-R44 claims only ordinary reach and names itself a denylist; the fix for the class is PL-018's OS-enforced deny, a new decision.
- **F-11 and F-12** concern a session stopping its own merge (self-denial only) and an in-process caller passing `by: merge` (only the dispatcher does, `dispatch_worktree.py:1920`): neither takes the operator's authority.
- **F-06 to F-08 and F-16** leave lines uncommitted or a task uncandidated, visibly at c7 or in the tree; nothing is deleted.

## Declined

- **F-13, `duplicate`.** Each untested case L4-2 lists is the test half of another finding: F-05's red test covers `session_pgid`; the rest are owed by SEL-072 and SEL-073, which require a red test per finding.
- **F-19, `wont_fix`.** Lane tasks meeting only at the rebase is AD-038-R40 as amended by ADDENDUM 20 (SEL-070, REVIEW-002 F-05), decided to stop `slots > 1` never acting. A conflict blocks the task with its branch kept. The reviewer's alternative (per-task `concurrency.paths` inside a lane) changes that ruling, which a review may not do.

## Follow-up tasks

- `cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md` (e4352732): F-01, F-02, F-09, F-11, F-12, F-14, F-15, F-20, F-21.
- `cc_tasks/2026-11-29_SEL-073_the_guard_reports_its_unreached_spellings_the_reconcile_block_is_validated_and_the_readme_says_what_ships.md` (73ad8c5b): F-03, F-04, F-06, F-07, F-08, F-10, F-16, F-17, F-18.
