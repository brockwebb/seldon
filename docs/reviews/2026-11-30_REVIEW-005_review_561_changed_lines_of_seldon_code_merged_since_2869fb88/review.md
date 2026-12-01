# REVIEW-005: seldon's code merged from 2869fb88 to 2cf974c1, reviewed by a session that did not write it

**Task:** `cc_tasks/2026-11-30_REVIEW-005_review_561_changed_lines_of_seldon_code_merged_since_2869fb88.md`. **Record:** `findings.yaml` beside this file. **Reviewer's report, verbatim:** `reviewer_part1.md`.

## What was covered

- `git merge-base --is-ancestor 2cf974c1 main` held.
- `git diff --no-renames 2869fb88 2cf974c1` over the task's counted globs and exclusions gave **561 changed lines in 18 files**, which matches the task's count. The files: `pyproject.toml`, `seldon.yaml`, `seldon/commands/{dispatch,dispatch_worktree,paper}.py`, `seldon/core/{controls,desktop_commit,dispatch,events,hive,interruption,kept_events,lane,reconcile,reference_class,stations,timestamps}.py` and `seldon/paper/sync.py`. The commits are SEL-073 (REVIEW-003's guard, reconcile and README findings), SEL-077 (REVIEW-004 F-04 to F-08 and F-10) and SEL-078 (the store lock, AD-034-R43).
- 561 is under the 3,000-line group limit, so there was one group: `/tmp/chg_r5a/change.diff`.
- One fresh general-purpose subagent got the task's prompt in order:
  - the scope paragraph: this worktree only, plus `~/GitHub/CLAUDE.md` and the diff; no suite; no subagents; `path:line` citations; no `cc_tasks/`, `handoffs/` or `docs/evidence/`; governing note `CLAUDE.md`;
  - factory's `review_prompt_change.md` with the diff path;
  - `review_prompt_generic.md`, verbatim.
- It completed all eight lenses and the removed-guard table, using 163k tokens and 50 tool calls in 7 min 11 s. It returned 22 lens findings and a pyflakes and line-length reading.
- This worktree branched from main `4308adc`, which is past `2cf974c1`. The counted files changed since then are `seldon/commands/{cc,dispatch,dispatch_worktree,go}.py`, `seldon/cli.py`, `seldon/core/{dispatch,qc,returns}.py` and `seldon/domain/research.yaml`. Every location in the record is a line in this snapshot and was re-read there.

## Verification

The guard findings were run, not only read. The probe `/tmp/chg_r5a/probe/p.py` calls `controls.refusal` with a temporary root `<tmp>/cc_tasks` as the one guarded path. It was run against this snapshot's `seldon` package and against `2869fb88`'s package (`git archive`).

| call | at 2869fb88 | at this snapshot |
|---|---|---|
| `Read file_path=<root>/$x.md` | refused | **passed** |
| `Edit file_path=<root>/$/../x.md` | refused | **passed** |
| `Read file_path=<root>/x.md` (control) | refused | refused |
| `pushd -n /tmp && cat cc_tasks/x.md` | refused | **passed** |
| `pushd /tmp && popd && cat cc_tasks/x.md` | refused | **passed** |
| `pushd /tmp && pushd +1 && cat cc_tasks/x.md` | refused | **passed** |
| `cd /tmp && cd - && cat cc_tasks/x.md` | passed | passed |
| `cat cc_tasks/x.md` (control) | refused | refused |

F-01 and F-02 are CONFIRMED as regressions that SEL-073 introduced. `cd -` was already missed before SEL-073, so it is listed in F-02 as a spelling that SEL-080's fix must cover. The reviewer's claim that `..` after a `$` reaches the file through the CLI (L3-1) was not run against the Claude Code CLI. The `$x.md` case needs no such normalisation, so it carries the finding without that claim.

Other findings, read against the live lines:

- **F-03** is CONFIRMED. `dispatch_worktree.py:1624` locks `S._store_rel(config)` (`dispatch.py:335`, which reads `event_store.path`). `events.py:52` returns `project_path / EVENTS_FILENAME`.
- **F-04** is PLAUSIBLE: `events.py:116` is a bare `flock(LOCK_EX)`. The deadlock half rests on a future step. `.githooks/{pre-commit,commit-msg,prepare-commit-msg}` run `seldon hooks ...`, and `seldon/commands/hooks.py` contains no `append_event` or `append_text`, so no hook in the window appends today.
- **F-07** is PLAUSIBLE. `register_committed_tasks` (`desktop_commit.py:537`) registers and does not commit, and `desktop_write` is the last class in `CLASSES`. A test was not run.
- **F-10, F-11, F-12, F-13** are declined with evidence in the record:
  - F-10 is a recorded ruling.
  - F-11 has no caller that reaches it.
  - F-12 and F-13 would each be a new decision, which this task may not make.

### Merged findings

The 22 lens findings and the lint reading merged into 13 rows:

| row | merged from | what it is |
|---|---|---|
| F-01 | L1-1, L3-1, L4-1 | file-tool `$` paths |
| F-02 | L2-1, L3-2, L4-2, L7-1 | pushd spellings and their root cause |
| F-03 | L1-2, L8-1 | store path |
| F-04 | L2-2, L4-3 | unbounded wait |
| F-09 | L4-4, lint | pyflakes and line length |

The other lens findings each became one row:

| row | lens finding |
|---|---|
| F-05 | L3-3 |
| F-06 | L5-1 |
| F-07 | L5-2 |
| F-08 | L6-1 |
| F-10 | L2-3 |
| F-11 | L2-4 |
| F-12 | L7-2 |
| F-13 | L7-3 |

### Verdicts and classes

- **CONFIRMED (8):** F-01, F-02, F-03, F-06, F-08, F-09, F-11, F-13.
- **PLAUSIBLE (5):** F-04, F-05, F-07, F-10, F-12.
- **Classes:** None of the findings is in a class this task may fix (data_loss, unbounded_spend, operator_authority).
  - F-01 and F-02 are the nearest case: a dispatched session reaches a path that the guard refused before. AD-038-R44 declares the guard a deny-list of spellings and not complete mediation, and its known gaps do not refuse a launch. REVIEW-003 classed the same kind of finding `other` (its F-03 and F-04, guard spellings passed), and this record does the same.
  - The two are the first rows of SEL-080, and the review's verdict is that they come first.
  - F-04 waits without limit, but it spends nothing: no call and no token is made while it waits.

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/core/controls.py:191` | SEL-073 made _expand return None for any value holding `$`, and refusal resolves a file tool's path argument through it, so `Read file_path=<root>/cc_tasks/$x.md` and `Edit file_path=<root>/cc_tasks/$/../x.md` are no longer refused (both were at 2869fb88; probe in review.md). A file tool does no shell expansion, so F-10's reason does not apply to it; no plant or known gap covers it, so limits_tried reports ok over it | queued: 2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through |
| F-02 | major | CONFIRMED | other | `seldon/core/controls.py:247` | simple_commands now follows pushd's operand (_CD_PROGRAMS) but not `pushd -n`, popd or `pushd +N`, so `pushd -n /tmp && cat cc_tasks/x.md`, `pushd /tmp && popd && cat cc_tasks/x.md` and `pushd /tmp && pushd +1 && cat cc_tasks/x.md` pass the guard; all three were refused at 2869fb88 (`cd -` passed before and after). None is planted or tested; the guard's parser cannot converge (PL-018 is the root-cause fix) | queued: 2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through |
| F-03 | minor | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1624` | the merge window locks project_dir / _store_rel(config) (event_store.path) while every appender locks events._events_path (seldon/core/events.py:52, the hardcoded EVENTS_FILENAME); they are one lock only while the key holds its default, and event_store.path is otherwise ignored by every writer and reader | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-04 | minor | PLAUSIBLE | other | `seldon/core/events.py:116` | _open_locked takes flock(LOCK_EX) with no deadline and no diagnostic, so every append waits silently through the merge window, and an appending process the window started would wait forever; the repository's commit hooks (.githooks/) append nothing today, and tests/test_sel078_store_lock.py's hook gives up at HOOK_TICKS, which hides the shape | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-05 | note | PLAUSIBLE | other | `seldon/core/events.py:129` | a long-lived process started before SEL-078 (an MCP server, Desktop's) appends without the store lock until it restarts, so AD-034-R43's every append takes this lock holds only after a restart, and nothing tells the operator | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-06 | minor | CONFIRMED | other | `seldon/core/reconcile.py:540` | _register_committed registers a Desktop task file as actor desktop under the dispatcher's session id, so the record says Desktop registered what the reconciler registered on its behalf | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-07 | minor | PLAUSIBLE | other | `seldon/core/reconcile.py:66` | desktop_write is the last reconcile class, and the registration it now makes appends to the store after event_store was committed in the same pass (register_committed_tasks commits nothing), so c7 names the store written after this pass reconciled and refuses; each Desktop task file costs one refused pass | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-08 | minor | CONFIRMED | other | `README.md:23` | the README's list of the dev extras omits pyflakes, which pyproject.toml:33 added for SEL-077's F811 test | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-09 | note | CONFIRMED | other | `pyproject.toml:33` | the suite's only lint is pyflakes F811; pyflakes reports unused imports at seldon/commands/paper.py:782, and SEL-077 added lines past 120 columns (seldon/core/lane.py:182, seldon/core/reference_class.py:66) | queued: 2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task |
| F-10 | note | PLAUSIBLE | other | `seldon/core/stations.py:1724` | a premise_false refusal now ends only the counts of the premises it names, so premise B's timeout count survives a hold on premise A's Issue, and B's first slow pass after the hold may reach the limit | wont_fix: the behaviour is SEL-077's ruling on REVIEW-004 F-05, stated in premise_timeout_streaks' docstring (seldon/core/stations.py:1703-1714) with its prior art: each Kubernetes probe's failureThreshold counts that probe's consecutive failures, across any interval between them. A count spanning a hold is that rule, not a defect. |
| F-11 | note | CONFIRMED | other | `seldon/core/reconcile.py:541` | _register_committed's broad except reports every base file in the call unregistered, so a multi-file call that registered one file before raising would misreport it | wont_fix: its one caller, _commit_desktop_write (seldon/core/reconcile.py:526), commits one Desktop write per call and passes the paths of that one commit (out.paths), so the case the finding describes has no caller; the reviewer calls it latent. Recorded here; a caller that passes several files is the change that must fix it. |
| F-12 | minor | PLAUSIBLE | other | `seldon/core/events.py:86` | the store lock is the third mechanism around one race (R19's journals committed first, R20's named ff_refused files, R43's flock); the root cause is an append-only log that is a git-tracked working-tree file shared by unsynchronised writers and by git's checkout; per-writer segments or a single-writer daemon would remove it | wont_fix: AD-034-R43 (docs/design/AD-034_ADDENDUM_19_no_append_lands_in_the_store_between_the_rounds_journal_commit_and_its_fast_forward.md, register 00457) is the accepted decision on this race, made on POSIX advisory locking as prior art; replacing the store's design is a new decision, which a review task may not make (its Governing line). SEL-081's What-not names this. |
| F-13 | minor | CONFIRMED | other | `seldon/core/reconcile.py:72` | unknown-key refusal is hand-coded per seldon.yaml block (reconcile's CONFIG_KEYS, stations' load_stations_config), so a block that no review has reached still ignores a misspelt key; one schema validated at load would cover every block | wont_fix: validating all of seldon.yaml against one schema is a configuration design change across every block, a new decision this review task may not make (its Governing line, no new decision), and no finding here shows a block that ignores a key today; recorded in this review for whoever proposes that decision. |
<!-- findings-table:end -->

`findings.yaml` holds each row's full summary, sources, and either its follow-up task or the evidence for declining it.

## Follow-up tasks (two, the limit)

- `cc_tasks/2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through.md` (SEL-080, task 08adff65) covers F-01 and F-02. It resolves a file tool's path literally, makes the directory unknown after a stack builtin the parser cannot follow, and plants the spellings.
- `cc_tasks/2026-12-01_sel_081_the_store_lock_is_one_lock_with_a_bounded_wait_a_desktop_task.md` (SEL-081, task 7ddfd29e) covers F-03 to F-09:
  - one store path for the lock and the writers;
  - a bounded lock wait that names the holder;
  - the restart notice;
  - the reconciler's own actor;
  - the store committed again after a Desktop registration;
  - the README;
  - the pyflakes gate.
