# RESULT: SEL-171, the merge gate selects tests for a code change from the recorded reach table, and seldon switches it on

**Done: Parts A and B are built and committed on this branch. Part A's acceptance check cannot pass as written; see
"Part A's check" below.** Only Part B is declared with `part-complete`, so the merge can land and the completion waits
on Part A (`parts_not_in_merge`).

- **Seed check:** the built planner caught all 22 of SEL-169's real seeds, with 0 failing test files missed.
- **Switched on in `seldon.yaml`:** a code change, and any path no slice names, is now planned from the reach table.
- **Replay** of the same 7 days, 85 code changes:
  - 6 plans full, by R32's own named causes;
  - median share of test-seconds 0.710, worst 1.00;
  - 571,921 test-seconds saved over the week, 35.7 whole-suite runs.
- **Against SEL-169's reading C:** this matches C once C's count of test files that did not exist yet at each merge is
  taken out (C's median falls from 0.78 to 0.707).

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-06_SEL-171_the_merge_gate_selects_tests_for_a_code_change_from_the_recorded_reach_table_as_sel169s_note_sets_out.md`
(`290188d4`; no addenda). **Decision:** `docs/design/AD-034_ADDENDUM_32_a_code_change_runs_the_tests_the_recorded_reach_table_says_reach_it.md`
(Amendments 32.1 to 32.3 of AD-034-R30, R31 and R32; register amend events pending in
`docs/decisions/register/pending/`). **Evidence:** `docs/evidence/sel171/README.md`.

Recall used: seldon:2026-12-06_SEL-169_a_code_change_runs_the_tests_that_reach_the_code_it_changed_and_not_the_whole_suite_RESULT, seldon:AD-034-R39

SEL-169's RESULT gave the method, the table, the seeds, the judged failures and the replay this task re-runs. Its open
items set the source-reader and copies handling. AD-034-R39 decided where the new-tests rule sits in the plan: it is
added after R39's "does the branch select anything" reading. So a documents-only branch stays inert under a red main.

## Part A: the decision on record, and the failing tests

1. **AD-034 ADDENDUM 32.** It amends R30, R31 and R32 in ADDENDUM 25's amendment form. The commit gate refuses a new
   declaration of a held label (`ruling_label_taken`), so the rulings are not re-declared. The three amend events are
   in the register. The addendum covers:
   - how selection is computed (note 7 (a));
   - the named forced set (7 (b));
   - the `copies` list;
   - the known misses and what covers each (7 (d));
   - that the table is kept current by a whole re-record on main at R38's schedule (7 (e)).

   That re-record is **not built yet**. Section 5 of the addendum says so, and follow-up SEL-175 builds it. The
   addendum cites the note for its prior art.
   - Check: `seldon prior-art verify docs/design/AD-034_ADDENDUM_32_...md` judges the AD-034 family with ADDENDUM 32
     in it: **PASS**.
2. **The tests, red on main first.** The tests are in `tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py`.
   Each of the six named behaviours is a test, and edge cases are pinned beside them. On main with only the table
   reader added: 25 failed and 3 passed (`docs/evidence/sel171/red_on_main.txt`). The 3 that pass are:
   - the no-map behaviour, which is kept;
   - two refusal cases whose expected word appears in main's own refusal text.

   Without the reader, the file does not import.

### Part A's check

The check line is `python -m seldon prior-art verify docs/design`. It exits 1 ("Error: no such note: .../docs/design"):
`verify` takes one note, and `docs/design` is a directory. The Stop gate reads check lines from the primary checkout's
task file, which this branch cannot change. Declaring Part A complete would make the Stop gate fail it every round,
and the branch would then not merge (`stop_gate_unpassed`). So Part A is not declared here.

The equivalent check for what Part A asks ("`seldon prior-art verify` must pass on it") is:
`python -m seldon prior-art verify docs/design/AD-034_ADDENDUM_32_a_code_change_runs_the_tests_the_recorded_reach_table_says_reach_it.md`.
It gives PASS, exit 0; the verdict line names `AD-034_worktree_per_task_dispatch.md` with ADDENDUM 32 among its addenda.

**Remedy (operator, after this branch merges).** The task will be blocked `parts_not_in_merge` naming Part A.
In a shell in the primary checkout `/Users/brock/GitHub/seldon`:

1. Edit the task file's Part A check line to
   `- check: python -m seldon prior-art verify docs/design/AD-034_ADDENDUM_32_a_code_change_runs_the_tests_the_recorded_reach_table_says_reach_it.md`
   and commit it.
2. Redrive the task (`seldon dispatch` redrive, as for any `parts_not_in_merge` block). The redrive's launch records
   Part A, and ADDENDUM 25 counts this landed launch's Part B.

## Part B: build, switch on for seldon, and show the numbers

1. **Built as one more plan kind.**
   - `seldon/core/gate_reach.py` holds the table format and reader, the staleness checks, a change's lines from
     `git diff -U0 <fork>`, the name index, and the selection.
   - `gate_plan.plan` calls it for every path no slice names when `dispatch.gate.coverage_map` names a table. A plan
     and its `gate_run` record carry:
     - `selection: reach`;
     - the table and the commit it was recorded on;
     - each path's rule (`functions`, `names`, `side_effect`, `new_function`, `source_reader`, `reads`, `unread`);
     - the widened functions;
     - `always.not_in_table`.
   - With `none` (the default) a plan is byte-for-byte what it was. The 88 tests of the gate's existing files pass.
   - **The recorder** is SEL-169's, unchanged: `docs/evidence/sel163/tools/reach_run.py`, checkpointed per unit as
     CLAUDE.md section 15 requires, with its SIGKILL resume check in `docs/evidence/sel163/data/check_resume.txt`.
     `docs/evidence/sel171/tools/make_table.py` writes its checkpoint in the planner's format, so the planner has one
     reader. The table is SEL-169's row format 2 recording on 5c86077: 321 test files and 2,995 function rows,
     286 KB.
2. **Code read as text (note 7 (d)): chosen, force the reading test files** (`coverage_map.source_readers`, ten
   entries, each resolved with `inspect.getsourcefile`). Counting `.py` reads was not chosen:
   - the read hook sees every import as an `open` of a `.py` file;
   - telling a `getsource` read apart from an import needs a recorder change and a whole re-record;
   - the named list is ten lines.

   A test fails when a test file calling `inspect.getsource(` is missing from the list, so a new one must join it, as
   a new copy must join `copies`.
3. **Seed check, then switch-on** (`docs/evidence/sel171/seed_check.md`). Each of SEL-169's 25 seeds was:
   - written with SEL-169's own edit;
   - committed alone on a branch from the table's commit;
   - planned by `gate_plan.plan` with the switched-on block and the staleness checks live.

   Result: **22 of 22 real seeds caught, 0 failing test files missed, 0 plans full**. 3 seeds are void, as in SEL-169.
   S25 (the copied gate plugin) is caught through `copies`. S13 to S15 (git hooks) and S16 to S18 (child processes)
   are caught through the recorder's child measurement. The block was then committed in `seldon.yaml`.
4. **Replay of the same 7 days** (`docs/evidence/sel171/replay.md`). The planner ran on SEL-169's 106 merges, each at
   its own commit, against one table with staleness off. This is C's own counterfactual: a current table for every
   merge. On the 85 code changes:
   - **Plans selected 79, forced whole 6.** The 6 are `pyproject.toml` (`full_path`) 3, `seldon.yaml` gate block
     (`gate_config_changed`) 2 and `tests/conftest.py` 1: the same 6 merges as reading C, for the same reasons.
   - **Share of test-seconds:** median 0.710, 25th to 75th 0.213 to 0.832, worst 1.00 (the 6 full), mean 0.580.
     58 plans select more than half; 15 select 10% or less.
   - **Seconds saved over the week:** 1,361,108 whole-suite test-seconds became 789,188 planned, so 571,921 were saved.
     That is 35.7 whole-suite runs, or about 27 hours of gate wall time at the junit's ratio (an estimate: a scoped
     run's start-up cost is not in it).
   - **Where it does not match reading C, and why.** C's 0.781 median and 0.648 mean counted test files that did not
     exist yet at the merge: C selected from the table's 321 files, the planner from the merge's tree. There were
     1,623 such file-selections. With them taken out, C is 0.707 and 0.580, and the planner is 0.710 and 0.580.
     Like for like, 6 of 85 plans differ by more than a point, the largest by 0.079. Two causes:
     - the planner builds its name index from the merge's own tree, where C built it once from the table's later tree;
     - the planner adds the source readers and, at 7 merges, the importers of a function the table's commit did not
       have.

     No plan went full in one and not the other.
5. **Per consumer:** see the three sections at the end.

## Open items found on the way

1. **SEL-175 (task `b2f043dc`), filed by this session:** R38's scheduled run on main re-records the table. Until it lands, the table goes
   stale two days after 5c86077's date. Every code change is then full again, with reason
   `coverage_map_stale: ... max_age_s`, as before this task. The by-hand recipe is in `docs/evidence/sel171/README.md`.
2. **The recorder is seldon's shape.** `reach_run.CODE_DIRS`, `make_clone.py`'s primary path and `seeds.yaml` are all
   seldon's, so no consumer can record a table until SEL-175 moves the recorder into the package with its roots from
   configuration.
3. **Selection does not shorten most of seldon's code gates yet.** The median plan still runs 71% of the test-seconds,
   because most test files drive a whole dispatcher pass. That is SEL-173's measurement and SEL-174's budget, not this
   task's.

## Checks

- `python -m pytest tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py -q -p no:cacheprovider`
  (Part B's check): 29 passed.
- The gate's existing tests (`test_sel041_gate_plan`, `test_sel041_gate_call_sites`, `test_sel055_scheduled_gate`,
  `test_gate_pythonpath_is_absolute`, `test_gate_commands_load_the_recorder`, `test_sel094_gate_records`,
  `test_sel043_running_gate`, `test_disp003_regate`): 88 passed.
- `seldon prior-art verify docs/design/AD-034_ADDENDUM_32_...md`: PASS. `seldon gate plan` on this branch: full,
  `gate_config_changed: seldon.yaml` (correct: this branch changes the gate).
- Whole suite at `-n 6` on this branch's code (f5dd90b9), the primary's `.env`: 5,524 passed, 8 skipped in
  2,231 s (37 min), exit 0.

## Spend

The tools made no model calls (tokens 0). The session's own tokens are as the dispatcher records them.

## For factory

- **What changed for you:** nothing until you opt in. `coverage_map: none` keeps today's plans.
- **Before your first step:** wait for SEL-175, which moves the recorder into seldon's package with its code roots from
  configuration. Today's recorder measures seldon's `seldon/`, `scripts/` and `tests/` only.
- **Steps to switch it on**, after SEL-175, in a Claude Code session in the factory repository:
  1. Record a table on factory's main, then write it in the planner's format. SEL-175 names the command;
     `docs/evidence/sel171/README.md` has seldon's by-hand form.
  2. Write seeds for factory's own code, chosen without the table: at least one function run in the pytest process,
     one run only in a child process (a CLI or hook your tests start), one helper and one module-level constant.
     Judge each by factory's whole suite.
  3. Plan each seed with `gate_plan.plan` against the table, as `docs/evidence/sel171/tools/seed_check.py` does. The
     condition is every judged failing file selected, 0 misses (AD-034-R30 as amended).
  4. Then add `dispatch.gate.coverage_map` with `table`, `copies` (empty when your tests copy no code), `forced` (your
     recorder paths, and anything a non-Python process runs), `source_readers` (scan your tests for
     `inspect.getsource(`) and `max_age_s`.
- **Facts to know:** your FAC-312 read hook is the base of the recorder's hook, and your slices stay as they are. A
  path no slice names is planned from the table instead of going full.

## For squiddy

- **What changed for you:** nothing. squiddy declares no slices; its gate evidence is the kit pass record
  (AD-034-R16 to R18). `coverage_map` requires slices: the loader refuses a map without them, since without slices
  every gate is full (R37).
- **Steps to switch it on:**
  1. Declare `dispatch.gate.slices`, `gate_command` and `test_command`, which is R29's scoped tier.
  2. Then follow factory's steps 1 to 4 on squiddy's suite, with its own seeds. Include a seed in code the kit pass
     runs in a child process.
- **The kit pass record stays first in the evidence order.** A scoped gate never writes squiddy's ledger.

## For hazbrief-mcp

- **What changed for you:** nothing until you opt in.
- **The question that comes first:** factory DN-011 keeps `src` full for NameRTS's eager-import reason. A table
  replaces that with function-grain selection only where hazbrief's own seed check passes. If `src` stays in a slice
  with tests listed, the table is never read for it: slices are read first.
- **Steps to switch it on:** after SEL-175, follow factory's steps 1 to 4 on hazbrief's suite.
  - Your gate runs two pytest steps (`-m 'not slow and not load_sensitive'`, then the rest). The seed check must judge
    seeds by both, under `--dist loadfile`, as R30 requires ("under the project's own xdist and subprocess use").
  - Put in `forced` anything a non-Python process runs. `uv.lock` already makes the gate full through `full_paths`.
