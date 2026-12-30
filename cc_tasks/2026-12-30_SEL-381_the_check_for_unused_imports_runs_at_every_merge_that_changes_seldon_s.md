# SEL-381: the check for unused imports runs at every merge that changes seldon's code

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-30. **Authored by:** factory OODA-673 (the coordinator's check-in; F-044, DN-003), change 3, from the red run `ce04b0a7` on main and the gate records before it.
**Governing:** AD-034-R56 (what a budgeted gate runs first) as amended by SEL-260 (`must_run`), Amendment 51.5 and Amendment 62.1; AD-034-R58 (what escapes is recorded).
**Prior art:** internal: SEL-260 (`docs/evidence/first_red_scheduled_run_under_the_budget/decision.md`: a test whose failures come with a kind of change, not from its history, is declared), SEL-274 F-18 (any changed module selects this check). External, as held and read by SEL-260: Memon et al. 2017 and Machalica et al. 2019, the change's kind predicts the break.
**Failure class:** test:seldon:tests/test_sel081_store_lock_and_reconcile.py | seen before: 2 (seldon:SEL-270, seldon:) | cause: the reach table selected the file for SEL-363's change and the budget left it out: 159 files at 27,638 test-seconds for 1,000, and nothing marked this one to run first (record: seldon gate_run ccf24913, `budget.left_out`) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 250k tokens. A reading, not a stop. Basis: judgment: one test moved, one configuration entry, one amendment; the class median actual is 188k.
**Parts:** A 1.0
**Network:** none
**After:** 2026-12-30_SEL-380_main_is_red_on_one_unused_import_which_is_deleted
**Exclusive:** no
**Touches:** seldon.yaml, tests/test_sel081_store_lock_and_reconcile.py, tests/test_no_unused_import_or_undefined_name_in_the_package.py, tests/test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py, docs/design/AD-034_ADDENDUM_70_the_check_over_all_source_runs_first.md, docs/decisions/register/pending/, docs/evidence/unused_import_check/
**Premises:**
- premise: the pyflakes check is still in the SEL-081 test file | check: grep -q "def test_sel081_no_pyflakes_message_in_the_package" tests/test_sel081_store_lock_and_reconcile.py

Glob and read every sibling ADDENDUM of this file's own stem first. A file outside Touches that the work needs is named in the RESULT.

## Why, in plain words

SEL-363 left one import unused on 2026-12-29. Its merge gate had selected the test that finds this, and then left it out for lack of room, as did the gates of thirteen later changes. The whole run on main found it on 2026-12-30, more than a day later, and closed merges for the queue behind it.

The check fails for one kind of change, a change to seldon's own code, and any such change can break it. Its history cannot foretell that, so the shuffle treats it like any other file. It takes 4.4 seconds. The file it lives in takes 21, most of it in tests of the store lock and the reconciler, some of which need Neo4j.

## Part A: the check stands alone and runs first

1. Move `test_sel081_no_pyflakes_message_in_the_package`, with `FLAKE8_CODES` and `_excused`, into `tests/test_no_unused_import_or_undefined_name_in_the_package.py`, asserting the same. Correct the docstring of the file it leaves. Name the moved test in the RESULT, because the finish reports a removed test that is not named (SEL-363). Search the repository for its old name and correct what still points at it, except past records.
2. Declare the new file under `dispatch.gate.budget.must_run` in `seldon.yaml`, with `when_changed: ["seldon/**/*.py"]`. Test first, in the SEL-260 test file: with seldon's own configuration, a selected check is kept when a module under `seldon/` changed. Change the test there that pins the two declared entries, with its reason.
3. `must_run` was decided for tests that compare the code with a record kept by hand, and this one reads all of the source. Say so in an addendum to AD-034 that widens R56's wording by that one case. If 70 is taken, use the next free number. If the reading shows a better place than `must_run`, take it and say why.
4. Replay SEL-363's recorded change set through `gate_plan.plan`, as SEL-260's `replay.py` did, and write to `docs/evidence/unused_import_check/replay.md` whether the check is now kept, its seconds, and which files lose their place. A new test file has no row in the reach table until the table is next recorded: say what selects it until then, and make sure that a change to a module does.

Predicted: the check is kept for SEL-363's change set, and the planned test-seconds stay within 1,000. Refuted if either fails.

Do not raise the budget, and add no stop or hold. Do not run the whole suite.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_no_unused_import_or_undefined_name_in_the_package.py tests/test_a_budgeted_gate_runs_the_checks_of_records_its_change_must_update.py -q -p no:cacheprovider` passes.
- `check: test -s docs/evidence/unused_import_check/replay.md` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
