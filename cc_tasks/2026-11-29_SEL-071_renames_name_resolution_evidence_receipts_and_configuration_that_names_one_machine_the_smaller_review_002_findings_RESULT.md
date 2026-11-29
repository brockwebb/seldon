# RESULT: SEL-071, renames, name resolution, evidence receipts and configuration that names one machine, the smaller REVIEW-002 findings

**Task:** `cc_tasks/2026-11-29_SEL-071_renames_name_resolution_evidence_receipts_and_configuration_that_names_one_machine_the_smaller_review_002_findings.md`
(`5e3e07ec`). **Branch:** `worktree-twinkling-swimming-comet`, base `6dc2796`. Not merged or completed here: the
dispatcher merges on green and completes.
**Addenda:** none exist (`*SEL-071*ADDENDUM*.md` matched nothing).
**Findings:** REVIEW-002 F-12 to F-21, 10 Issues. Each is now `fixed`, with `REMEDIATED_BY` this task and its tests
as `VERIFIED_BY` (event store committed with this RESULT). No `CHANGES` link: no accepted ruling states the behaviour
changed here (searched `docs/decisions/register` for `{python}`, `resolve_command`, `kit_relative`,
`verified_evidence` and `include_superseded`: no record). These are implementation fixes, not ruling changes.
**Decisions:** none. **Recall used:** none. The hits (SEL-067 ADDENDUM 01, AD-037-R24, SEL-063's RESULT, AD-020) did
not change the approach. One note from reading them: the task's `**Governing:**` cites "SEL-067's retired-state
resolution (AD-037-R24/R25)", but AD-037-R24 is the Part-heading rule. SEL-067's retired-state resolution has no
register record; its code is `graph.RETIRED_STATES` and `find_any_artifact_by_name`.

**Commits:**
- `c578dde`: Part A red tests. At that commit 14 of 15 failed; the passing one, the glob-word carry, is a control.
- `ec1fb7f`: Part A fixes.
- `8b5302a`: Part B red tests. At that commit 8 of 10 failed. Two passed. One is a control (a premise with no base
  is kept as written). The other is `..._seldons_premise_resolves_to_this_interpreter...`, which held at the base on
  this machine only because the old hardcoded `/opt/anaconda3/bin/python` and `/Users/brock/GitHub/factory` happen
  to equal this machine's `sys.executable` and the primary's sibling.
- `934b97a`: Part B fixes.
- Last commit: this RESULT and the Issue-trace events.

## Part A: correctness (F-12 to F-16)

| Finding | Fix | Tests (`tests/test_sel071_part_a.py::`) |
|---|---|---|
| F-12 | `ooda.rereferenced` replaces the old stem through `_own_stem_re`. The stem must not follow a stem character. It must be followed either by an own companion's suffix (`_RESULT`, `_ADDENDUM`, `_SUBRESULT`, ending there) or by a character that cannot continue a stem. `<stem>_more_RESULT.md`, `<stem>-2.md` and `<stem>_RESULTS_table.md` are left alone. Prior art: Fowler's Rename, which the docstring already cited. | `..._rereferenced_leaves_a_sibling_whose_stem_starts_with_this_one`; control `..._still_carries_the_glob_and_the_bare_stem` |
| F-13 | New `hive.resolve_argv(words, base)`, which `resolve_command` now wraps. Only the program word with a `/` (`execvp`'s rule) and `./` / `../` arguments are joined to the base. A URL, `key=a/b` or `seldon/sessions` stays as written. The join is lexical (`normpath`), not `resolve()`, so a venv interpreter's symlink is kept (DESK-003). | `..._resolve_command_leaves_words_that_are_not_paths`; `..._resolves_a_path_shaped_program_word`; `..._resolve_argv_keeps_a_venv_interpreter_symlink` |
| F-14 | New `graph.resolve_any_artifact_by_name` returns the live artifact first, else a retired one, and `graph.retired_state` names the state. A live replacement and its superseded twin stay unambiguous, which is what SEL-067 wanted. Paper sync links the retired artifact as before SEL-067 and lists it in the new `SyncResult.refs_retired`, which `seldon paper sync` prints. `seldon paper impact` and `seldon issue create --affects` say `Note: ... is superseded`. | `..._resolution_falls_back_to_a_retired_artifact_and_prefers_a_live_one`; `..._paper_sync_links_a_retired_result...`; `..._paper_sync_updated_section_reports...`; `..._paper_impact_...`; `..._issue_affects_...` |
| F-15 | `result.evidence_receipt` resolves the path and requires it inside the project; an absolute or `../` path outside it is refused and nothing is written. It stores the normalized relative path and `verified_evidence_sha256`. A new `seldon verify` check, "Evidence receipts" (`check_evidence_receipts`), fails on an edited or deleted evidence file and warns on a receipt recorded before SEL-071 (no hash). Both properties are declared on Result in `research.yaml`. Prior art: content addressing (git blob ids, Subresource Integrity). | `..._refuses_evidence_outside_the_project[absolute,parent]`; `..._records_the_evidences_sha256`; `..._verify_flags_an_evidence_file_edited_or_deleted_since` |
| F-16 | `events._copy` copies each cached event at every depth (`_json_copy`: dicts and lists recursively). Parsed events hold only JSON values, so this is a deepcopy without the memo cost. | `..._a_readers_nested_mutation_does_not_reach_the_next_read` |

## Part B: configuration and adopters (F-17 to F-21)

| Finding | Fix | Tests (`tests/test_sel071_part_b.py::`) |
|---|---|---|
| F-17 | `lane.load_premises(value, base)` resolves each `check` by `hive.resolve_command`; `load_dispatch_config` passes `WT.anchor`. `reference_class.settings` resolves its whole argv by `resolve_argv`; before, only the program word was resolved. `seldon.yaml`: the premise is `{python} ../factory/scripts/cost_manager.py ...` and `reference_class.command` is `["{python}", "../factory/scripts/estimate.py", ...]`. The module docstring no longer names `/opt/anaconda3`. Run live from this tree, the premise resolved to the same argv it ran before and exited 0. | `..._project_premises_resolve_the_interpreter_and_kit_relative_paths`; `..._without_a_base_are_as_written`; `..._seldons_premises_and_reference_class_name_no_machines_paths`; `..._seldons_premise_resolves_to_this_interpreter...`; `..._reference_class_resolves...` |
| F-18 | The conftest fails rather than skips (its docstring: "FAIL (not skip)"), so the README was right and CLAUDE.md's "silently skips" was stale. CLAUDE.md is corrected. Both now name `SELDON_TESTS_ALLOW_NEO4J_SKIP`. The README has a table of the tests that need a sibling checkout or squiddy installed, and what happens without it. The test finds those files by their calls (`squiddy_premise.require`, `pytest.importorskip("squiddy`, `REAL_SQUIDDY`, the "not checked out beside seldon" skip), so a new one that is not listed fails it. | `..._readme_and_claude_md_agree_that_the_neo4j_tests_fail`; `..._readme_lists_the_tests_that_need_sibling_checkouts` |
| F-19 | Floors raised to the measured versions the comment names: `pytest-xdist>=3.8`, `pytest-randomly>=3.16`. They are installed here (3.8.0, 3.16.0). | `..._pyprojects_floors_are_the_ones_its_comment_names` |
| F-20 | Dropped: `evaluate_queue` no longer takes `view`, and its five callers no longer pass it. SEL-062's spy test read the label; it now asserts exactly one stage call per `once` / `status`, serial and parallel, which is the behaviour it existed to show. | `..._evaluate_queue_takes_no_view_it_ignores`; `tests/test_sel062_part_b.py::test_part_b_every_pass_and_status_view_evaluates_through_one_stage` |
| F-21 | `desktop_commit.settings` resolves `scan.command` by `resolve_argv` against `WT.anchor(project_dir)`, so from a worktree `../squiddy/.venv/bin/python` names the primary's sibling. Still lexical, so the DESK-003 symlink test holds. | `..._the_secret_scan_command_resolves_against_the_primary_from_a_worktree` (a real `git worktree` in `tmp_path`) |

## Other tests changed

- `tests/test_verify_event_log.py::test_all_checks_include_the_two_new_ones`: the check count is now 25 ("Evidence
  receipts"), with its history comment.
- `tests/test_sel062_part_b.py`: the F-20 spy described above.

## Suite

The project's gate command (`pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv with `PYTHONPATH` set to this
worktree) ran on this branch at `934b97a`, the last code commit. Result: **4,041 passed, 8 skipped in 3,273 s,
EXIT=0**. No failures and no reruns. Only the event store changed during the run (the Issue updates); `seldon/` was
not edited.

Part checks: `-k "sel071 and part_a"`: 15 passed. `-k "sel071 and part_b"`: 10 passed.

## Spend

- Part A's boundary: 167,453 tokens (planned share 0.5 of the 600k estimate, so 300k).
- Part B's boundary is recorded by `seldon dispatch part-complete --part B` after this RESULT is committed. The final
  figure is the dispatcher's. Wall time was mostly the 55-minute full suite.

## Open, for the operator or a later task

1. **Consumers' copies of the premise and reference class.** Factory's filings asked for these blocks. A consumer
   that copied `/opt/anaconda3/bin/python ...` into its own `seldon.yaml` keeps working, because absolute words are
   left as written. It can switch to `{python}` and `../factory/...` once it runs this seldon.
2. **Pre-SEL-071 evidence receipts.** A Result verified with `--evidence` before this merge has a path and no hash;
   "Evidence receipts" warns on it. Re-verifying records the hash. The check was not run against any live project
   graph here, so how many such receipts exist is not known.
