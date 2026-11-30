# RESULT: SEL-073, the guard reports its unreached spellings, the reconcile block is validated, and the README says what ships

**Task:** `cc_tasks/2026-11-29_SEL-073_the_guard_reports_its_unreached_spellings_the_reconcile_block_is_validated_and_the_readme_says_what_ships.md`
(`73ad8c5b`). **Branch:** `worktree-bright-prancing-quokka`, base `b482b77`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`*SEL-073*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-003 F-03, F-04, F-06, F-07, F-08, F-10, F-16, F-17 and F-18, nine Issues. Each is now
`disposition: fixed`, with `REMEDIATED_BY 73ad8c5b` and its tests as `VERIFIED_BY`. None has a `CHANGES` link,
because no ruling changed (see "Rulings" below).

**Commits:**
- `cfafe16`: Part A red tests. 18 of 27 failed at the base. The 9 that passed are controls (the review's own
  spellings still pass the guard, the cd forms that must not refuse, `$HOME` still read).
- `a813339`: Part A fixes.
- `44f5347`: Part B red tests. 14 of 21 failed at the base. The 7 that passed are controls (`-inf` was already
  refused as negative, finite values still read, a full pass still fails loud, c7 rows unchanged for a valid block,
  an unknown key that the base ignored).
- `ce35fbc`: Part B fixes, README, `seldon.yaml`.
- Last commit: this RESULT and the Issue-trace events.

Red counts came from `git archive HEAD` of the commit before each fix, with the new test file copied in
(`/tmp/sel073/red.sh`).

Recall used: none. The hits were AD-038-R44 and R50 (which the task already names; I read their current text in
ADDENDUM 17, 19 and 20), the SEL-065 RESULT (the `load_stations_config` precedent, which the task also names) and
the SEL-054 RESULT. None changed my approach.

## Part A: the guard (F-03, F-04, F-10)

All in `seldon/core/controls.py`. Tests in `tests/test_sel073_part_a.py::`.

| Finding | Fix | Tests |
|---|---|---|
| F-03 | `KNOWN_GAP_SPELLINGS` gains `brace_expansion`, `ansi_c_quote`, `nested_shell` and `command_substitution`, each planted by `planted_requests`. No parser spelling was added (the task's limit; PL-018 is the fix). Each plant spells the guarded name apart so that no word and no raw text holds the path. | `..._the_four_reported_spellings_are_known_gaps`. `..._each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell` runs each plant in `bash` and proves it reads the file, so a gap is a real reach, not an assumed one. `..._the_controls_report_every_known_gap_and_still_say_ok`. `..._the_reviews_own_spellings_are_not_refused_and_so_must_be_reported` is the control |
| F-04 | `simple_commands` treats `pushd` as `cd` (`_CD_PROGRAMS`). It skips the options before the target (`-P`, `-L`, and `+N`/`-N` for pushd), and after `--` the next word is the target. New plants: `cd_option`, `cd_end_of_options`, `pushd`. | `..._cd_options_and_pushd_are_followed_to_the_guarded_directory` (7 forms); control `..._cd_options_do_not_refuse_what_does_not_reach_the_guarded_directory`; `..._each_cd_form_is_a_planted_control_the_guard_refuses` |
| F-10 | New `_expand`. It expands `~` and R44's own `$HOME` / `${HOME}` spellings to the home directory, and returns None for any other word holding `$`. That word is unresolvable, which is the `shell_variable` known gap. `_resolve` and the glob reach in `_command_reach` both use it, so nothing calls `os.path.expandvars` any more. | `..._a_variable_is_not_resolved_with_the_hooks_environment` (the false refusal); `..._a_glob_word_holding_a_variable_is_not_expanded_with_the_hooks_environment`; control `..._the_home_spellings_r44_names_are_still_read` (5 forms, `"$HOME"` included) |

The fingerprint covers `controls.py` (`ENFORCING_MODULES`), so the next pass re-runs the controls with the new
plants before it launches.

## Part B: the reconcile block and the docs (F-06, F-07, F-08, F-16, F-17, F-18)

Tests in `tests/test_sel073_part_b.py::`.

| Finding | Fix | Tests |
|---|---|---|
| F-06 | `reconcile.desktop_quiet_s` refuses a non-finite value (`math.isfinite`). It also refuses any key outside `CONFIG_KEYS` (`desktop_quiet_s`), naming the unknown key and the known ones, as `load_stations_config` does. Only seldon declares a `reconcile:` block; I read every sibling's `seldon.yaml`, and none would now refuse. | `..._a_non_finite_quiet_period_is_refused` (nan, inf, -inf); `..._a_nan_written_in_yaml_is_refused` (`.nan`, `.inf`); `..._an_unknown_reconcile_key_is_refused_not_read_as_the_default`; control `..._a_finite_quiet_period_is_still_read` |
| F-07 | `classify` takes `classes` (default all), and `reconcile` passes its own `classes`. The quiet period is read only when `desktop_write` is among them. A Desktop write met when that class was not asked about goes to `unreconciled` (which `reconcile` drops for a partial class set anyway). | `..._a_malformed_block_does_not_stop_the_event_store_commit` (bad value, unknown key); `..._the_merge_rounds_record_commits_the_store_under_a_malformed_block` (through `dispatch._record_own_lines`); `..._a_desktop_write_is_not_classified_when_desktop_write_is_not_asked`; control `..._a_full_pass_still_refuses_a_malformed_block` |
| F-08 | `dispatch._unreconciled` catches `ReconcileConfigError` before `RuntimeError`, and names every dirty path from `dirty_entries` with `not reconciled: <the error>`. A git failure still returns [], because c7's own read reports `tree_unreadable`. | `..._c7_names_every_dirty_path_and_the_configuration_error`; control `..._c7_rows_are_unchanged_for_a_valid_block` |
| F-16 | The task allowed two fixes; this is "register it under the same lease". `_commit_desktop_write` calls the new `_register_committed` after a commit that landed. That calls `desktop_commit.register_committed_tasks`, the step AD-038-R20 already runs for the CLI and the MCP tool, with actor `desktop`. The commit record carries `registered` and `unregistered`. `dispatch._reconcile` prints `desktop_write_registered:`, or `desktop_write_unregistered: <path> is committed and NOT registered: <refusal>`. A registration that raises after the commit (the Neo4j driver connects lazily, and `register_committed_tasks` catches only an open failure) becomes one `unregistered` row per base task file. It is never an exception that hides the commit. | `..._a_task_file_the_reconciler_commits_is_registered_under_the_lease` (Neo4j: the file is in the graph); `..._a_refused_registration_is_printed_by_the_pass` (a headerless file through `_reconcile`); `..._a_graph_that_fails_a_query_is_an_unregistered_row_not_a_crash` |
| F-17 | README's Current State is rewritten from what ships: the event store and the required Neo4j, the CLI and `seldon-mcp`, the commit gate, the standing dispatcher (parallel dispatch is built, and every project holds `max_parallel: 1` under AD-037-R9), and the consumers. It also says what is not built (graph-generated task files, cross-project queries), and keeps the old phases as history. | `..._the_readme_does_not_call_shipped_work_future`; `..._every_command_the_readme_names_ships`, which checks each `` `seldon <cmd>` `` in the section against the CLI's command group |
| F-18 | A commented `deletable:` example (factory's `for_operator/[0-9]*.md`) sits inside `desktop_commit:` in `seldon.yaml`, between `example-begin` and `example-end` markers. It says why seldon itself declares none: all its roots are governed, so any pattern would refuse at load. | `..._seldon_yaml_carries_a_deletable_example_that_loads`, which loads the uncommented example through `desktop_commit.settings` |

## Rulings

No ruling changed, so there is no addendum and no register record.
- F-03, F-04 and F-10 do what AD-038-R44 and R45, as amended by ADDENDUM 17 and 20, already say: the guard is a
  denylist that claims ordinary reach, and its controls report the known gaps.
- F-06, F-07 and F-08 make R50's reconciler fail loud and stay narrow, as R50 and the constitution's section 4
  require.
- F-16 applies R20 (a committed base task file is registered) to R50's commits. R50's statement ("through
  `commit_governed` with its refusals unchanged") is still true: the commit and its refusals are untouched, and
  registration runs after the commit, as R20's own step.
- If the operator reads F-16 as a change to R50, the record to add is an erratum line under R50 in AD-038 ADDENDUM
  19 naming `_register_committed`.

## Suite

The project's gate command ran on this branch at `ce35fbc` (`pytest tests/ -q -p no:cacheprovider -n 6`, under
dotenv, with `PYTHONPATH` set to this worktree). That commit holds every code change before this RESULT.

Result: **4,169 passed, 8 skipped, 2 failed in 3,691 s** (61 min, `EXIT=1`).

The two failures were both in `tests/test_mcp001_fresh_process.py`:
- `test_a_read_tool_answers_from_a_checkout_whose_head_moved_after_the_server_started`
- `test_no_tool_result_carries_server_stale_after_a_merge`

Each read "No ResearchTasks found" where it expected the moved head's answer. This is the flake recorded under load
in SEL-070's run (its RESULT and session notes). Neither test reaches `controls.py`, `reconcile.py` or the code this
task changed in `dispatch.py`. Re-run alone on this branch after the suite, the file passed: **7 passed in 25 s**.
The host's load average was about 25 at the end of the run.

Before the full run, the neighbouring suites ran on each Part's code:
- After Part A: `test_sel073_part_a`, `test_sel054_identity_and_controls`, `test_sel062_part_a`,
  `test_sel070_part_b` and `test_sel065_seven_filings`. 148 passed.
- After Part B: `test_sel073_part_b`, `test_desk001_desktop_commit`, `test_friction001_reconcile`, `test_sel023_*`,
  `test_sel038_*`, `test_sel066_part_a_*`, `test_sel066_part_b_*`, `test_sel069_*` and `test_sel070_part_b`. 214
  passed.

## Spend

- Part A's boundary: 140,967 tokens, against a planned 250k (0.5 of the 500k estimate).
- Part B's boundary: 186,434 tokens cumulative, against the 500k estimate.
- The final figure is the dispatcher's.

## Open, for the operator or a later task

1. PL-018 (an OS-enforced read deny) is still the fix for the guard's class. `limits_tried` now reports six known
   gaps instead of two.
2. The F-16 registration runs only for files the reconciler commits. A Desktop task file committed some other way
   and left unregistered is still reported by nothing. REVIEW-003 did not report that case, and this task does not
   cover it.
