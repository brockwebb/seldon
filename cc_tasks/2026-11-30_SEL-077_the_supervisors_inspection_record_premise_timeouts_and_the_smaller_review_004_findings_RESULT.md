# RESULT: SEL-077, the supervisor's inspection record, premise timeouts and the smaller REVIEW-004 findings

**Task:** `cc_tasks/2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings.md`
(`32c13a97`). **Branch:** `worktree-resilient-knitting-rose`, base `57bdd8e`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`2026-11-30_SEL-077_*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-004 F-04, F-05, F-06, F-07, F-08 and F-10, six Issues. Each is now disposition `fixed`, with
`REMEDIATED_BY` this task and its tests as `VERIFIED_BY` (the event store is committed with this RESULT):

| Finding | Issue |
|---|---|
| F-04 | `ec1e667f-6b37-4051-bcb1-6fca9de138bb` |
| F-05 | `6c44472c-1a61-4db2-a6b2-89716aa47831` |
| F-06 | `a5cfa3d1-dc6a-44c9-bd17-1f4725bce1d9` |
| F-07 | `209ff55d-a49b-4214-92d8-d76a17a98981` |
| F-08 | `ed6dc623-7755-4012-8f6f-083e32e319b1` |
| F-10 | `80044e57-b74e-4ec8-aef9-c6a51dc41d15` |

There is no `CHANGES` link, because no accepted ruling's text changes here. F-05 takes the task's first option
(reset only the keys the refusal names). AD-038-R27, as ADDENDUM 21 amended it, already says the count ends on "a
pass on which it gave a reading, a launch or the escalation itself". The escalation of a premise is the refusal that
names that premise, so the code now does what the ruling says; before, it ended every premise's count. F-06 takes the
task's second option for the consequences ("record why they differ") and its first for the outcome (one rule). The
reason is recorded where the code is: the `_project_premise_gate` docstring, quoted under Part A. AD-038-R42 says
nothing about timeouts.
**Decisions:** none.

Recall used: none

AD-037-R9, AD-038-R27 (through ADDENDUM 21) and the SEL-071, REVIEW-002
and REVIEW-003 RESULTs were read because the task cites them. They gave this task its context, and none changed the
approach. The SEL-066 RESULT and AD-028 were not relevant.

**Commits:**
- `304184d`: Part A's red tests. At that commit 5 of 9 failed. The 4 that passed are controls: an inspection that
  errored is still recorded; a launch, or a pass with every reading, still ends every streak; a refusal recorded
  without its `false` rows still ends every streak; another task's refusal ends nothing.
- `6e9d62c`: Part B's red tests. At that commit 9 of 14 failed. The 5 that passed are the parametrized
  no-warning controls for F-08.
- `98cb494`: Part A's fixes.
- `f2882eb`: Part B's fixes, the SEL-072 test changed to the new contract, and `pyflakes` in the dev extras.
- Last commit: this RESULT and the Issue-trace events.

## Part A: the supervisor and the premises (F-04, F-05, F-06)

| Finding | Fix | Tests (`tests/test_sel077_part_a.py::`) |
|---|---|---|
| F-04 | `recorded_inspector` returns a skipped result (`{"skipped": ...}`, another inspector held the stations lock) without recording it. The first call that ran is recorded. A call that raised and came back as `error` did run, so it is recorded with its error, as SEL-072 intended. | `..._a_skipped_first_call_records_no_inspection`; control `..._an_inspection_that_errored_still_ran_...` |
| F-05 | `premise_timeout_streaks` ends only the streaks of the premises a `premise_false` refusal names (its `false` rows, keyed by `premise_key`). A launch, or a pass with every reading, still ends every streak. A refusal recorded without `false` rows cannot say whose escalation it was, so it ends every streak, as before. Prior art: Kubernetes probes' `failureThreshold` counts each probe's consecutive failures on its own (the task's own line, and ADDENDUM 21's). | `..._a_refusal_ends_only_the_streaks_of_the_premises_it_names`; controls `..._a_launch_and_a_pass_with_every_reading_still_end_every_streak`, `..._a_refusal_that_names_no_premises_ends_every_streak`, `..._another_tasks_refusal_ends_nothing` |
| F-06 | A new `stations.check_outcome(r)` is the one rule that turns a check's run into a premise outcome, for both `review_premises` and `lane.review_project_premises`. The project path was not just "false at once" on a timeout. It read a check killed at its timeout as `false`, because `run_check` records that as `fail` with `timed_out`, so a check that gave no reading said the premise was false. It is now `unrunnable` with `timed_out: true`, and the refusal line says `timed out`. The episode identity is by statement, so the switch from `false` to `unrunnable` does not start a new episode. Why the consequences still differ is recorded in the `_project_premise_gate` docstring (below). | `..._check_outcome_reads_a_timeout_as_no_reading`; `..._a_project_premise_and_a_task_premise_read_one_run_alike`; `..._the_project_gate_says_why_its_timeout_is_not_counted` |

Why a project premise's timeout is not counted toward `premise_timeouts_before_unrunnable` (from the docstring). The
count exists because an unrunnable task premise files an Issue and c13 holds the task until a person resolves it, so
one slow pass under load needed a person (ADDENDUM 21). A project premise files no Issue and holds nothing. Whatever
its outcome, the pass launches nothing and the next pass runs the check again, which is already the wait ADDENDUM 21
gives a timed-out task premise. Its escalation is the stuck streak, which rings after `stuck_after_passes`
consecutive refused passes of one episode. That is the same consecutive-pass threshold, counted where this path
escalates. Counting timeouts there as well would only delay that alarm.

Part check: `-k "sel077 and part_a"` passed 9 of 9. `seldon dispatch part-complete --part A` recorded the boundary
with no stop: 285,336 tokens and 4,494.6 s wall at that point, against a planned share of 0.5 of 500k.

## Part B: timestamps, command words, paper sync (F-07, F-08, F-10)

| Finding | Fix | Tests (`tests/test_sel077_part_b.py::`) |
|---|---|---|
| F-07 | New `seldon/core/timestamps.py`, with `parse_ts`. It returns an aware UTC datetime from a string or datetime: a `Z` suffix and a naive value are read as UTC, and any other zone is converted. Otherwise it returns None. `dispatch` (which had two definitions, F811), `stations` (where a naive value stayed naive) and `interruption` (an identical copy) bind `_parse_ts` to it, so callers and the existing tests that name `D._parse_ts` / `S._parse_ts` are unchanged. `moving._parse_ts` raises with its artifact by design, and `handoff._parse_iso` also reads Neo4j temporals, so both are left alone; the module docstring says why. A test runs pyflakes' `RedefinedWhileUnused` (F811) over `seldon/`. `pyflakes>=3.2` joins the dev extras, the version installed here. | `..._no_module_redefines_a_name_it_never_used`; `..._parse_ts_returns_utc_or_none` (it includes the naive `now - written` subtraction); `..._dispatch_stations_and_interruption_share_the_parser` |
| F-08 | `hive.resolve_argv(words, base, where)` warns with `BareRelativeArgumentWarning` (a `UserWarning`) for an argument with a `/` that is not `./`, `../`, absolute, `~` or `{python}` and that names an existing file under `base`. The warning names the config key, the file, and the `./` spelling. It warns and does not rewrite: the word is still not joined. Guessing that a word is a path is exactly what SEL-071 removed, and the remedy is the consumer's. All four loaders pass their key: `dispatch.hive.<key>`, `dispatch.premises[i].check`, `registration.reference_class.command` and `desktop_commit.scan.command`. Python's default filter shows each warning once per process, which is once per dispatcher pass. | `..._the_hive_load_warns_...`; `..._project_premises_warn_...`; `..._the_reference_class_warns_...`; `..._the_secret_scan_warns_...`; controls `..._no_warning_for_words_that_are_not_bare_relative_files[dot-slash, absent, key-value, program-word, no-slash]` |
| F-10 | `sync_section` computes `refs_retired` for every status: registered, untracked, snapshot, unchanged and (as before) updated. The new `_section_retired` reads references the way the update does (subsection-level when the file has `##` subsections). `seldon paper sync` prints the retired-reference notes after each section's line, whatever its status. | `..._an_unchanged_section_reports_a_reference_retired_since_its_last_sync`; `..._paper_sync_prints_retired_references_for_registered_and_unchanged_sections` |

## Other tests changed

- `tests/test_sel072_part_b.py::test_part_b_parse_ts_is_defined_once_with_one_contract`: `stations` now defines no
  `_parse_ts` of its own. The test asserts that it binds `timestamps.parse_ts` and that the contract holds (it still
  checks `Z`, malformed, None and empty).

## Suite

The project's gate command (`pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv with `PYTHONPATH` set to this
worktree) ran on this branch at `f2882eb`, the last code commit. Result: **4,198 passed, 8 skipped in 3,643 s,
EXIT=0**. There were no failures and no reruns. During the run only the event store changed (the Issue updates),
and `seldon/` was not edited.

Part checks: `-k "sel077 and part_a"`: 9 passed. `-k "sel077 and part_b"`: 14 passed. The neighbouring files (the
SEL-071 and SEL-072 Parts, paper sync, desk001, andon, SEL-010R2's OODA gate and SEL-066 B) passed together:
233 passed.

## Spend

- Part A boundary: 285,336 tokens, against a planned share of 0.5 of the 500k estimate (250k).
- Part B boundary: 318,062 tokens cumulative and 8,511.8 s wall, most of it the 61-minute full suite, against the
  500k estimate. The final figure is the dispatcher's.

## Open, for the operator or a later task

1. **Consumers' bare relative arguments.** No consumer config was checked here (this task may not touch another
   repository). A consumer whose `seldon.yaml` has, for example, `{python} scripts/hive.py` now sees the warning on
   each pass that loads it. The fix is in that consumer: write `./scripts/hive.py`.
2. **Other unused-name findings.** `python -m pyflakes seldon` reports 42 lines, and none of them is F811 (for
   example, an unused `datetime` import in `seldon/commands/paper.py:782`). This task adds a test for F811 only, as it
   was asked to.
