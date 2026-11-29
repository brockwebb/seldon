# RESULT: SEL-070, launch-premise waits, lane slots, Desktop deletions and the guard's residual spellings hold what their rulings say

**Task:** `cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`
(`1b747ec7`). **Branch:** `worktree-streamed-discovering-castle`, base `2eb32d4`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`*SEL-070*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-002 F-01 to F-11, 11 Issues. Each is `fixed`, with `REMEDIATED_BY` this task, its tests as
`VERIFIED_BY`, and the ruling it changed as `CHANGES`. One link is missing: F-01's `CHANGES seldon:AD-038-R51`.
R51's only record is pending, so it cannot be named until the merge numbers it (recipe below).
**Decisions:**
- AD-038 ADDENDUM 20: amends R27, R40, R44 and R45; adds R51.
- AD-034 ADDENDUM 17: amends R26, R38 and R41.
- AD-037 ADDENDUM 08: amends R25.
- Nine pending register records. `seldon decision check` says `register: clean`.
- PL-018 has a dated interim note.

**Commits:**
- `1aec079`: Part A red tests. At that commit 24 of 30 failed; the 6 that passed are controls.
- `e538f7d`: Part A fixes.
- `9cf0e6e`: Part B red tests. Run in a shared clone at that commit, 35 of 45 failed; the 10 that passed are
  controls.
- `18e901e`: Part B fixes.
- `5a8b5ff`: the addenda, the register records, `seldon.yaml` and the PL-018 note.
- Last commit: this RESULT and the Issue-trace events.

Recall used: none. The hits were the rulings the task already names (AD-038-R40, R44, R48; AD-034-R26), the
DESK-001, SEL-062 and SEL-066 RESULTs, and AD-038-R16. I read the rulings' current text in their addenda and in
the register, because I was amending them, and not through the recall list. None of the hits changed my approach.

## Part A: the stations and the lane (F-02, F-03, F-05, F-06, F-07, F-10)

| Finding | Fix | Ruling | Tests (`tests/test_sel070_part_a.py::`) |
|---|---|---|---|
| F-03 | `stations.is_wait_premise` reads a recorded row as a wait only when its recorded outcome is `false`, meaning the check ran and failed. An `unrunnable` or `wait_expired` row stays held by c13 on its open Issue. `dispatch._open_premise_issue` files one Issue per episode: if the newest `premise_false` names the same premises and outcomes, has no launch after it, and its Issue is open, nothing new is filed. | R27 amended | `..._an_unrunnable_launch_premise_over_three_passes_files_one_issue` (3 Issues at the base, 1 now); `..._is_not_read_as_a_wait`; `..._c13_holds_..._on_its_open_issue` |
| F-02 | New `dispatch.stations.premise_wait_timeout_s`, default 604,800 s: Airflow's `BaseSensorOperator.timeout` default, which ADDENDUM 18 already cites as prior art. The clock starts at the later of the episode's first `premise_waiting` and the date the premise names (`premise_wait_expired`). An expired wait becomes a false premise, `wait_expired`, with its Issue, and c13 holds it from there. `run_check` marks a killed check `timed_out`, and a premise reads that as `unrunnable`, never as a wait. | R27 amended | `..._a_wait_past_its_timeout_becomes_a_false_premise_with_one_issue` (end to end, 1 s timeout); `..._expires_from_the_later_of_its_start_and_its_date`; `..._a_timed_out_check_is_unrunnable_not_a_wait`; `..._the_real_runner_marks_a_timeout`; `..._a_station_key_with_airflows_default` |
| F-05 | `plan_launches` checks a lane candidate only against held tasks outside the lane, so `slots` alone bounds lane tasks. Two lane branches can still meet at the rebase. The merge is serial and refuses writes outside `writes`. | R40 amended (lane tasks may run beside each other, up to `slots`) | `..._two_lane_slots_run_two_lane_tasks` (L1 and L2 launch, L3 waits `lane_slots`); control `..._one_lane_slot_still_runs_one_and_the_writes_still_hold_others` |
| F-06 | A `GateConfigError` in `maybe_run` is recorded once per episode as `gate_scheduled_error` with `refused: true`. It counts in the stuck streak under `gate_scheduled_refused` (`_standing_streak`), which rings once at its threshold. A run that starts clears the streak. `ScheduledBusy` stays stderr-only, as before. | R38 amended | `..._an_unowned_scheduled_checkout_is_recorded_once_and_rings_the_streak` |
| F-07 | `completion_gate.r41_held` holds a task only if a `dispatch_launched` is on record for it, and it is blocked now or was blocked after its newest launch. | R41 amended: it reads only blocks of a task the dispatcher launched | `..._r41_does_not_hold_a_task_a_person_blocked_that_was_never_launched`; control `..._r41_still_holds_a_launched_task_blocked_after_its_launch` |
| F-10 | `evidential_check(command, task_rel, patterns)` works two ways. If the project declares `dispatch.evidential_checks` (regexes, validated at load), only a matching check that can fail is evidence: the inverted default. If it declares none, a check is evidence unless it cannot fail: every simple command in it is constant (`true`, `:`, `echo`, `printf`, `exit 0`) or only reads the task's own RESULT (`test`, `[`, `ls`, `cat`, `stat`, `wc`, `head`, `tail`, `file`), or it ends `\|\| <constant>`. `seldon.yaml` declares seldon's patterns (`\bpytest\b`, `\bseldon\s+(?:gate\|verify)\b`). | R26 amended | 10 cannot-fail forms, 4 can-fail forms, the declared inversion, load validation, and `_gate_reading` counting only declared evidence |

**F-10, the decision the task asked for.** The default is inverted per project, not globally. Under R26, a project
with no `gate_command` blocks `ungated` every merge with no evidential check. So a global allowlist would block every
merge in such a project whose checks match no pattern; factory is one. seldon declares its patterns, so its own
merges now need a `pytest` or `seldon gate|verify` check, a gate record, or the merge gate.

## Part B: Desktop deletions, the guard and the merge's record (F-01, F-04, F-08, F-09, F-11)

| Finding | Fix | Ruling | Tests (`tests/test_sel070_part_b.py::`) |
|---|---|---|---|
| F-01 | `commit_governed` commits a tracked deletion only when a declared `desktop_commit.deletable` wildmatch pattern names it (`deletion_refusal`, refusal `deletion_refused`). It never deletes a path under the governed roots; a `deletable` pattern that `globs_may_overlap` says may reach one is refused at load. It also never deletes a gated design note or a `source_file` in the project's graph (`registered_source`); if the graph cannot be read, the deletion is refused. The pre-commit hook's `--diff-filter=ACM` is unchanged on purpose: it guards the operator's own commits too. | R51 new | refused deletions of a task file, a RESULT, an AD note and a handoff; no `deletable` declared; the declared move commits (and a non-matching path in the same directory refuses); 5 over-wide patterns refused at load; a registered source file refused (stubbed lookup, and the real graph query against Neo4j) |
| F-04 | `controls._command_reach` refuses two new spellings. The first is a recursive program (`find`, `rg`, `fd`, `ag`, `ack`, `tree`, `du`, `tar`, `zip`, `rsync`; or `grep`, `ls`, `cp`, `rm`, `chmod`, etc. with their recursive flag) whose operand, or working directory if it has none, is a guarded directory or a parent of one. The second is a glob word that can expand to one. The plants `recursive_parent`, `find_parent` and `glob` were added. `KNOWN_GAP_SPELLINGS` (a shell variable, an interpreter string) are tried and reported as `known_gap` in `try_limits`, the state file, `limits_tried` and `seldon dispatch controls` (`GAP`). The parser is marked `# KLUDGE:` naming PL-018, and PL-018 has a dated interim note. | R44 and R45 amended | 13 refused spellings; 7 neighbours let through; the controls (held: the 3 new plants; gaps: exactly the 2 known); the KLUDGE marker |
| F-08 | `completion_gate.merge_completion` refuses `by: merge` with no evidence (`blocked_ungated`). It records `completion_evidence` (the source) and, when the evidence names a record, `completion_gate` (the `gate_run` event, kept regate, pass record, or the round's gate). `completion_evidence` was added to `research.yaml`. | R41 amended | refused without evidence; 3 evidence shapes recorded |
| F-09 | `launch_andon_stops` reads a branch-store event only in `seldon dispatch stop`'s shape (station `operator`, actor equal to `by`), dated from the launch to the read. The branch read is marked `# KLUDGE:` with its teardown condition, and Issue `c903691a` tracks the teardown. | AD-037-R25 amended | an in-shape andon is read; 4 out-of-shape or out-of-window andons are not |
| F-11 | The tests the review listed are in both files: lane `slots: 2`, an unrunnable launch premise over three passes, and refused deletions of a task file and an AD note. | none | as above |

## Other tests changed

- `tests/test_sel058_hazbrief_filings.py::_block` (shared with `test_review001_fixes.py`) now appends the
  `dispatch_launched` that the round's block follows. Five R41 tests built a "round-blocked" task with no launch,
  which F-07's narrowing no longer holds.
- `tests/test_sel066_part_a_...::test_an_operators_move_is_one_governed_commit` now declares
  `deletable: ["for_operator/[0-9]*.md"]` (R51).
- `tests/test_sel065_seven_filings.py::test_an_andon_committed_on_the_branch_is_read_by_the_finish` dated its branch
  andon 2099, which now falls after the read. It uses the current time.

## Suite

The project's gate command (`pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv with `PYTHONPATH` set to this
worktree) ran on this branch at `5a8b5ff`, every code and ruling commit before this RESULT. Result: **4 failed,
4,012 passed, 8 skipped in 4,060 s**.
- `test_cypher_unlabelled_lint.py::test_no_seldon_query_binds_a_node_without_a_label` was a real defect.
  `registered_source` bound `(a)` with no label. Fixed in `ada784d` (`MATCH (a:Artifact)`, AD-029's addendum), and
  it passes.
- `test_mcp001_fresh_process.py` (2 tests: "No ResearchTasks found" from a fresh MCP process) and
  `test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`main_kept_moving` after 3 attempts,
  the load behaviour recorded since SEL-049) failed under this run's load. The run took 68 minutes against the 38 to
  41 minutes SEL-062 and SEL-063 measured. Rerun alone together with the lint test after `ada784d`: **16 passed**.
  The deletion tests also passed again after the label change (13 passed).

Before the full run, the related suites (31 files, 565 tests) ran at Part A's code. 5 R41 tests failed on the
fixture above and pass after its fix (24 passed). The Desktop-commit, controls and R41 files (232 tests) ran green at
Part B's code.

## Spend

- Part A's boundary: 277,904 tokens (planned share 0.5 of the 900k estimate, so 450k).
- Part B's boundary: 387,209 tokens cumulative against the 900k estimate. Wall time was 7,826 s, most of it the
  68-minute full suite.
- The final figure is the dispatcher's.

## Open, for the operator or a later task

1. **After the merge, in Claude Code or a shell in `/Users/brock/GitHub/seldon`**, add F-01's missing `CHANGES`
   link once R51 is numbered:
   `seldon issue update c9044a35-9da9-4233-9cff-0a5bf4c3d38d --changes seldon:AD-038-R51`
2. **PL-018** (an OS-enforced deny) still needs its sandboxed pilot dispatch, filed as its own task. The
   `known_gap` rows show on every controls run what it would close.
3. **Issue `c903691a`:** the teardown of `launch_andon_stops`' branch-store read.
4. **Consumers.** A project with no `deletable` declared now has every tracked deletion through `commit_governed`
   refused. factory's tick does not use that path for its moves (`coordinator_tick.py` `operator_moves_step`), so
   nothing on record breaks. A consumer that wants the move declares `desktop_commit.deletable`.
