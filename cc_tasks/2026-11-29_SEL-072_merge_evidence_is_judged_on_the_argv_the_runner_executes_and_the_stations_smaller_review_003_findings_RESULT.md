# RESULT: SEL-072, merge evidence is judged on the argv the runner executes, and the stations' smaller REVIEW-003 findings

**Task:** `cc_tasks/2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings.md`
(`e4352732`). **Branch:** `worktree-snappy-swinging-bonbon`, base `68b3a9d`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`*SEL-072*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-003 F-01, F-02, F-09, F-11, F-12, F-14, F-15, F-20 and F-21, nine Issues. Each is now
`disposition: fixed`, with `REMEDIATED_BY` this task (from its filing), its tests as `VERIFIED_BY`, and the ruling
it changed as `CHANGES` (F-14 and F-21 change no ruling). The KLUDGE teardown Issue `c903691a` is `resolved`.
`seldon issue orphans` lists these nine only as "fix task not completed (in_progress)", which the completion clears.
**Decisions:**
- AD-034 ADDENDUM 18: amends R26 and R41.
- AD-037 ADDENDUM 09: amends R25; reads R9 without amending it.
- AD-038 ADDENDUM 21: amends R27.
- Four pending register records. `seldon decision check`: `register: clean`.

**Commits:**
- `3a4ba11`: Part A red tests. 29 of 57 failed; the 28 that passed are controls.
- `bbb2d18`: Part A fixes, and four SEL-070 tests moved into `sh -c`.
- `27b0192`: Part B red tests. All 24 failed.
- `6fc3fc0`: Part B fixes.
- `076cf2e`: the addenda and the register records.
- Last commit: this RESULT and the Issue-trace events.

Recall used: none. The hits were the rulings the task already names (AD-034-R26, R41, AD-037-R9, AD-038-R40), the
SEL-054 RESULT, AD-038-R16, AD-034-R39 and AD-021. I read the rulings' current text through `seldon decision show`
because I was amending them, not through the recall list. None of the hits changed my approach.

## Part A: what counts as merge evidence (F-01, F-02)

| Finding | Fix | Ruling | Tests (`tests/test_sel072_part_a.py::`) |
|---|---|---|---|
| F-01 | New `dispatch_worktree.executed_command`: the argv `stations.check_argv` executes, with `env [opts] [NAME=V]`, `<python> -m <module>` and `python -m dotenv [opts] run [--]` read through. `evidential_check` classifies that argv, with no shell model. `true && pytest` runs `true` (constant), and `pytest \|\| true` runs pytest with two file arguments, so it fails and can fail. Only `sh -c <string>` (and `bash -o pipefail -c`) is parsed as a shell list. Of those, an `&&` chain is evidence when one of its commands is; any other operator makes it non-evidence, conservatively. Declared patterns are matched with `re.match` at the start of the executed command, not by `re.search` over the text. `grep`, `egrep`, `fgrep` and `rg` reading only the task's own RESULT past their pattern are vacuous. `seldon.yaml`'s patterns are now `pytest\b` and `seldon (?:gate run\|verify)\b`, so `seldon gate plan` and `seldon gate main` are excluded. A command that does not parse is not evidence (the runner records it `unrunnable`). | R26 amended | `..._a_check_classified_evidence_does_not_pass_on_a_red_tree`: 15 commands × {undeclared, seldon's patterns}, each run through `stations.run_check` on a tree whose test fails. `..._the_reported_vacuous_checks_pass_on_a_red_tree_and_are_no_evidence`: the negative half. `..._declared_patterns_match_the_executed_program_and_subcommand`: 14 forms, including this task's own acceptance line. `..._the_executed_command_is_what_check_argv_runs` |
| F-02 | `_gate_reading` counts a check only if its `outcome` is `pass` and it is evidential. | R26 amended | `..._an_unrunnable_check_is_not_counted_as_evidence`; control `..._a_passing_evidential_check_still_counts` |

## Part B: the stations and the completion record (F-09, F-11, F-12, F-14, F-15, F-20, F-21)

| Finding | Fix | Ruling | Tests (`tests/test_sel072_part_b.py::`) |
|---|---|---|---|
| F-12, F-15 | `completion_gate.EVIDENCE_SOURCES` lists `gate_evidence`'s six sources. For each it gives the kind of record named and where its id is: `gate_run`, `merge_gate` and `regate` give a `gate_run` event; `kept_regate` gives a `regate_id`; `gate_record` gives the ledger's `coverage.recorded` commit; `stop_gate` gives a `stop_gate` event. `evidence_refusal` refuses an unknown source, or one that names no record. `merge_completion` then records `completion_evidence`, `completion_gate` and the new `completion_gate_kind` (`research.yaml`). `_gate_reading` returns the `stop_gate` event's id, and `gate_evidence` carries it. | R41 amended | `..._records_its_evidence_id_and_kind` (6 sources); `..._outside_the_vocabulary_or_naming_nothing_is_refused` (5); `..._the_stop_gate_reading_and_its_evidence_name_the_stop_gate_event`; `..._the_research_domain_declares_the_kind_property` |
| F-09 | The merge round asks `evidence_refusal` after the R39 closure check and before the lease, rebase and fast-forward. Evidence it refuses counts as none, so the round runs the project's gate, or blocks `ungated` when there is no gate command (the refusal is named in `why`). A green merge gate that names no `gate_run` is blocked before main moves. | R41 amended | `..._evidence_the_completion_would_refuse_never_reaches_main`. The stop-gate evidence has no event id and there is no gate command. At the base the branch merged; now it is `merge_blocked`/`ungated` and nothing reaches main |
| F-11 | The KLUDGE's teardown condition held on its date. No launch predating SEL-065's merge (`95ba802`) was unfinished in seldon, factory, squiddy, hazbrief-mcp, aacps-ai-policy or ai-readiness-kg (each store's `dispatch_launched` without a `dispatch_finished`). `launch_andon_stops(project_dir, task_id, child_session_id)` now reads the primary's store only. | AD-037-R25 amended | `..._an_andon_only_on_the_branch_is_not_read`; control `..._an_andon_in_the_primarys_store_is_still_read`; `..._the_kludge_is_gone` |
| F-14 | The task offered two fixes; this is the second, "say in `dispatch status`". `stations_live()['worktree']` keeps reading the code path, which is what R9's first precondition names. The supervisor's inspector is wrapped by `dispatch_worktree.recorded_inspector`, which writes `supervisor_inspected` (task, child session, the inspection's error if any) once per launch, after the first inspection. `parallel_hold` (`seldon dispatch status`, `parallel`) shows the newest such record, or "no supervisor inspection on record (the worktree station is live by its code path only)". | none (R9 read, not amended) | `..._the_supervisors_inspector_records_its_first_inspection_once`; `..._dispatch_status_says_whether_a_supervisor_inspection_is_on_record` |
| F-20 | New `dispatch.stations.premise_timeouts_before_unrunnable`, default 3, which is Kubernetes' probe `failureThreshold` default. It is written out in `seldon.yaml`. In `dispatch._premise_timeouts`, each pass's timed-out premises are recorded as `premise_timed_out` with consecutive counts. Below the threshold such a premise is a wait (`premise_waiting`, no Issue); at the threshold it is `unrunnable` with its Issue. The count ends at a pass where the check gave a reading (one record, empty `counts`), at a launch, or at the escalation. `review_premises` still reads a single timeout as `unrunnable`, because it has no history. | R27 amended | `..._a_premise_that_times_out_waits_twice_and_is_unrunnable_on_the_third` (end to end, three `once` passes, 0.3 s timeout); `..._a_timeout_streak_is_consecutive_and_ends_at_a_launch`; `..._the_timeout_threshold_is_a_station_key_with_kubernetes_default` |
| F-21 | `stations._parse_ts` is defined once and returns None for an empty or malformed value. Callers that subtract handle None: `tokens_at` returns None for a bad launch time and skips bad lines; `floor_by_week` skips the event; `asleep_seconds` returns None; `wall_fields` records `wall_seconds`/`asleep_s` None (every consumer already reads them with `or`); the reap treats an unparseable hard stop as due. | none | `..._parse_ts_is_defined_once_with_one_contract`; `..._callers_that_subtract_a_timestamp_handle_a_bad_one` |

## Other tests changed

- `tests/test_sel070_part_a.py`:
  - Two cannot-fail forms (`test -f <own RESULT> && true`, `python -m pytest tests/ || true`) and the declared
    `|| true` case are now written inside `sh -c`. Unwrapped, they run with no shell: the first always fails and the
    second fails, as `test_sel072_part_a.py` shows by running them.
  - The `_gate_reading` test's checks carry `outcome: pass`.
- `tests/test_sel070_part_b.py`:
  - The stop-gate completion case names its `stop_gate` event.
  - The in-shape branch andon is now asserted not read.
  - Call sites use the new `launch_andon_stops` signature.
- `tests/test_sel065_seven_filings.py`: the branch-andon test became "an andon in the primary's store is read".
- `tests/test_sel062_part_c.py`: the `by: merge` walk's `regate` evidence names its `gate_run`.

## Suite

The project's gate command (`pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv with `PYTHONPATH` set to this
worktree) ran on this branch at `076cf2e`, which is every code and ruling commit before this RESULT. Result:
**4,123 passed, 8 skipped, 0 failed in 3,914 s** (65 min, `EXIT=0`). The host's load average was 26 to 55
throughout, because squiddy's and hazbrief's gates were running beside it.

Before the full run, the related suites ran on each Part's code:
- After Part A: 7 files, 127 tests. 126 passed; `test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`
  failed (`main_kept_moving`), the intermittent recorded since SEL-049.
- After Part B: 19 files, 351 tests. 350 passed; the 1 failure was the `test_sel062_part_c` fixture listed above. After
  fixing it, 117 passed in the four files that changed.

## Spend

- Part A's boundary: 189,570 tokens (planned share 0.6 of the 700k estimate, so 420k).
- Part B's boundary: 299,399 tokens cumulative against the 700k estimate. Wall time was 6,339 s, most of it the
  65-minute full suite.
- The final figure is the dispatcher's.

## Open, for the operator or a later task

1. None of the four amended rulings is new, so every `CHANGES` link is in place now. No post-merge recipe is needed.
2. A kept branch whose finish was recorded before this merge has a Stop-gate reading that names no event. Its regate
   or merge now runs the project's gate rather than merging on that reading. This is the fail-safe direction, and it
   costs one gate run per such branch.
3. Under the new `dispatch.evidential_checks` matching, any consumer that declares patterns must anchor them at the
   program. Today only seldon declares any.
