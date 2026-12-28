# The six rules the book tests for itself, each decided (SEL-347 Part B, filing 0cc5efbf)

Read on 2026-12-27: each named test file of critical-thinking-ai, then seldon's tests for a check that does the same thing.
The records and tests of the other registered repositories were searched for the same fault, not read whole.

**None is taken up, and no task is filed.** No rule is held whole by a seldon test, so the book drops no copy.

| # | The rule | Decision | Why |
|---|---|---|---|
| 1 | A test that loads a script leaves no module, path or environment variable behind | the book's own | factory met it once (FAC-127) and has its own answer. See below. |
| 2 | No script or config names a home folder or a worktree | the book's own | seldon and factory met it, and each fixed it where it was. See below. |
| 3 | Every stopgap is in a register with what removes it, and a spent one refuses to run | the book's own | It is the constitution's rule (section 1); only the book has enough to need a register: 15 entries. The repositories read had 1 in seldon and 2 in factory. |
| 4 | Every config key is read by some code, and every client applies one network rule | the book's own | Two rules. See below. |
| 5 | Every generated file is what its generator writes today, checked from one place | the book's own test; the habit is already shared | The list of generators is each repository's. See below. |
| 6 | A chapter's sentences agree with the record of what each rests on | the book's own | It reads the book's chapters, trace files and point ratings. No other repository has them. |

## 1. Tests that load scripts

- **What the book checks.** `tests/script_isolation.py` sets the scripts' modules, `sys.path` and the environment aside and puts
  them back. `test_ctai059` refuses a test that loads a script without it.
- **What seldon has.** `tests/conftest.py` clears inherited session names and gives each test its own model lock and scratch
  home (`test_each_test_gets_its_own_scratch_home.py`). Nothing puts modules or `sys.path` back.
- **The second repository.** factory's `test_hive` replaced a module other tests held. FAC-127 made every test load through one
  helper, `tests/script_modules.py`, and `test_item2_no_test_writes_a_script_into_sys_modules` holds it.
- **Why not seldon's to offer.** factory shares one copy of a script; the book gives each test a fresh one. They are opposite
  answers, each right for its scripts. A shared one would also put seldon inside every repository's test run. Offer it when a
  third repository meets the fault.

## 2. Home folders and worktrees

- **What seldon has.** Three narrow checks: `test_part_b_seldons_hive_block_names_no_machines_paths`,
  `test_part_b_no_sel056_script_names_one_machines_path` (both in `test_sel063_part_b.py`) and `test_paths_ontology_root.py`.
- **The second repository.** factory's FAC-108 took machine paths out of its `seldon.yaml`. SEL-063 did the same here.
- **What seldon already offers.** Some `seldon.yaml` command lines take `{python}` and `./` or `../` paths, so those need no
  home folder (`seldon.core.hive.resolve_argv`).
- **Why not a general check.** Some absolute paths are meant: the book's own `gate_command` names one, with its reason. A check for
  every repository would be a list of exceptions in each, and the search found no wrong result since those fixes.

## 4. Config keys, and one network rule

- **Keys.** seldon refuses a key it does not know in several of its own blocks, such as `dispatch.gate` and `event_store`.
  squiddy's `manifest validate` names manifest keys that reach nothing (R-444). Whether a script reads its own config
  is known only from that script. factory's reviews have found unread keys (FAC-598, one), and squiddy REVIEW-014 left
  its own as they were, because no output was wrong.
- **Network.** The book's test runs its own six web clients against its `scripts/egress.py`. squiddy owns that subject for the kit
  (`squiddy/egress.py`, `tests/test_x002_egress_policy.py`), and seldon passes a task's allowed hosts to it. Nothing here is
  seldon's.

## 5. Generated files

- **What seldon has.** `test_rendered_register_drift_fails_the_check` (`tests/test_decision_register.py`) holds the one page every
  repository's decision register renders, through `seldon decision check`.
- **Others do the same for theirs:** hazbrief-mcp (`test_the_evaluations_generated_tables_equal_their_sources`), ai-readiness-kg
  (`test_the_committed_progress_page_is_what_the_generator_produces_today`), red-green-button (`test_saved_tables_are_current`).
- **What was worth sharing is shared.** "A check runs from one place" is in the `writing-a-cc-task` skill since factory
  FAC-619, from this same work of the book's (CTAI-187).
