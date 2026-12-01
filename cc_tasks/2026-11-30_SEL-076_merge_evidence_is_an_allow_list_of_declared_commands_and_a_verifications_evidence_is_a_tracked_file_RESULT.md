# RESULT: SEL-076, merge evidence is an allow-list of declared commands, and a verification's evidence is a tracked file

## Round two (2026-12-01, branch `worktree-velvety-wondering-sunrise`)

**Addenda read:** two files numbered 01. `..._ADDENDUM_01_round_two_replays_after_a_red_that_was_not_this_branchs.md`
(FCT-11) and `..._ADDENDUM_01_round_two_replays_after_sel079_merged.md` (OODA-123). They agree: replay the kept
branch onto main and redo neither Part. I followed OODA-123's steps because they are the more specific of the two
and they also cover FCT-11's.

1. SEL-079 merged first: `seldon task show 5320cbf4` reports `state: completed`.
2. This branch's tip before the replay was `1b75aec` (main).
3. `git reset --hard worktree-woolly-stargazing-matsumoto` moved the branch to `811ca52`.
4. `git rebase 1b75aec` replayed all five commits without a conflict. The new tip before this section is `18b7885`.
   Nothing conflicted with SEL-078's store lock (AD-034-R43) or with SEL-079.
5. I ran the test that failed in round one five times by itself,
   `tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge`,
   with `PYTHONPATH` set to this worktree and the environment loaded by dotenv:

   | Run | Summary | `uptime` load averages (1, 5, 15 min) |
   |---|---|---|
   | 1 | 1 passed in 28.07s | 12.53 11.84 21.99 |
   | 2 | 1 passed in 28.34s | 11.93 11.76 21.61 |
   | 3 | 1 passed in 26.09s | 11.31 11.62 21.22 |
   | 4 | 1 passed in 31.20s | 13.65 12.18 21.09 |
   | 5 | 1 passed in 29.70s | 13.52 12.26 20.76 |

6. Neither Part was redone. The acceptance checks passed on the replayed tip: `-k "sel076 and part_a"` gave
   149 passed, and `-k "sel076 and part_b"` gave 11 passed.

I did not run the full suite in this round. The dispatcher's merge gate runs it on the replayed tip. If that gate is
red again on the same test, OODA-123 has this task parked on its kept branch (F-027 item 2), and the failure goes
against SEL-079's RESULT.

Recall used for round two: none. The hits cover rulings and results that round one already read. None of them
changed how I replayed the branch.

**Task:** `cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md`
(`68107b7d`). **Branch:** `worktree-woolly-stargazing-matsumoto`, base `f03cfbc`. This session did not merge or
complete the task. The dispatcher merges on green and completes it.
**Addenda:** none. `*SEL-076*ADDENDUM*.md` matched nothing.
**Findings:** REVIEW-004 F-01, F-02, F-03 and F-09, four Issues (`aa96355f`, `61ded43b`, `a2f9c80a`, `95ffb681`).
Each is now `disposition: fixed`, with `REMEDIATED_BY` this task (from its filing) and its tests as `VERIFIED_BY`.
F-01 also has `CHANGES seldon:AD-034-R26`, and F-09 has `CHANGES seldon:AD-034-R41`.
**Decisions:**
- AD-034 ADDENDUM 19 amends R26 and R41.
- Two pending register records. `seldon decision check`: `register: clean`.

**Commits:**
- `95da133`: Part A tests and fixes. The tests were written against the new API. 84 of their 149 fail on the base
  classifier when run through an adapter (method below).
- `b6fa414`: Part B red tests. All 11 failed at `95da133`.
- `9f19958`: Part B fixes.
- `cc7c0a6`: the addendum, the register records and the Issue-trace events.
- Last commit: this RESULT.

Recall used: none. The hits were the ruling the task names (AD-034-R26), the results it cites (SEL-071, REVIEW-001
to REVIEW-003) and SEL-042. I read R26's and R41's current text through `seldon decision show` because I was amending
them. ADDENDUMs 17 and 18 came from the task's Governing line, not from the recall list. None of the hits changed my
approach.

## Part A: merge evidence (F-01, F-09)

| Finding | Fix | Ruling | Tests (`tests/test_sel076_part_a.py::`) |
|---|---|---|---|
| F-01 | **The deny-list is replaced by an allow-list.** `dispatch.evidence_commands` lists command templates (`core/dispatch.load_evidence_commands`). A check counts only when the argv it executes (`dispatch_worktree.executed_command`) begins with one template's words exactly. The default is `pytest`. A template naming a shell, a launcher, a bare interpreter, a constant program or a file reader is refused at load. The old `dispatch.evidential_checks` key is refused at load with a message that names its replacement. **Arguments after the template** (`_arguments_run_the_tree`) must not include: help or version options; under a pytest template, pytest's options that run no test (`--co`, `--collect-only`, `--fixtures`, `--funcargs`, `--fixtures-per-test`, `--markers`, `--cache-show`, `--setup-plan`, `--setup-only`, `--pyargs`, `-V`, `-h`, and short clusters such as `-qV`) or an `-o`/`--override-ini addopts=` value; a path outside the tree (absolute, `~`, or escaping through `..`); a bare shell-operator word. **Launchers:** `env -C`/`--chdir`, `env -S` and `env PYTEST_ADDOPTS=`/`PYTEST_PLUGINS=` are read as `env` itself, so they never count. **`sh -c`:** only options may come before `-c`, so `bash x.sh -c pytest` does not count. The string counts only if it is an `&&` chain of literal commands and every command in it counts; no `$`, backquote, redirection, glob or assignment is allowed. **Config:** `seldon.yaml` declares `pytest` and `seldon gate run`. `seldon verify` is dropped because it checks the graph, not the branch's code. | R26 amended | `..._the_reported_forms_are_no_evidence` (the 6 reported forms × {default, seldon}). `..._every_accepted_check_passes_green_and_fails_on_a_planted_red_tree` (51 commands × 2 template sets): each accepted command runs through `stations.run_check` on a green tree, where it must pass, and on a planted-red tree, where it must fail. `seldon gate run`/`--full` run there against a real dispatch block. `..._the_corpus_holds_accepted_forms_under_each_template_set` (a non-vacuity control). `..._the_refused_forms_pass_on_the_red_tree_or_run_none_of_it` (negative half). `..._the_allow_list_reads_the_executed_argv_word_for_word` (19 forms, including this task's own acceptance line). `..._a_launcher_the_reading_cannot_follow_is_read_as_itself`. `..._evidence_commands_default_and_validation`. `..._the_retired_regular_expressions_key_is_refused_loud`. `..._seldon_declares_its_gate_not_its_graph_check`. `..._the_gate_reading_counts_only_allow_listed_passing_checks` |
| F-09 | `GR.coverage` returns `recorded_kind`: `ledger_commit`, or `gate_recorded` for a line `dispatch_worktree._read_lines` read from a `gate_recorded` event under `branch_line: discard`. For the latter it also returns `recorded_event`. `_read_lines` now carries each event's id. `EVIDENCE_SOURCES["gate_record"]` takes its kind from the evidence (`completion_gate.evidence_kind`). The completion records `completion_gate_kind: gate_recorded` and that event's id. Coverage recorded before this change names no kind and is read as `ledger_commit`. A read line with no event id names no record, so it is refused and the merge round runs the gate. `research.yaml` documents the new kind. | R41 amended | `..._a_line_read_from_a_gate_recorded_event_is_recorded_as_that_event`; control `..._a_line_the_ledger_holds_is_still_a_ledger_commit`; `..._a_read_line_naming_no_event_is_refused_as_evidence`; `..._the_research_domain_names_the_new_kind` |

**How the red proof was run.** The tests target names the base does not have, so run as written at the base they
only fail at collection. Instead:
1. `git archive HEAD` of the pre-fix tree went to `/tmp/sel076/base`, with the branch's `seldon.yaml` copied in.
2. An adapter (`/tmp/sel076/shim_a.py`) mapped the new API onto the base:
   `evidential_check(c, t)` became the base `evidential_check(c, OWN, t)`, and `load_evidence_commands` returned the
   base's regexes.
3. Result: 84 of 149 tests failed. Among them were every reported F-01 form, the `--co`/`--version`/`--setup-*` and
   outside-the-tree runs on the red tree, the F-09 tests and the loader tests. The 65 that passed are controls, or
   corpus entries the base also refused.

**What the mutation test caught during the build:** `pytest tests/ || true` was accepted, but with no shell it can
never pass (`||` becomes a file argument). The green half of the pair flagged it. Bare shell-operator words now make a
check no evidence.

## Part B: evidence receipts (F-02, F-03)

| Finding | Fix | Tests (`tests/test_sel076_part_b.py::`) |
|---|---|---|
| F-02 | `result.evidence_receipt` now requires three things. **Tracked:** the evidence is tracked by git (`git ls-files --error-unmatch`), so an untracked file, a gitignored file or a project outside any repository is refused. **Staged as read:** the working copy equals its index entry, so a file edited after staging is refused. **Blob id recorded:** the file's git blob id (`git hash-object`) is stored as `verified_evidence_blob` beside the sha256, in the same write as the state change. The `--evidence` help text and `research.yaml` say so. | `..._an_untracked_evidence_file_is_refused`; `..._a_gitignored_evidence_file_is_refused`; `..._evidence_outside_any_repository_is_refused`; `..._evidence_edited_since_it_was_staged_is_refused`; `..._tracked_evidence_records_its_blob_id_and_sha256[committed,staged]`; `..._result_verify_refuses_untracked_evidence_and_writes_nothing` (CLI and Neo4j: no event, still `proposed`); `..._result_verify_stores_the_blob_id`; `..._the_research_domain_declares_the_blob_property` |
| F-03 | **Scope.** The scope was set against the Result state machine (`research.yaml`, `state_machines.Result`): `verified` is the state a verification enters, and `published` is reached only from it. `stale` is retired until it is re-verified (`stale -> verified`). `proposed` and `rejected` carry no verification. So `result.LIVE_RESULT_STATES = ("verified", "published")`. **Check.** `verify.check_evidence_receipts` checks only Results in those states. When a non-live Result's file has changed or gone, it is listed as a `note:` in the summary and the check still passes. | `..._verify_checks_live_results_and_notes_stale_ones` (Neo4j: a stale Result's changed file passes with a note, and a live one's fails); `..._the_live_states_are_the_result_machines_verified_and_published` |

No ruling covers evidence receipts (SEL-071 made none; `grep` of `docs/design` and the register), so Part B amends
none.

## Other tests changed (they pinned the superseded rulings)

- `tests/test_sel062_part_c.py`:
  - `test -f docs/evidence/x1/table.csv` and `test -f <RESULT> && grep -q ...` are no longer evidence under the
    allow-list.
  - The new call form is `evidential_check(command)`.
- `tests/test_sel070_part_a.py`:
  - The "can fail, so evidence by default" table is now a table of expected values: only the pytest line counts.
  - Declared patterns became templates.
  - The load test asserts the retired key is refused.
  - The finish reading counts 1, not 2, by default.
- `tests/test_sel072_part_a.py`:
  - Reads `evidence_commands`.
  - `seldon verify`, `env PYTHONPATH=. seldon verify` and the `pytest && seldon verify` chain are now `False`, and
    `pytest && seldon gate run` is added as `True`.
  - The call form is updated.
- `tests/test_sel071_part_a.py` and `tests/test_sel067_artifact_cli_defects.py`: their projects are now git
  repositories, and they stage their evidence before `result verify`.
- `evidential_check` raises `TypeError` when given a string as its templates (the old `task_rel` position). An
  in-process caller still using the old form fails loudly instead of matching nothing.

## Suite

The project's gate command ran on this branch at `cc7c0a6`, which holds every code and ruling commit before this
RESULT. The command was `pytest tests/ -q -p no:cacheprovider -n 6`, under dotenv with `PYTHONPATH` set to this
worktree. Result: **4,331 passed, 8 skipped, 1 failed in 3,510 s** (58 min, `EXIT=1`).

The one failure was `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid`, which ended
`merge_blocked` / `main_kept_moving`. This is the intermittent recorded since SEL-049, and it has been red alone on main
before (SEL-065, SEL-068). Because it passed on the first base run here, I measured it instead of assuming:

| Tree | Passes | Runs | Failures |
|---|---|---|---|
| This branch | 6 | 10 | all four `main_kept_moving` |
| Base copy (`git archive` of `f03cfbc`) | 8 | 9 | one, `main_kept_moving` |

Runs alternated between the two trees (`/tmp/sel076/flake.py`). Both trees fail the same way. The gap is not
significant at these counts (Fisher's exact test, two-sided p ≈ 0.3). The test's path does not reach this task's
changes: two sessions with no Stop gate checks merge on the round's gate, and the second loses its rebase race.

Before the full run, related suites ran on each Part's code:
- Part A: the SEL-024, 062, 070, 072 and 076 files. 301 passed.
- Part B: the SEL-067, 071 and 076 files and `test_verify_event_log.py`. 58 passed.

## Spend

- Part A's boundary: 215,388 tokens. Its planned share was 0.6 of the 700k estimate, so 420k.
- Part B's boundary: 263,722 tokens cumulative against the 700k estimate, at 6,532 s of wall time. Most of that time
  was the 58-minute full suite and the flake measurement.
- The final figure is the dispatcher's.

## Open, for the operator or a later task

1. **hazbrief-mcp, decided here and stated in ADDENDUM 19 §5.** Under the deny-list, hazbrief's Stop gate checks
   counted as evidence. Most of them are `uv run pytest ...`, often inside `sh -c` chains that also contain a
   `grep`. Under the allow-list they do not count, so its merges will run its gate (it has a scoped tier). To count
   its bare `uv run pytest` checks again, add this line to `~/GitHub/hazbrief-mcp/seldon.yaml`, inside the
   `dispatch:` block, indented two spaces like the `gate_command:` line beside it. Do it in a hazbrief-mcp session,
   since this task may not touch that repository:

   ```yaml
     evidence_commands: ['uv run pytest']
   ```

   A chain that still contains a `grep` stays no evidence; this is by design.
2. **ai-readiness-kg, a cost stated in the same section.** It declares no gate command. A merge there whose Stop gate
   ran no pytest check now blocks `ungated`. The operator's existing override completes such a task:
   `seldon cc complete <task> --ungated "<reason>"`.
3. **squiddy** merges on its declared pass ledger, which R26 reads first. Nothing changes there.
4. **Residual forms the allow-list cannot see, and why each is accepted:**
   - A `-c FILE`/`pytest.ini`/`conftest.py` inside the tree that skips or deselects tests. The session writes the
     tree, and the classifier judges the command, not the tree. The merge round's re-gate on overlap, and the
     scheduled full gate (R38), cover the tree.
   - Variables loaded from a `.env` through `dotenv run`. That file is not in the check's text.
